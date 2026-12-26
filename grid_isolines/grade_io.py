# SPDX-License-Identifier: GPL-2.0-or-later
"""Windowed DEM access, project replay and export for tool 2.18."""
import json
import os
from pathlib import Path
import numpy as np
from osgeo import gdal, osr
from .grading import Design, bounds, volumes


class Terrain:
    def __init__(self, path):
        self.path = path
        self.ds = gdal.Open(path)
        if not self.ds:
            raise ValueError("Cannot read DEM")
        ds = self.ds
        self.gt = ds.GetGeoTransform()
        self.w, self.h = ds.RasterXSize, ds.RasterYSize
        self.srs = osr.SpatialReference()
        self.srs.ImportFromWkt(ds.GetProjection())
        if not self.srs.IsProjected() or abs(self.srs.GetLinearUnits()-1) > 1e-8:
            raise ValueError("DEM must be projected in metres")
        _, dx, rx, _, ry, dy = self.gt
        if rx or ry or dx <= 0 or dy >= 0:
            raise ValueError("North-up DEM required")
        self.band = ds.GetRasterBand(1)
        if self.band.GetUnitType().lower() not in ("", "m", "metre", "meter", "meters", "metres"):
            raise ValueError("Heights must be in metres")
        self.area = -dx*dy

    def window(self, op):
        (xmin, ymin), (xmax, ymax) = bounds(op)
        x, dx, _, y, _, dy = self.gt
        i = max(0, int((xmin-x)/dx)-2)
        j = max(0, int((ymax-y)/dy)-2)
        w = min(self.w, int((xmax-x)/dx)+3)-i
        h = min(self.h, int((ymin-y)/dy)+3)-j
        if min(w, h) <= 0:
            raise ValueError("Outside DEM")
        if max(w,h) > 4096 or w*h > 1500000 or w*h*len(op["points"]) > 40000000:
            raise ValueError("Reduce the edit extent or number of vertices")
        return i, j, w, h

    def read(self, window):
        b = self.band
        data = b.ReadAsArray(*window).astype(float)
        if not b.GetMaskFlags() & gdal.GMF_ALL_VALID:
            data[b.GetMaskBand().ReadAsArray(*window) == 0] = np.nan
        scale = b.GetScale()
        data = data * (1 if scale is None else scale) + (b.GetOffset() or 0)
        data[~np.isfinite(data)] = np.nan
        return data

    def sample(self, x, y):
        gt = self.gt
        i, j = int(np.floor((x-gt[0])/gt[1])), int(np.floor((y-gt[3])/gt[5]))
        if 0 <= i < self.w and 0 <= j < self.h:
            return float(self.read((i, j, 1, 1))[0, 0])
        return np.nan

    def replay(self, ops, balance=None):
        if not isinstance(ops, list) or len(ops) > 256:
            raise ValueError('Expected up to 256 operations')
        if not ops:
            raise ValueError("Empty project")
        windows = [self.window(op) for op in ops]
        i, j = min(t[0] for t in windows), min(t[1] for t in windows)
        w = max(t[0]+t[2] for t in windows)-i
        h = max(t[1]+t[3] for t in windows)-j
        if w*h > 2400000 or sum(t[2]*t[3] for t in windows) > 6000000:
            raise ValueError("Edit area too large. Split into local projects")
        self.win = (i, j, w, h)
        self.base = self.read(self.win)
        self.z = self.base.copy()
        self.clipped = False
        x, dx, _, y, _, dy = self.gt
        for n, (op, (u, v, a, b)) in enumerate(zip(ops, windows)):
            part = self.z[v-j:v-j+b, u-i:u-i+a]
            design = Design(part, (x+dx*u, dx, 0, y+dy*v, 0, dy), op)
            if balance and n == len(ops)-1:
                return design.balance(*balance)
            out, clipped = design.render()
            self.last_volumes = volumes(out-part, self.area)
            part[:] = out
            self.clipped |= clipped
        self.delta = self.z-self.base
        return volumes(self.delta, self.area)

    def plan(self, ops):
        return dict(version=1, projection=self.ds.GetProjection(), operations=ops)

    def load(self, path):
        with open(path, encoding="utf-8") as f:
            plan = json.load(f)
        other = osr.SpatialReference()
        other.ImportFromWkt(plan["projection"])
        if plan["version"] != 1 or not self.srs.IsSame(other):
            raise ValueError("Project and DEM must have the same CRS")
        ops = plan["operations"]
        self.replay(ops)
        return ops

    def write(self, name, diff=False, feedback=None):
        path = Path(name)
        if path.suffix.lower() not in (".tif", ".tiff") or path.exists():
            raise ValueError("Choose a new GeoTIFF file")
        if self.clipped:
            raise ValueError("Incomplete slopes. Increase search distance or check DEM coverage")
        dest = gdal.GetDriverByName("GTiff").Create(
            str(path), self.w, self.h, 1, gdal.GDT_Float64,
            options=["TILED=YES", "COMPRESS=DEFLATE", "PREDICTOR=3", "BIGTIFF=IF_SAFER"])
        if dest is None:
            raise OSError("Cannot create GeoTIFF")
        try:
            dest.SetProjection(self.ds.GetProjection())
            dest.SetGeoTransform(self.gt)
            band = dest.GetRasterBand(1)
            band.SetNoDataValue(float("nan"))
            band.SetUnitType("m")
            i, j, w, h = self.win
            for y in range(0, self.h, 512):
                if feedback:
                    if feedback.isCanceled():
                        raise ValueError("Cancelled")
                    feedback.setProgress(100*y/self.h)
                for x in range(0, self.w, 512):
                    a, b = min(512, self.w-x), min(512, self.h-y)
                    block = self.read((x, y, a, b))
                    if diff:
                        block[np.isfinite(block)] = 0.
                    left, right = max(i, x), min(i+w, x+a)
                    top, bottom = max(j, y), min(j+h, y+b)
                    if left < right and top < bottom:
                        values = self.delta if diff else self.z
                        block[top-y:bottom-y, left-x:right-x] = values[top-j:bottom-j, left-i:right-i]
                    if band.WriteArray(block, x, y) != 0:
                        raise OSError("Cannot write GeoTIFF")
            if dest.FlushCache() not in (None, 0):
                raise OSError("Cannot flush GeoTIFF")
            band = dest = None
        except Exception:
            band = dest = None
            if path.exists():
                os.remove(str(path))
            raise
