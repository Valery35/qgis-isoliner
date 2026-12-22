# SPDX-License-Identifier: GPL-2.0-or-later
"""Planar lineaments. Coordinates and lengths in metres, axial bearings from north."""
from collections import defaultdict
import math

import numpy as np


def demo(seed, noise):
    y, x = np.mgrid[0:300, 0:400]
    x = (x + .5) * 10
    y = (299.5 - y) * 10
    z = 230 + .006*x + .003*y + 3*np.sin(x/370 + y/470)
    truth = []
    for slope, intercept, height in ((.5, 250, 16), (-.5, 2550, -13), (.1, 1500, 10)):
        distance = (y - slope*x - intercept) / math.hypot(1, slope)
        z += height * .5 * np.tanh(distance/12)
        truth.append([(0, intercept), (4000, 4000*slope + intercept)])
    z += np.random.default_rng(seed).normal(0, noise, z.shape)
    return z, truth


def gradients(z, dx, dy, passes):
    # A missing pixel invalidates the stencil. Never treat a mask edge as a scarp.
    for _ in range(passes):
        for axis in (0, 1):
            z = (np.roll(z, 1, axis) + 2*z + np.roll(z, -1, axis)) * .25
            if axis:
                z[:, [0, -1]] = np.nan
            else:
                z[[0, -1], :] = np.nan
    south, east = np.gradient(z, dy, dx)
    east[~np.isfinite(z)] = south[~np.isfinite(z)] = np.nan
    return east, south


def shade(east, south, azimuth):
    a = math.radians(azimuth)
    light = 1 - east*math.sin(a) + south*math.cos(a)
    return np.clip(light / np.sqrt(2*(1 + east**2 + south**2)), 0, 1)


def extract(east, south, percentile, minimum, check):
    """Thin gradient maxima and follow locally straight ridges in pixel space."""
    mag = np.hypot(east, south)
    valid = np.isfinite(mag)
    if not valid.any():
        return []
    cutoff = np.percentile(mag[valid], percentile)
    # Quantize the gradient normal for non-maximum suppression.
    normal = np.rint(np.arctan2(south, east) * (4/math.pi)) % 4
    edges = np.zeros(mag.shape, bool)
    for k, shift in enumerate(((0, 1), (1, 1), (1, 0), (1, -1))):
        before = np.roll(mag, shift, (0, 1))
        after = np.roll(mag, tuple(-i for i in shift), (0, 1))
        edges |= (normal == k) & (mag >= cutoff) & (mag > before) & (mag >= after)
    edges[[0, -1], :] = edges[:, [0, -1]] = False
    rows, cols = np.nonzero(edges)
    result = []
    for i, index in enumerate(np.argsort(-mag[rows, cols])):
        if i % 512 == 0:
            check(100*i/max(1, len(rows)))
        r, c = int(rows[index]), int(cols[index])
        if not edges[r, c]:
            continue
        edges[r, c] = False
        ends = []
        for sign in (-1, 1):
            y, x = r, c
            ty = sign*east[r, c]/mag[r, c]
            tx = -sign*south[r, c]/mag[r, c]
            while True:
                choices = []
                for j in range(y-1, y+2):
                    for k in range(x-1, x+2):
                        if not edges[j, k]:
                            continue
                        along = (j-y)*ty + (k-x)*tx
                        offset = abs((j-r)*tx - (k-c)*ty)
                        aligned = abs(ty*east[j,k] - tx*south[j,k])/mag[j,k]
                        if along > .35 and offset < 1.6 and aligned > .86:
                            choices.append((offset, -aligned, j, k))
                if not choices:
                    break
                _, _, y, x = min(choices)
                edges[y, x] = False
                span = math.hypot(y-r, x-c)
                if span >= 4:
                    ty, tx = (y-r)/span, (x-c)/span
            ends.append((x, y))
        if math.hypot(ends[1][0]-ends[0][0], ends[1][1]-ends[0][1]) >= minimum:
            result.append(ends)
    return result


def bearing(line):
    a, b = line[0], line[-1]
    return math.degrees(math.atan2(b[0]-a[0], b[1]-a[1])) % 180


def length(line):
    return sum(math.hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(line, line[1:]))


def merge(lines, gap, angle, offset, check):
    """Pair closest compatible ends, keeping original vertices and bridging gaps."""
    bins = defaultdict(list)
    size = max(gap, .001)
    links = {}
    candidates = []
    for i, line in enumerate(lines):
        if i % 256 == 0:
            check(100*i/len(lines))
        for end in (0, -1):
            x, y = line[end]
            bx, by = math.floor(x/size), math.floor(y/size)
            a = math.radians(bearing(line))
            ux, uy = line[end][0]-line[-1-end][0], line[end][1]-line[-1-end][1]
            for u in range(bx-1, bx+2):
                for v in range(by-1, by+2):
                    for j, other in bins[u, v]:
                        if i == j:
                            continue
                        peer = lines[j]
                        dx, dy = peer[other][0]-x, peer[other][1]-y
                        dist = math.hypot(dx, dy)
                        if dist > gap or dx*ux + dy*uy < 0:
                            continue
                        vx = peer[other][0]-peer[-1-other][0]
                        vy = peer[other][1]-peer[-1-other][1]
                        if vx*dx + vy*dy > 0 or ux*vx + uy*vy >= 0:
                            continue
                        b = math.radians(bearing(peer))
                        if abs(math.cos(a-b)) + 1e-12 < math.cos(math.radians(angle)):
                            continue
                        if max(abs(dx*math.cos(t)-dy*math.sin(t)) for t in (a,b)) <= offset+1e-9:
                            candidates.append((dist, (i,end), (j,other)))
            bins[bx,by].append((i,end))
    for _, first, second in sorted(candidates):
        if first not in links and second not in links:
            links[first] = second
            links[second] = first
    seen = set()
    for i in range(len(lines)):
        for end in (0, -1):
            if (i,end) in links or i in seen:
                continue
            path = []
            j, side = i, end
            while j not in seen:
                seen.add(j)
                part = lines[j] if side == 0 else lines[j][::-1]
                path.extend(part[1:] if path and path[-1] == part[0] else part)
                nxt = links.get((j, -1-side))
                if nxt is None:
                    break
                j, side = nxt
            yield path
    # Retain closed chains as individual lines (no unique axial bearing).
    for i, line in enumerate(lines):
        if i not in seen:
            yield line


def density(lines, nodes, cell, check):
    """Split every segment at grid boundaries. Count each subsegment exactly once."""
    xmin = min(x for line in lines for x,y in line)
    ymax = max(y for line in lines for x,y in line)
    xmax = max(x for line in lines for x,y in line)
    ymin = min(y for line in lines for x,y in line)
    nx = max(1, math.ceil((xmax-xmin)/cell))
    ny = max(1, math.ceil((ymax-ymin)/cell))
    if nx*ny > 16000000:
        raise OverflowError
    grid = np.zeros((ny,nx), dtype=float)

    def index(x, y):
        return min(ny-1, max(0, int((ymax-y)/cell))), min(nx-1, max(0, int((x-xmin)/cell)))

    if nodes is not None:
        for x,y in nodes:
            grid[index(x,y)] += 1
    else:
        for i,line in enumerate(lines):
            if i % 256 == 0:
                check(100*i/len(lines))
            for (x,y),(xx,yy) in zip(line, line[1:]):
                dx, dy = xx-x, yy-y
                cuts = [0.,1.]
                for a,b in (((x-xmin)/cell,(xx-xmin)/cell), ((ymax-y)/cell,(ymax-yy)/cell)):
                    for k in range(math.floor(min(a,b))+1, math.ceil(max(a,b))):
                        cuts.append((k-a)/(b-a))
                cuts.sort()
                for a,b in zip(cuts,cuts[1:]):
                    t = (a+b)/2
                    grid[index(x+t*dx,y+t*dy)] += (b-a)*math.hypot(dx,dy)/1000
    return grid/(cell/1000)**2, (xmin,cell,0,ymax,0,-cell)

def rose(lines, bins, tr):
    step = 180/bins
    angles = [(bearing(line)+step/2) % 180 for line in lines]
    counts = np.histogram(angles, bins, (0,180))[0]
    lengths = np.histogram(angles, bins, (0,180), weights=[length(line) for line in lines])[0]
    title = tr("Роза направлений")
    html = [f"""<!doctype html><meta charset="utf-8"><title>{title}</title>
    <style>body{{margin:3% auto;padding:0 4%;max-width:920px;color:#183748;font:16px system-ui}}
    figure{{display:inline-block;width:48%;margin:0;text-align:center}}svg{{width:100%}}
    table{{width:100%;border-collapse:collapse}}td,th{{text-align:right;padding:8px 14px}}
    tr:nth-child(odd){{background:#edf4f5}}th{{background:#173d49;color:white}}</style>
    <h1>{title}</h1>"""]
    for values, label, color in [(counts,tr("Число линий"),"#137772"),
                                 (lengths,tr("Длина линий, м"),"#b75924")]:
        html.append(f'<figure><h2>{label}</h2><svg viewBox="-170 -170 340 340">')
        for radius in (32,64,96,128):
            html.append(f'<circle r="{radius}" fill="none" stroke="#becfd5"/>')
        for angle in range(0,360,45):
            html.append(f'<path d="M0 0 V-128" stroke="#becfd5" transform="rotate({angle})"/>')
            x = 149*math.sin(math.radians(angle))
            y = -149*math.cos(math.radians(angle))
            html.append(f'<text x="{x}" y="{y+4}" text-anchor="middle" font-size="11">{angle}°</text>')
        for i,value in enumerate(values):
            r = 128*value/max(values)
            x, y = r*math.sin(math.radians(step/2)), -r*math.cos(math.radians(step/2))
            if r:
                for angle in (i*step, i*step+180):
                    html.append(f'<path d="M0 0 L{-x} {y} A{r} {r} 0 0 1 {x} {y}Z" '
                                f'fill="{color}" fill-opacity=".85" stroke="white" '
                                f'transform="rotate({angle})"><title>{value:.2f}</title></path>')
        html.append(f'</svg><p>100% = {max(values):.2f}</p></figure>')
    html.append('<table><tr><th>'+tr("Центр сектора")+'</th><th>'+tr("Число линий")+
                '</th><th>'+tr("Длина линий, м")+'</th></tr>')
    for i, count in enumerate(counts):
        html.append(f'<tr><td>{i*step:.2f}°</td><td>{count}</td><td>{lengths[i]:.2f}</td></tr>')
    html.append('</table>')
    return ''.join(html)
