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


def extract(east, south, percentile, minimum, check, positive_only=False, weak_pct=100):
    """Thin gradient maxima and follow locally straight ridges in pixel space."""
    mag = np.hypot(east, south)
    valid = np.isfinite(mag)
    if positive_only:
        valid &= mag > 0
    if not valid.any():
        return []
    cutoff = np.percentile(mag[valid], percentile)
    low = cutoff*(weak_pct/100)
    # Quantize the gradient normal for non-maximum suppression.
    normal = np.rint(np.arctan2(south, east) * (4/math.pi)) % 4
    edges = np.zeros(mag.shape, bool)
    for k, shift in enumerate(((0, 1), (1, 1), (1, 0), (1, -1))):
        before = np.roll(mag, shift, (0, 1))
        after = np.roll(mag, tuple(-i for i in shift), (0, 1))
        edges |= (normal == k) & (mag > 0) & (mag >= low) & (mag > before) & (mag >= after)
    edges[[0, -1], :] = edges[:, [0, -1]] = False
    rows, cols = np.nonzero(edges & (mag >= cutoff))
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


def merge(lines, gap, angle, offset, check, groups=None, strict=False, audit=None, blocked=None):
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
    # Test local tangents and protect masks before resolving competing ends.
    options = defaultdict(int)
    eligible = []
    for distance, first, second in sorted(candidates):
        i,e = first
        j,f = second
        a,b = lines[i][e],lines[j][f]
        cause = None
        if distance and blocked and blocked([a,b]):
            cause = "mask"
        if strict and not cause:
            left = lines[i] if e==-1 else lines[i][::-1]
            right = lines[j] if f==0 else lines[j][::-1]
            u = next((pt for pt in reversed(left[:-1]) if pt!=a),None)
            v = next((pt for pt in right[1:] if pt!=b),None)
            if u is None or v is None:
                cause = "degenerate"
            else:
                directions = [bearing([u,a]),bearing([b,v])]
                if distance:
                    directions.append(bearing([a,b]))
                if any(abs((x-y+90)%180-90)>angle+1e-8 for x in directions for y in directions):
                    cause = "tangent"
        if cause:
            if audit is not None and distance:
                audit.append(([a,b],[i+1,j+1,distance,cause]))
            continue
        options[first]+=1
        options[second]+=1
        eligible.append((distance,first,second))
    for distance, first, second in eligible:
        if strict and max(options[first],options[second])>1:
            decision = "ambiguous"
        elif first not in links and second not in links:
            links[first] = second
            links[second] = first
            decision = "joined"
        else:
            decision = "alternative"
        if audit is not None and distance:
            i,e = first
            j,f = second
            audit.append(([lines[i][e],lines[j][f]],[i+1,j+1,distance,decision]))
    seen = set()
    for i in range(len(lines)):
        for end in (0, -1):
            if (i,end) in links or i in seen:
                continue
            path = []
            members = []
            j, side = i, end
            while j not in seen:
                seen.add(j)
                members.append(j)
                part = lines[j] if side == 0 else lines[j][::-1]
                path.extend(part[1:] if path and path[-1] == part[0] else part)
                nxt = links.get((j, -1-side))
                if nxt is None:
                    break
                j, side = nxt
            if groups is not None:
                groups.append(members)
            yield path
    # Retain closed chains as individual lines (no unique axial bearing).
    for i, line in enumerate(lines):
        if i not in seen:
            if groups is not None:
                groups.append([i])
            yield line


def density(lines, nodes, cell, check, directions=False, extent_lines=None):
    """Split every segment at grid boundaries. Count each subsegment exactly once."""
    bounds = extent_lines or lines
    xmin = min(x for line in bounds for x,y in line)
    ymax = max(y for line in bounds for x,y in line)
    xmax = max(x for line in bounds for x,y in line)
    ymin = min(y for line in bounds for x,y in line)
    nx = max(1, math.ceil((xmax-xmin)/cell))
    ny = max(1, math.ceil((ymax-ymin)/cell))
    if nx*ny > 16000000:
        raise OverflowError
    grid = np.zeros((ny,nx), dtype=float)

    if directions:
        vector = np.zeros_like(grid, dtype=complex)

    if directions:
        vector = np.zeros_like(grid, dtype=complex)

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
                    pos = index(x+t*dx,y+t*dy)
                    km = (b-a)*math.hypot(dx,dy)/1000
                    grid[pos] += km
                    if directions and km:
                        vector[pos] += km*(complex(dx,dy)/math.hypot(dx,dy))**2
    if directions:
        spread = np.zeros_like(grid)
        valid = grid > 0
        spread[valid] = 1 - abs(vector[valid])/grid[valid]
        spread[spread < 1e-10] = 0
        return grid/(cell/1000)**2, (xmin,cell,0,ymax,0,-cell), spread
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


def ring_demo(seed, noise):
    """Separate raster so the original three-scarp benchmark remains reproducible."""
    row, col = np.indices((300, 400))
    x, y = 10*col + 5, 2995 - 10*row
    z = 200 + .004*x + 1.8*np.sin(y/380)
    for cx, cy, radius, span in [(1050, 1600, 600, 360), (2900, 1300, 450, 225)]:
        distance = np.hypot(x-cx, y-cy)
        mask = 1
        if span < 360:
            angle = np.degrees(np.arctan2(y-cy, x-cx))
            mask = np.clip((span/2 - np.abs(angle))/9, 0, 1)
        z += 8*(1-np.tanh((distance-radius)/15))*mask
    return z + np.random.default_rng(seed).normal(0, noise, z.shape)


def rings(z, low, high, support, check):
    """Gradient-directed circle voting followed by independent angular support checks."""
    gx, gy = gradients(z, 1, 1, 2)
    mag = np.hypot(gx, gy)
    valid = np.isfinite(mag)
    if not valid.any():
        return []
    cutoff = np.percentile(mag[valid], 94)
    edge = valid & (mag >= cutoff) & (mag > 0)
    # Thin along the dominant normal. A constant slope has no interior maximum.
    for axis, dominant in [(0, abs(gy) > abs(gx)), (1, abs(gx) >= abs(gy))]:
        edge &= ~dominant | ((mag > np.roll(mag, 1, axis)) & (mag >= np.roll(mag, -1, axis)))
    y,x = np.nonzero(edge)
    if len(x) < 6:
        return []
    ux, uy = gx[y,x]/mag[y,x], gy[y,x]/mag[y,x]
    height,width = z.shape
    high = min(high, int(math.hypot(width, height)))
    peaks = []
    for radius in range(low, high+1):
        check(75*(radius-low)/(high-low+1))
        votes = np.zeros(z.shape, dtype=np.int32)
        for sign in (-1,1):
            cx = np.rint(x + sign*radius*ux).astype(int)
            cy = np.rint(y + sign*radius*uy).astype(int)
            inside = (cx>=0) & (cx<width) & (cy>=0) & (cy<height)
            np.add.at(votes, (cy[inside],cx[inside]), 1)
        for axis in (0,1):
            pad = [(0,0),(0,0)]
            pad[axis] = (2,2)
            padded = np.pad(votes, pad)
            window = np.zeros_like(votes)
            for k in range(5):
                window += padded[k:k+height, :] if axis == 0 else padded[:, k:k+width]
            votes = window
        rows,cols = np.nonzero(votes >= max(6, radius*.28))
        if not len(rows):
            continue
        taken = set()
        for i in np.argsort(-votes[rows,cols]):
            a,b = int(cols[i]),int(rows[i])
            if (a,b) in taken:
                continue
            peaks.append((votes[b,a]/radius, a,b,radius))
            taken.update((a+j,b+k) for j in range(-3,4) for k in range(-3,4))
    result = []
    for i,(_,a,b,r) in enumerate(sorted(peaks, reverse=True)):
        if i % 64 == 0:
            check(75+25*i/len(peaks))
        if any(math.hypot(a-c,b-d)<7 and abs(r-rad)<6 for c,d,rad,*_ in result):
            continue
        pad = r + 6
        left, top = max(0,a-pad), max(0,b-pad)
        yy,xx = np.nonzero(edge[top:b+pad+1,left:a+pad+1])
        x,y = xx+left, yy+top
        ux,uy = gx[y,x]/mag[y,x], gy[y,x]/mag[y,x]
        # Refine the estimate on nearby aligned edge pixels in local coordinates.
        for _ in range(2):
            dx,dy = x-a,y-b
            dist = np.hypot(dx,dy)
            keep = (abs(dist-r)<=3) & (abs(dx*ux+dy*uy) > .94*dist)
            if keep.sum()<6:
                break
            u,v = dx[keep],dy[keep]
            mat = np.column_stack((2*u,2*v,np.ones(len(u))))
            da,db,c = np.linalg.lstsq(mat,u*u+v*v,rcond=None)[0]
            a,b,r = a+da,b+db,math.sqrt(max(0,c+da*da+db*db))
        # A vote represents a one-cell radius interval. Bound the subpixel fit
        # to the requested limits, including a search for a single radius.
        if not (low-.5 <= r <= high+.5 and 0<=a<width and 0<=b<height):
            continue
        r = min(high, max(low, r))
        if any(math.hypot(a-c,b-d)<7 and abs(r-rad)<6 for c,d,rad,*_ in result):
            continue
        dx,dy = x-a,y-b
        dist = np.hypot(dx,dy)
        keep = (abs(dist-r)<=2) & (abs(dx*ux+dy*uy) > .94*dist)
        bins = max(24, min(180, int(math.pi*r)))
        hits = np.histogram(np.arctan2(dy[keep],dx[keep]) % (2*math.pi),
                            bins, (0,2*math.pi))[0] > 0
        # Bridge isolated missing samples, then retain the longest supported arc.
        filled = hits | (np.roll(hits,1) & np.roll(hits,-1))
        gaps = np.flatnonzero(~filled)
        start,span = 0,bins
        if len(gaps):
            runs = np.diff(np.r_[gaps,gaps[0]+bins])-1
            start,span = gaps[np.argmax(runs)]+1, int(max(runs))
        if span*100/bins >= support:
            result.append((a,b,r,360*start/bins,360*span/bins,100*hits.mean()))
    return result


def anomaly(lines, nodes, cell, weights, check, extent_lines=None):
    """Relative densities plus length-weighted axial dispersion in the same cells."""
    lengths, gt, diversity = density(lines, None, cell, check, directions=True, extent_lines=extent_lines)
    counts, _ = density(lines, nodes, cell, check, extent_lines=extent_lines)
    value = np.zeros_like(lengths)
    for layer, weight in zip((lengths, counts, diversity), weights):
        peak = 1 if layer is diversity else layer.max()
        if peak > 0:
            value += weight*layer/peak
    return 100*value/sum(weights), gt


def split_infrastructure(line, candidates, width, angle, cover):
    """Clip to flat-ended corridors of locally parallel segments, union overlaps."""
    limit = math.cos(math.radians(angle))
    kept, removed = [], []
    previous = None
    for a, b in zip(line, line[1:]):
        dx, dy = b[0]-a[0], b[1]-a[1]
        size = math.hypot(dx, dy)
        if not size:
            continue
        spans = []
        for c, d in candidates(a, b):
            u, v = d[0]-c[0], d[1]-c[1]
            length_m = math.hypot(u, v)
            if not length_m:
                continue
            u, v = u/length_m, v/length_m
            along = dx*u + dy*v
            if abs(along) + 1e-12*size < limit*size:
                continue
            x, y = a[0]-c[0], a[1]-c[1]
            lo, hi = 0., 1.
            for start, delta, low, high in (
                    (x*u+y*v, along, 0, length_m),
                    (y*u-x*v, dy*u-dx*v, -width, width)):
                if abs(delta) < 1e-12:
                    if not low <= start <= high:
                        hi = 0
                        break
                else:
                    t, z = (low-start)/delta, (high-start)/delta
                    lo, hi = max(lo, min(t,z)), min(hi, max(t,z))
            if hi > lo:
                spans.append((lo, hi))
        def point(t):
            return a if t == 0 else b if t == 1 else (a[0]+t*dx, a[1]+t*dy)
        cursor = 0.
        for lo, hi in sorted(spans) + [(1., 1.)]:
            if lo > cursor + 1e-12:
                if previous is not kept:
                    kept.append([point(cursor)])
                kept[-1].append(point(lo))
                previous = kept
            if hi > max(cursor, lo) + 1e-12:
                if previous is not removed:
                    removed.append([point(max(cursor, lo))])
                removed[-1].append(point(hi))
                previous = removed
            cursor = max(cursor, hi)
    if not removed or sum(map(length, removed))*100 < cover*length(line):
        return [line], []
    return kept, removed
