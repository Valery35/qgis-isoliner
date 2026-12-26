# SPDX-License-Identifier: GPL-2.0-or-later
"""2.18. Surface design on a north-up metric grid, independent of Qt."""
import math
import numpy as np

AREAS = ("pad", "fill", "cut", "pit", "dump")
LINES = ("road", "dam", "channel")
BRUSHES = ("brush", "smooth")
DEFAULTS = dict(z=0., end=0., width=10., grade=0., az=0., cut=1.5, fill=2.,
                reach=50., lift=1., step=5., berm=2.)


def validate(op):
    kind = op["kind"]
    p = np.asarray(op["points"], dtype=float)
    required = 3 if kind in AREAS else 2 if kind in LINES else 1
    if kind not in AREAS + LINES + BRUSHES or p.ndim != 2 or p.shape[1] != 2 or len(p) < required:
        raise ValueError("Invalid design geometry")
    if len(p) > 1024 or not np.isfinite(p).all():
        raise ValueError("Invalid or excessive vertices (maximum 1024)")
    if kind in AREAS:
        u, v = (p - p[0]).T
        if abs(np.dot(u, np.roll(v, 1)) - np.dot(v, np.roll(u, 1))) < 1e-8:
            raise ValueError("Empty polygon")
    for k in DEFAULTS:
        if not math.isfinite(op[k]) or abs(op[k]) > 1e8:
            raise ValueError("Invalid parameter: " + k)
    if min(op[k] for k in ("width", "cut", "fill", "reach", "step")) <= 0 or op["berm"] < 0:
        raise ValueError("Invalid width, slope or step")
    return p


def bounds(op):
    p = validate(op)
    r = (op["width"] / 2 if op["kind"] not in AREAS else 0)
    if op["kind"] not in BRUSHES:
        r += op["reach"]
    return p.min(0) - r, p.max(0) + r


def _distance(x, y, p, area, tilt):
    # Project onto the nearest segment. Stations are cumulative plan lengths.
    d2 = np.full((y.size, x.size), np.inf)
    inside = np.zeros_like(d2, dtype=bool)
    station = np.zeros_like(d2)
    if area or len(p) == 1:
        p = np.vstack((p, p[0]))
    length = 0.
    for (a, b), (c, d) in zip(p, p[1:]):
        dx, dy = c - a, d - b
        size = math.hypot(dx, dy)
        if area and dy:
            inside ^= ((b > y) != (d > y)) & (x < a + (y - b) * dx / dy)
        if not size and len(p) > 2:
            continue
        t = np.clip(((x-a)*dx + (y-b)*dy) / (size*size), 0, 1) if size else 0.
        ds = ((x-a)-t*dx)**2 + ((y-b)-t*dy)**2
        value = tilt(a+t*dx, b+t*dy) if area else length + t*size
        station = np.where(ds < d2, value, station)
        np.minimum(d2, ds, out=d2)
        length += size
    if area:
        inside |= d2 < 1e-14
    return np.sqrt(d2), inside, station, length


def _rise(distance, ratio, op):
    if op["kind"] not in ("pit", "dump"):
        return distance / ratio
    h = op["step"]
    n, rest = np.divmod(distance, ratio*h + op["berm"])
    return n*h + np.minimum(h, rest/ratio)


def _attached(mask, seed):
    """Keep only cut/fill connected to the footprint, using horizontal runs."""
    parents = []
    anchors = set()
    rows = []
    prev = []

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for j, row in enumerate(mask):
        edges = np.flatnonzero(np.diff(np.r_[False, row, False]))
        cur = []
        k = 0
        for a, b in edges.reshape(-1, 2):
            idx = len(parents)
            parents.append(idx)
            cur.append((a, b, idx))
            if seed[j, a:b].any():
                anchors.add(idx)
            while k < len(prev) and prev[k][1] <= a:
                k += 1
            q = k
            while q < len(prev) and prev[q][0] < b:
                parents[root(prev[q][2])] = root(idx)
                q += 1
        rows.append(cur)
        prev = cur
    valid = {root(i) for i in anchors}
    out = np.zeros_like(mask)
    for j, row in enumerate(rows):
        for a, b, idx in row:
            if root(idx) in valid:
                out[j, a:b] = True
    return out


def volumes(delta, area):
    return (float(-delta[delta < 0].sum()*area), float(delta[delta > 0].sum()*area))


class Design:
    def __init__(self, base, gt, op):
        self.op = op
        self.base = base
        self.area = abs(gt[1]*gt[5])
        self.pixel = math.hypot(gt[1], gt[5])
        p = validate(op)
        kind = op["kind"]
        x = gt[0] + gt[1]*(np.arange(base.shape[1])[None, :] + .5)
        y = gt[3] + gt[5]*(np.arange(base.shape[0])[:, None] + .5)
        angle = math.radians(op["az"])

        def tilt(u, v):
            return -((u-p[0, 0])*math.sin(angle) + (v-p[0, 1])*math.cos(angle))*op["grade"]/100

        dist, inner, st, length = _distance(x, y, p, kind in AREAS, tilt)
        self.valid = np.isfinite(base)
        if kind in BRUSHES:
            weight = np.maximum(0., 1 - (2*dist/op["width"])**2)**2
            if kind == "smooth":
                z = np.pad(base, 1, constant_values=np.nan)
                total = np.zeros_like(base, dtype=float)
                count = np.zeros_like(base, dtype=int)
                for i in range(3):
                    for j in range(3):
                        view = z[i:i+len(y), j:j+x.size]
                        total += np.where(np.isfinite(view), view, 0)
                        count += np.isfinite(view)
                self.brushed = base + weight*(total/np.maximum(count, 1)-base)
            else:
                self.brushed = base + weight*op["lift"]
            self.inner = (weight > 0) & self.valid
        else:
            if kind in LINES:
                if length == 0:
                    raise ValueError("Zero length")
                half = op["width"]/2
                inner = dist <= half
                self.offset = st/length*(op["end"]-op["z"]) - np.minimum(dist, half)*op["grade"]/100
                dist = np.maximum(0., dist-half)
            else:
                # Batter starts at the edge elevation, even on a tilted pad.
                self.offset = np.where(inner, tilt(x, y), st)
            self.inner = inner & self.valid
            self.dist = np.where(inner, 0., dist)
            self.lower = self.offset - _rise(self.dist, op["fill"], op)
            self.upper = self.offset + _rise(self.dist, op["cut"], op)
        if not self.inner.any():
            raise ValueError("No valid cell centres in footprint")

    def render(self, z=None):
        op = self.op
        if op["kind"] in BRUSHES:
            return self.brushed, False
        level = op["z"] if z is None else z
        a = self.base
        result = np.clip(a, level+self.lower, level+self.upper)
        if op["kind"] in ("fill", "dam", "dump"):
            result = np.maximum(result, a)
        if op["kind"] in ("cut", "channel", "pit"):
            result = np.minimum(result, a)
        active = self.valid & (self.dist <= op["reach"]) & (np.abs(result-a) > 1e-9)
        keep = _attached(active | self.inner, self.inner) & active
        edge = keep & (self.dist + self.pixel >= op["reach"])
        v = np.pad(self.valid, 1)
        boundary = ~(v[1:-1, :-2] & v[1:-1, 2:] & v[:-2, 1:-1] & v[2:, 1:-1])
        clipped = bool(edge.any() or (boundary & (keep | self.inner)).any())
        return np.where(keep, result, a), clipped

    def balance(self, factor=1., target=0.):
        """Target = bank cut times compacted yield minus fill, cubic metres."""
        if self.op["kind"] != "pad" or factor <= 0:
            raise ValueError("Balance requires a pad and a positive yield")
        elev = (self.base-self.offset)[self.valid]
        lo, hi = float(elev.min()), float(elev.max())

        def error(z):
            out, clipped = self.render(z)
            cut, fill = volumes(out-self.base, self.area)
            return cut*factor-fill-target, clipped

        if error(lo)[0] < 0 or error(hi)[0] > 0:
            raise ValueError("Target outside elevation range")
        for _ in range(44):
            mid = (lo+hi)/2
            e, clipped = error(mid)
            if abs(e) < 0.001:
                break
            if e > 0:
                lo = mid
            else:
                hi = mid
        if clipped or abs(e) > .01:
            raise ValueError("Cannot balance: check coverage and slope search distance")
        return mid
