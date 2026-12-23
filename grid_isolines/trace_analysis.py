# SPDX-License-Identifier: GPL-2.0-or-later
"""Axial mixtures, circular sampling and transverse scarp measurements."""
import math
from collections import defaultdict
import numpy as np


def families(azimuths, limit=4, check=lambda: None, replicates=0):
    """Fit axial von Mises mixtures by EM, selecting the minimum BIC."""
    angles = np.radians(2*np.asarray(azimuths, float))
    x = np.column_stack((np.cos(angles), np.sin(angles)))
    n = len(x)
    best = math.inf
    # Cap concentration to prevent singular components at identical bearings.
    for k in range(1, min(limit, max(1, n//3))+1):
        for start in range(3 if k > 1 else 1):
            means = (np.arange(k)+start/3)*2*math.pi/k
            weights = np.full(k, 1/k)
            kap = np.full(k, 3.)
            previous = -math.inf
            for iteration in range(100):
                if not iteration % 10:
                    check()
                axes = np.stack((np.cos(means), np.sin(means)))
                logp = (x @ axes)*kap + np.log(weights/(2*math.pi*np.i0(kap)))
                peak = logp.max(axis=1, keepdims=True)
                scores = np.exp(logp-peak)
                denom = scores.sum(axis=1, keepdims=True)
                probs = scores/denom
                likelihood = (peak+np.log(denom)).sum()
                if likelihood-previous < 1e-8*n or iteration == 99:
                    break
                previous = likelihood
                sizes = probs.sum(axis=0).clip(min=1e-10)
                weights = sizes/sizes.sum()
                vectors = probs.T @ x
                means = np.arctan2(vectors[:,1], vectors[:,0])
                r = (np.linalg.norm(vectors,axis=1)/sizes).clip(0, .99999)
                kap = np.where(r < .53, 2*r+r**3+5*r**5/6,
                      np.where(r < .85, -.4+1.39*r+.43/(1-r),
                               1/(r**3-4*r*r+3*r).clip(min=.001))).clip(0, 500)
            bic = (3*k-1)*math.log(n)-2*likelihood
            if bic < best and (k == 1 or min(weights*n) >= 2):
                best = bic
                order = np.argsort(means % (2*math.pi))
                model = (np.degrees(means[order]/2)%180, weights[order], probs[:,order])
    centers, weights, probs = model
    resultant = np.linalg.norm(probs.T @ x,axis=1)/probs.sum(axis=0)
    spread = np.degrees(np.sqrt(-2*np.log(resultant.clip(1e-15,1))))/2
    uncertainty = [None]*len(centers)
    if replicates and n>=3:
        # Conditional axis uncertainty, keeping the selected mixture fixed.
        rng = np.random.default_rng(42)
        errors = []
        for i in range(replicates):
            if i%10==0:
                check()
            counts = np.bincount(rng.integers(n,size=n),minlength=n)
            vectors = probs.T @ (x*counts[:,None])
            angles = np.degrees(np.arctan2(vectors[:,1],vectors[:,0]))/2
            errors.append(np.where(np.linalg.norm(vectors,axis=1)>1e-8,
                                   abs((angles-centers+90)%180-90),np.nan))
        for j,sample in enumerate(np.array(errors).T):
            valid = sample[np.isfinite(sample)]
            if len(valid)>=.9*replicates:
                uncertainty[j] = np.percentile(valid,95)
    for row in probs:
        j = int(np.argmax(row))
        yield [j+1, centers[j], spread[j], 100*weights[j], 100*row[j], len(centers), best, uncertainty[j]]


def crossings(a, b, x, y, radius):
    """Transverse segment/circle intersections, excluding tangencies."""
    u, v = a[0]-x, a[1]-y
    dx, dy = b[0]-a[0], b[1]-a[1]
    aa = dx*dx+dy*dy
    dot = u*dx+v*dy
    disc = aa*radius**2-(u*dy-v*dx)**2
    if disc <= 0:
        return 0
    root = math.sqrt(disc)
    return sum(0 < t < aa for t in (-dot-root,-dot+root))


def scanline(lines, removed, area, gt, shape, radius, bounds, check, study=None):
    from qgis.core import QgsGeometry, QgsPointXY, QgsRectangle
    from .local_orientation import indexed
    segments = indexed((a,b) for line in lines for a,b in zip(line,line[1:]))
    ends = indexed((p,) for line in lines for p in (line[0],line[-1]))
    bends = indexed((p,a,b) for line in lines for a,p,b in zip(line,line[1:],line[2:]))
    gaps = indexed((a,b) for line in removed for a,b in zip(line,line[1:])) if removed else None
    xmin,ymin,xmax,ymax = bounds
    result = {key:np.full(shape,np.nan) for key in ("P21","P20","MEAN_TRACE","N_CROSS","N_END")}
    if study is not None:
        boundary = QgsGeometry(study.constGet().boundary())
    r2 = radius**2
    for i in range(shape[0]):
        y = gt[3]+(i+.5)*gt[5]
        for j in range(shape[1]):
            if j%128 == 0:
                check(100*i/shape[0])
            x = gt[0]+(j+.5)*gt[1]
            point = QgsGeometry.fromPointXY(QgsPointXY(x,y))
            if study is None:
                if min(x-xmin,xmax-x,y-ymin,ymax-y) < radius:
                    continue
            elif not study.contains(point) or boundary.distance(point) < radius:
                continue
            if area is not None and area.distance(point) <= radius:
                continue
            box = QgsRectangle(x-radius,y-radius,x+radius,y+radius)
            def delta(p):
                return (p[0]-x)**2+(p[1]-y)**2-r2
            if gaps and any(min(delta(a),delta(b))<=0 or crossings(a,b,x,y,radius)
                            for a,b in gaps(box)):
                continue
            n = sum(crossings(a,b,x,y,radius) for a,b in segments(box))
            n += sum(delta(p)==0 and delta(a)*delta(b)<0 for p,a,b in bends(box))
            m = sum(delta(p)<0 for (p,) in ends(box))
            result["N_CROSS"][i,j], result["N_END"][i,j] = n,m
            result["P21"][i,j] = 1000*n/(4*radius)
            result["P20"][i,j] = 1e6*m/(2*math.pi*r2)
            if m:
                result["MEAN_TRACE"][i,j] = math.pi*radius*n/(2*m)
    return result


def scarp(x, z):
    """Fit outer flanks and locate the 10–90 percent transition."""
    x,z = np.asarray(x,float), np.asarray(z,float)
    if not np.isfinite(z).all() or len(x)<13:
        return None
    side = max(3,len(x)//4)
    left = np.polyfit(x[:side],z[:side],1)
    right = np.polyfit(x[-side:],z[-side:],1)
    h = right[1]-left[1]
    if abs(h)<1e-7:
        return None
    diff = np.polyval(right-left,x)
    if np.any(diff*h<=0):
        return None
    relative = (z-np.polyval(left,x))/diff
    positions = []
    for threshold in (.1,.9):
        hits = np.flatnonzero((relative[:-1]<threshold)&(relative[1:]>=threshold))
        if len(hits)!=1:
            return None
        j = hits[0]
        positions.append(x[j]+(x[j+1]-x[j])*(threshold-relative[j])/(relative[j+1]-relative[j]))
    width = positions[1]-positions[0]
    if width<=0:
        return None
    error = np.r_[z[:side]-np.polyval(left,x[:side]), z[-side:]-np.polyval(right,x[-side:])]
    return h,width,math.degrees(math.atan2(.8*abs(h),width)),float(np.sqrt(np.mean(error**2)))


def key(pt):
    return round(pt[0],6), round(pt[1],6)


def branches(lines, nodes, cuts, check):
    """Split at crossings, dissolve degree-two joins, label connected components."""
    from qgis.core import QgsGeometry, QgsPointXY
    by_line = defaultdict(list)
    for pt, ids in nodes.items():
        for i in ids:
            by_line[i].append(pt)
    edges = []
    incident = defaultdict(list)
    for i,line in enumerate(lines):
        check()
        geom = QgsGeometry.fromPolylineXY([QgsPointXY(*p) for p in line])
        measures = {0.:key(line[0]),geom.length():key(line[-1])}
        for pt in by_line[i]:
            if pt not in (key(line[0]),key(line[-1])):
                d = geom.lineLocatePoint(QgsGeometry.fromPointXY(QgsPointXY(*pt)))
                if 0 < d < geom.length():
                    measures[d] = pt
        ordered = sorted(measures.items())
        distances = np.cumsum([0.]+[math.dist(a,b) for a,b in zip(line,line[1:])])
        for (start,a),(end,b) in zip(ordered,ordered[1:]):
            middle = line[np.searchsorted(distances,start,side="right"):np.searchsorted(distances,end)]
            if a==b and not middle:
                continue
            incident[a].append(len(edges))
            incident[b].append(len(edges))
            edges.append([a,*middle,b])
    components = {}
    for pt in incident:
        if pt in components:
            continue
        component = len(components)+1
        stack = [pt]
        while stack:
            u = stack.pop()
            if u in components:
                continue
            components[u] = component
            for idx in incident[u]:
                stack.extend((edges[idx][0],edges[idx][-1]))
    def kind(pt):
        if pt in cuts:
            return 'E'
        return 'I' if len(incident[pt])==1 else 'C'
    seen = set()
    rows = []
    lengths = defaultdict(float)
    for p in sorted(incident, key=lambda a:len(incident[a])==2 and a not in cuts):
        for idx in incident[p]:
            if idx in seen:
                continue
            check()
            path = [p]
            while idx not in seen:
                seen.add(idx)
                edge = edges[idx]
                path.extend(edge[1:] if edge[0]==path[-1] else edge[-2::-1])
                end = path[-1]
                if len(incident[end])!=2 or end in cuts:
                    break
                first,second = incident[end]
                idx = second if idx==first else first
            branch_kind = '-'.join(sorted((kind(p),kind(end)),reverse=True))
            if p==end and len(incident[p])==2 and p not in cuts:
                branch_kind = 'loop'
            size = sum(math.dist(a,b) for a,b in zip(path,path[1:]))
            lengths[components[p]] += size
            rows.append((path,[branch_kind,components[p],size]))
    total = sum(lengths.values())
    for _,attrs in rows:
        attrs.append(100*lengths[attrs[1]]/total if total else 0)
    return rows


def geometry(line):
    from qgis.core import QgsGeometry, QgsPointXY
    return QgsGeometry.fromPolylineXY([QgsPointXY(*p) for p in line])


def issues(lines,tolerance,check):
    """Flag near misses, short overshoots, duplicates and shared segments."""
    from qgis.core import QgsFeature,QgsSpatialIndex,QgsPointXY,QgsGeometry
    index = QgsSpatialIndex()
    shapes = []
    for i,line in enumerate(lines):
        check()
        g = geometry(line)
        box = g.boundingBox()
        box.grow(tolerance)
        for j in index.intersects(box):
            h = shapes[j]
            cross = g.intersection(h)
            if cross.length()>1e-7:
                label = 'duplicate' if g.isGeosEqual(h) else 'overlap'
                yield line,[label,i+1,j+1,cross.length()]
                continue
            for u,v,shape,other in ((i,j,g,h),(j,i,h,g)):
                for end in (lines[u][0],lines[u][-1]):
                    point = QgsGeometry.fromPointXY(QgsPointXY(*end))
                    d = point.distance(other)
                    if 1e-7<d<=tolerance:
                        along = shape.lineLocatePoint(point)
                        if not cross.isEmpty():
                            over = min((abs(along-shape.lineLocatePoint(
                                QgsGeometry.fromPointXY(QgsPointXY(pt)))) for pt in cross.vertices()),
                                default=math.inf)
                            if over<=tolerance:
                                yield lines[u],['overshoot',u+1,v+1,over]
                                continue
                        yield lines[u],['gap',u+1,v+1,d]
        feature = QgsFeature(i)
        feature.setGeometry(g)
        index.addFeature(feature)
        shapes.append(g)


def profiles(lines,dem,step,half,check):
    from qgis.core import QgsPointXY
    provider = dem.dataProvider()
    pixel = max(dem.rasterUnitsPerPixelX(),dem.rasterUnitsPerPixelY())
    count = int(half/pixel)
    if count<6 or count>10000:
        raise ValueError
    distances = np.linspace(-half,half,2*count+1)
    for i,line in enumerate(lines):
        g = geometry(line)
        samples = max(1,math.ceil(g.length()/step))
        accepted = []
        for j in range(samples):
            check()
            offset = (j+.5)*g.length()/samples
            pt = g.interpolate(offset).asPoint()
            az = g.interpolateAngle(offset)+math.pi/2
            def coords(t):
                return pt.x()+t*math.sin(az),pt.y()+t*math.cos(az)
            z = []
            for k,t in enumerate(distances):
                if k%512==0:
                    check()
                val,ok = provider.sample(QgsPointXY(*coords(t)),1)
                if not ok or not math.isfinite(val) or (provider.sourceHasNoDataValue(1)
                        and provider.sourceNoDataValue(1)==val):
                    break
                z.append(val)
            fit = scarp(distances,z) if len(z)==len(distances) else None
            if fit:
                h,w,slope,error = fit
                down = (math.degrees(az)+(180 if h>0 else 0))%360
                accepted.append(([coords(-half),coords(half)],[i+1,offset,abs(h),w,slope,down,error]))
        if accepted:
            spread = float(np.std([attrs[2] for _,attrs in accepted]))
            for path,attrs in accepted:
                yield path,attrs+[spread,len(accepted),samples]
