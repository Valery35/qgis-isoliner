"""Derived lineament indicators. Angles are axial, distances are in metres."""
import math
import numpy as np


def classes(grid):
    """Six background classes, finite cells only. A constant field is background."""
    out = np.full(grid.shape, np.nan)
    valid = np.isfinite(grid)
    if valid.any():
        values = grid[valid].astype(float)
        mean, sigma = values.mean(), values.std()
        out[valid] = (2 if not sigma else
                      1 + np.searchsorted(mean + sigma*np.arange(-1, 4), values, side="left"))
    return out


def rotation(angles):
    """Largest turn between a local axis and a four-connected neighbour."""
    out = np.full(angles.shape, np.nan)
    for axis in (0, 1):
        a, b = angles.swapaxes(0, axis), out.swapaxes(0, axis)
        delta = abs((a[1:] - a[:-1] + 90) % 180 - 90)
        b[1:] = np.fmax(b[1:], delta)
        b[:-1] = np.fmax(b[:-1], delta)
    return out


def topology(lines, intersections):
    """Degree counts arms, including both arms of a through-going trace."""
    ends = {}
    for i, line in enumerate(lines):
        for x, y in (line[0], line[-1]):
            ends.setdefault((round(x, 6), round(y, 6)), set()).add(i)
    for point in sorted(ends.keys() | intersections.keys()):
        terminal = ends.get(point, set())
        ids = terminal | intersections.get(point, set())
        degree = 2*len(ids) - len(terminal)
        yield point, len(ids), degree, {1:'I', 2:'V', 3:'Y', 4:'X'}.get(degree, 'M')


def ring_relations(items, check):
    """Count near-concentric, strictly nested and intersecting pairs once."""
    counts = np.zeros((len(items), 3), dtype=int)
    order = sorted(range(len(items)), key=lambda i: items[i][0]-items[i][2])
    active = []
    for i in order:
        check()
        x, y, r = items[i][:3]
        active = [j for j in active if items[j][0]+items[j][2] >= x-r]
        for j in active:
            u, v, s = items[j][:3]
            d = math.hypot(x-u, y-v)
            if d <= 1 and r != s:
                kind = 0
            elif d < abs(r-s):
                kind = 1
            elif abs(r-s) < d < r+s:
                kind = 2
            else:
                continue
            counts[i, kind] += 1
            counts[j, kind] += 1
        active.append(i)
    return counts


def ring_maps(items, surface, cell, step):
    size = max(1, round(step/cell))
    h, w = surface.shape
    shape = ((h+size-1)//size, (w+size-1)//size)
    count, total, valid = (np.zeros(shape) for _ in range(3))
    for row in range(shape[0]):
        slab = surface[row*size:(row+1)*size]
        valid[row] = np.add.reduceat(np.isfinite(slab).sum(axis=0), np.arange(0,w,size))
    for x, y, r, *_ in items:
        key = int(y)//size, int(x)//size
        count[key] += 1
        total[key] += r*cell
    with np.errstate(divide='ignore', invalid='ignore'):
        return (np.where(valid>0, count*1e6/(valid*cell**2), np.nan),
                np.where((count>0)&(valid>0), total/count, np.nan), size*cell)
