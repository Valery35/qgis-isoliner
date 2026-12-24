# SPDX-License-Identifier: GPL-2.0-or-later
"""Metric natural traces. No QGIS or external geometry dependency."""
from bisect import bisect_left, bisect_right
from collections import defaultdict
import math
import numpy as np
from . import lineaments as lin


def dist(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])


def error(line):
    """Max distance to finite chord, including projections beyond the ends."""
    a, b = line[0], line[-1]
    dx, dy = b[0]-a[0], b[1]-a[1]
    norm = dx*dx+dy*dy
    if not norm:
        return math.inf
    worst = 0.
    for x, y in line[1:-1]:
        t = min(1., max(0., ((x-a[0])*dx+(y-a[1])*dy)/norm))
        worst = max(worst, math.hypot(x-a[0]-t*dx, y-a[1]-t*dy))
    return worst


def canonical(points):
    pts = []
    for p in points:
        if not pts or p != pts[-1]:
            pts.append(p)
    if len(pts)<2:
        return []
    if pts[0]!=pts[-1]:
        return min(pts,pts[::-1])
    pts.pop()
    i = pts.index(min(pts))
    pts = pts[i:]+pts[:i]
    return [pts[0]]+min(pts[1:],pts[:0:-1])+[pts[0]]


def sections(points, window, step, tol, ratio, check):
    pts = canonical(points)
    if len(pts)<2:
        return
    ring = pts[0]==pts[-1]
    if ring:
        pts += pts[1:]
    cum = [0.]
    for a,b in zip(pts,pts[1:]):
        cum.append(cum[-1]+dist(a,b))
    total = cum[len(pts)//2] if ring else cum[-1]
    if total < window:
        return

    def point(t):
        j = min(len(pts)-1,max(1,bisect_left(cum,t)))
        f = (t-cum[j-1])/(cum[j]-cum[j-1])
        return tuple(a+f*(b-a) for a,b in zip(pts[j-1],pts[j]))

    def cut(lo,hi):
        return [point(lo)]+pts[bisect_right(cum,lo+1e-7):bisect_left(cum,hi-1e-7)]+[point(hi)]

    # Start a ring at a strong bend to avoid splitting a straight shoreline.
    start = 0.
    if ring:
        def bend(i):
            t = cum[i]
            w = window*.25
            return error([point((t-w)%total),pts[i],point((t+w)%total)])
        start = cum[max(range(len(pts)//2),key=bend)]
    stop = start+total
    step = min(window,step)
    lo = start
    while lo+window<=stop+1e-7:
        check()
        hi = min(stop,lo+window)
        best = None
        while True:
            seg = cut(lo,hi)
            if (hi-lo)>ratio*dist(seg[0],seg[-1])+1e-7 or error(seg)>tol:
                break
            best = seg,lo,hi
            if hi>=stop:
                break
            hi = min(stop,hi+step)
            check()
        if best:
            yield best
            lo = best[2]
        else:
            lo += step


def point_axes(points, gap, tol, minimum, check):
    """Local pairs propose an axis. Validate the entire chain and remove subsets."""
    cells = defaultdict(list)
    used = {}
    for i,(x,y) in enumerate(points):
        cells[math.floor(x/gap),math.floor(y/gap)].append(i)

    def near(p):
        x,y = (math.floor(v/gap) for v in p)
        for a in range(x-1,x+2):
            for b in range(y-1,y+2):
                yield from cells.get((a,b),())

    for i,p in enumerate(points):
        check()
        for j in near(p):
            if j==i or not 0<dist(p,points[j])<=gap:
                continue
            x,y = points[j]
            dx,dy = (x-p[0])/dist(p,points[j]),(y-p[1])/dist(p,points[j])
            chain = [i,j]
            while True:
                check()
                choices = []
                for k in near(points[chain[-1]]):
                    u,v = points[k]
                    along = (u-x)*dx+(v-y)*dy
                    delta = abs((u-p[0])*dy-(v-p[1])*dx)
                    if along>1e-6 and delta<=tol and dist((x,y),(u,v))<=gap:
                        choices.append((along,delta,k))
                if not choices:
                    break
                k = min(choices)[2]
                chain.append(k)
                x,y = points[k]
            if len(chain)>=3:
                ids = frozenset(chain)
                line = [points[k] for k in chain]
                if dist(line[0],line[-1])>=minimum and error(line)<=tol:
                    used.setdefault(ids,chain)
    by_point = defaultdict(list)
    for ids in sorted(used,key=lambda v:(-len(v),sorted(v))):
        check()
        if any(ids<=other for other in by_point[min(ids)]):
            continue
        for i in ids:
            by_point[i].append(ids)
        yield used[ids]


def lighting(lines,z,gt,smooth,percentile,minimum,weak,check):
    """Votes from eight hillshades. Multiple views of one DEM remain one source."""
    from . import local_orientation as local
    pixel = gt[1]
    fields = lin.gradients(z,pixel,pixel,smooth)
    votes = [0]*len(lines)
    for az in range(0,360,45):
        check(az/3.6)
        shade = lin.shade(*fields,az)
        network = next(local.pyramid(shade,gt,0,1,0,percentile,minimum,check,weak))
        index = local.lookup(network,1.5*pixel)
        for i,line in enumerate(lines):
            if i%256==0:
                check(az/3.6)
            _,shared = lin.split_infrastructure(line,index,1.5*pixel,15,50)
            votes[i] += bool(shared)
    return votes


def background(lines,bins,roses):
    hist = np.zeros(bins)
    for line in lines:
        for a,b in zip(line,line[1:]):
            hist[int(lin.bearing([a,b])*bins/180+.5)%bins] += dist(a,b)
    hist *= 100/max(hist.sum(),1.e-12)
    for _,attrs in roses:
        ref = hist[int(attrs[2]*bins/180+.5)%bins]
        attrs.extend([ref,attrs[4]-ref])


def unique(lines,width,angle,pct,check):
    """Retain the longest observation first, clip coincident spans only."""
    from qgis.core import QgsFeature,QgsGeometry,QgsPointXY,QgsSpatialIndex
    index = QgsSpatialIndex()
    accepted = []
    removed = []
    for line in sorted(lines,key=lin.length,reverse=True):
        check()
        geom = QgsGeometry.fromPolylineXY([QgsPointXY(*xy) for xy in line])
        box = geom.boundingBox()
        box.grow(width)
        peers = [accepted[i] for i in index.intersects(box)]
        links = [(a,b) for peer in peers for a,b in zip(peer,peer[1:])]
        parts,drop = lin.split_infrastructure(line,lambda a,b:links,width,angle,pct)
        removed.extend(drop)
        for part in parts:
            f = QgsFeature()
            f.setId(len(accepted))
            f.setGeometry(QgsGeometry.fromPolylineXY([QgsPointXY(*xy) for xy in part]))
            index.addFeature(f)
            accepted.append(part)
    return accepted,removed
