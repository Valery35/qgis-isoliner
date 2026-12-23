# SPDX-License-Identifier: GPL-2.0-or-later
"""Local axial statistics and relief profiles. Coordinates in metres."""
import math
import numpy as np
from . import lineaments as lin


def profiles(z, pixel, passes, form):
    """Dominant transverse curvature and normal slope zero crossings."""
    gx, gy = lin.gradients(z, pixel, pixel, passes)
    xx = np.gradient(gx, pixel, axis=1)
    yy, xy = np.gradient(gy, pixel, axis=0), np.gradient(gx, pixel, axis=0)
    angle = .5*np.arctan2(2*xy, xx-yy)
    spread = np.hypot(xx-yy, 2*xy)
    if form == 2:
        angle += math.pi/2
    strength = .5*(spread + (xx+yy)*(1 if form == 1 else -1))
    u, v = np.cos(angle), np.sin(angle)
    # Interpolate the extremum offset along the normal. Keep only the centre pixel.
    slope = gx*u + gy*v
    offset = np.divide(slope, strength*pixel, out=np.full_like(slope, np.inf), where=strength>0)
    valid = np.isfinite(strength) & (strength > 0) & (offset >= -.5) & (offset < .5)
    score = np.where(valid, strength, 0.)
    return (u*score, v*score)


def pyramid(z, gt, form, levels, smooth, percentile, minimum, check, weak_pct=100):
    for level in range(levels):
        if level:
            rows, cols = (i//2 for i in z.shape)
            if min(rows, cols) < 5:
                break
            z = z[:2*rows, :2*cols].reshape(rows,2,cols,2).mean(axis=(1,3))
        pixel = gt[1]*2**level
        fields = profiles(z, pixel, smooth, form) if form else lin.gradients(z, pixel, pixel, smooth)
        paths = lin.extract(*fields, percentile, minimum, check, positive_only=bool(form), weak_pct=weak_pct)
        yield [[(gt[0]+(x+.5)*pixel, gt[3]+(y+.5)*gt[5]*2**level) for x,y in path] for path in paths]


def support(line, networks, pixel):
    """Count scales with aligned support over at least half the candidate."""
    hits = 1
    for level, candidates in enumerate(networks, 1):
        _, overlap = lin.split_infrastructure(line, candidates, pixel*2**level*1.5, 15, 50)
        hits += bool(overlap)
    return hits


def clip(a, b, x, y, radius, cell, last_x, last_y):
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = math.hypot(dx, dy)
    if not length:
        return 0.
    px, py = a[0]-x, y-a[1]
    if radius:
        mid = (-px*dx+py*dy)/length
        chord2 = radius**2 - ((px*dy+py*dx)/length)**2
        if chord2 <= 0:
            return 0.
        half = math.sqrt(chord2)
        return max(0., min(length, mid+half)-max(0., mid-half))
    lo, hi = 0., 1.
    half = cell/2
    for start, delta, last in ((px, dx, last_x), (py, -dy, last_y)):
        if delta == 0:
            if abs(start)>half or (start==half and not last):
                return 0.
        else:
            t, u = (-half-start)/delta, (half-start)/delta
            lo, hi = max(lo, min(t,u)), min(hi, max(t,u))
    return max(0., hi-lo)*length


def moments(pairs):
    total = sum(size for _, size in pairs)
    if not total:
        return math.nan, math.nan, math.nan
    def moment(n):
        return sum(size*complex(math.cos(n*a), math.sin(n*a)) for a,size in pairs)/total
    z = moment(2)
    elong = min(1., abs(z))
    return .5*math.atan2(z.imag,z.real) % math.pi, elong, min(1., abs(moment(4)))*(1-elong)


def gradient(values, step):
    """No differencing across masked cells."""
    result = []
    for axis in (1,0):
        v = np.zeros_like(values)
        if values.shape[axis] > 1:
            v = np.gradient(values, step/1000., axis=axis)
        v[~np.isfinite(values)] = np.nan
        result.append(v)
    return result


def segment(x, y, angle, size):
    dx, dy = size*.5*math.sin(angle), size*.5*math.cos(angle)
    return [(x-dx,y-dy),(x+dx,y+dy)]


def indexed(items):
    from qgis.core import QgsFeature, QgsGeometry, QgsPointXY, QgsSpatialIndex
    index, parts = QgsSpatialIndex(), []
    for item in items:
        f = QgsFeature(len(parts))
        f.setGeometry(QgsGeometry.fromPolylineXY([QgsPointXY(*p) for p in item])
                      if len(item)>1 else QgsGeometry.fromPointXY(QgsPointXY(*item[0])))
        parts.append(item)
        index.addFeature(f)
    def query(box):
        return (parts[i] for i in index.intersects(box))
    return query


def lookup(lines, width):
    from qgis.core import QgsRectangle
    query = indexed((a,b) for line in lines for a,b in zip(line,line[1:]))
    def find(a,b):
        box = QgsRectangle(*a,*b)
        box.grow(width)
        return query(box)
    return find


def grid(lines, extent, nodes, area, cell, radius, valid, check, bins=0, min_axis=.35):
    from qgis.core import QgsGeometry, QgsPointXY, QgsRectangle
    xmin = min(x for line in extent for x,y in line)
    ymax = max(y for line in extent for x,y in line)
    nx = max(1, math.ceil((max(x for line in extent for x,y in line)-xmin)/cell))
    ny = max(1, math.ceil((ymax-min(y for line in extent for x,y in line))/cell))
    if nx*ny > 2000000:
        raise OverflowError
    query = indexed((a,b) for line in lines for a,b in zip(line,line[1:]))
    points = indexed((pt,) for pt in nodes) if nodes else None
    arrays = {k:np.full((ny,nx),np.nan) for k in ('length','count','ELONG','CROSS','COVERAGE')}
    if bins:
        arrays["AZ"] = np.full((ny,nx),np.nan)
    roses, axes = [], []
    half = radius or cell/2
    full = math.pi*half**2 if radius else cell**2
    for i in range(ny):
        y = ymax-(i+.5)*cell
        for j in range(nx):
            if (i*nx+j)%256==0:
                check(100*(i*nx+j)/(nx*ny))
            x = xmin+(j+.5)*cell
            box = QgsRectangle(x-half,y-half,x+half,y+half)
            fraction = 1.
            if area is not None and area.intersects(box):
                window = (QgsGeometry.fromPointXY(QgsPointXY(x,y)).buffer(radius,64)
                          if radius else QgsGeometry.fromRect(box))
                cut = area.intersection(window)
                if cut.lastError():
                    raise ValueError(cut.lastError())
                fraction = max(0.,1-cut.area()/window.area())
            arrays['COVERAGE'][i,j] = fraction*100.
            if fraction<1e-10 or fraction*100 + 1e-8 < valid:
                continue
            pairs = []
            for a,b in query(box):
                size = clip(a,b,x,y,radius,cell,j==nx-1,i==ny-1)
                if size>0:
                    pairs.append((math.radians(lin.bearing((a,b))),size))
            count = 0
            if points:
                for ((px,py),) in points(box):
                    if radius:
                        count += (px-x)**2+(py-y)**2 <= radius**2
                    elif (j==nx-1 or px<x+half) and (i==ny-1 or py>y-half):
                        count += 1
            arrays['count'][i,j] = count*1e6/(full*fraction)
            total = sum(v for a,v in pairs)
            arrays['length'][i,j] = total*1000/(full*fraction)
            if not total:
                continue
            angle, elong, cross = moments(pairs)
            arrays['ELONG'][i,j], arrays['CROSS'][i,j] = elong, cross
            if bins:
                hist = np.zeros(bins)
                for a,size in pairs:
                    hist[int(a*bins/math.pi+.5)%bins] += size
                for k in np.flatnonzero(hist):
                    az = math.pi*int(k)/bins
                    roses.append((segment(x,y,az,.9*cell*hist[k]/hist.max()),
                                  [x,y,math.degrees(az),float(hist[k]),100*hist[k]/total]))
                if elong>=min_axis and elong>1e-8:
                    arrays["AZ"][i,j] = math.degrees(angle)
                    axes.append((segment(x,y,angle,cell*elong),[x,y,math.degrees(angle),elong,total]))
    return arrays, (xmin,cell,0,ymax,0,-cell), roses, axes


def boundaries(values, gt, percentile):
    gx,gy = gradient(values,gt[1])
    mag = np.hypot(gx,gy)
    mask = np.isfinite(mag) & (mag>0)
    rows = []
    if mask.any():
        threshold = np.percentile(mag[mask],percentile)
        for i,j in zip(*np.where(mask & (mag>=threshold))):
            x,y = gt[0]+(j+.5)*gt[1],gt[3]+(i+.5)*gt[5]
            az = math.atan2(gy[i,j],gx[i,j]) % math.pi
            rows.append((segment(x,y,az,gt[1]),[float(mag[i,j]),math.degrees(az)]))
    return mag, rows

def join_field(rows, cell, check):
    """Trace neighbouring, similarly oriented ticks without spanning a missing cell."""
    if not rows:
        return []
    parts, samples = [], {}
    for (a,b), values in rows:
        x,y = (a[0]+b[0])/2, (a[1]+b[1])/2
        part = segment(x,y,math.radians(lin.bearing((a,b))),.6*cell)
        parts.append(part)
        samples[part[0]] = samples[part[1]] = values
    result = []
    for path in lin.merge(parts,.92*cell,30,.38*cell,check):
        mean = np.mean([samples[p] for p in path],axis=0)
        if len(mean)==2:
            mean[1] = lin.bearing(path)
        else:
            mean[2] = lin.bearing(path)
        result.append((path,mean))
    return result
