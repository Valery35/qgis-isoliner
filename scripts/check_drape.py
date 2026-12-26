"""Run with python-qgis to check 2.09 against an artificial 30 m DEM."""
from pathlib import Path
import sys
import tempfile

import numpy as np
from osgeo import gdal, osr
from qgis.testing import start_app
from qgis.core import (QgsApplication, QgsCoordinateTransform, QgsFeature,
                       QgsGeometry, QgsPointXY, QgsProcessingContext,
                       QgsProcessingFeedback, QgsVectorLayer)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grid_isolines.provider import GridIsolinesProvider

app = start_app()
registry = QgsApplication.processingRegistry()
provider = GridIsolinesProvider()
assert registry.addProvider(provider)


def run(layer, field=None, mode=0):
    tool = registry.createAlgorithmById("isoliner:contourresidual")
    ctx, fb = QgsProcessingContext(), QgsProcessingFeedback()
    target = root / (layer.name() + ".gpkg")
    args = dict(CONTOURS=layer, DEM=str(path), OUTPUT=str(target),
                OUTPUT_HTML=str(root / "report.html"), SAMPLING=mode)
    if field:
        args["FIELD"] = field
    valid, msg = tool.checkParameterValues(args, ctx)
    assert valid, msg
    result, ok = tool.run(args, ctx, fb)
    assert ok, fb.textLog()
    output = QgsVectorLayer(result["OUTPUT"], "result", "ogr")
    assert output.isValid() and Path(result["OUTPUT_HTML"]).is_file()
    assert output.crs() == layer.crs()
    return list(output.getFeatures())


def add(layer, geom):
    f = QgsFeature(layer.fields())
    f.setGeometry(geom)
    f.setAttributes([400., 13.] if layer.fields().count() else [])
    assert layer.dataProvider().addFeature(f)


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    root = Path(folder)
    path = root / "dem.tif"
    a, b = 404.8929138183594, 409.25701904296875
    ds = gdal.GetDriverByName("GTiff").Create(str(path), 7, 7, 1, gdal.GDT_Float32)
    ds.SetGeoTransform((0, 30, 0, 210, 0, -30))
    sr = osr.SpatialReference()
    sr.ImportFromEPSG(3857)
    ds.SetProjection(sr.ExportToWkt())
    data = np.tile(a + (np.arange(7) - 3) * (b - a), (7, 1))
    data[1, 1] = -9999
    ds.GetRasterBand(1).SetNoDataValue(-9999)
    ds.GetRasterBand(1).WriteArray(data)
    ds = None

    v = QgsVectorLayer("Point?crs=EPSG:3857", "points", "memory")
    for x, y in [(105, 105), (119, 105), (212, 105), (2, 105), (45, 165)]:
        add(v, QgsGeometry.fromPointXY(QgsPointXY(x, y)))
    rows = run(v)
    assert [r["STATUS"] for r in rows] == ["OK", "OK", "OUTSIDE", "EDGE", "NODATA"]
    assert rows[1]["Z_CELL"] == a
    assert abs(rows[1].geometry().constGet().z() - 406.929496) < 1e-5
    assert all(np.isnan(r.geometry().constGet().z()) for r in rows[2:])

    w = QgsVectorLayer("PointZM?crs=EPSG:3857&field=elev:double&field=z_dem:double",
                       "wells", "memory")
    for x in (119, 212):
        add(w, QgsGeometry.fromWkt("POINT ZM (%s 105 390 67)" % x))
    r, outside = run(w, "elev", 1)
    assert r["Z_ORIG"] == 390 and r["Z_SRC"] == 400 and r["DZ"] == a - 400
    assert r["z_dem"] == 13 and r["Z_DEM_1"] == a
    assert r.geometry().constGet().m() == 67 and outside.geometry().constGet().z() == 390

    geo = QgsVectorLayer("Point?crs=EPSG:4326", "geo", "memory")
    xy = QgsCoordinateTransform(v.crs(), geo.crs(), QgsProcessingContext().transformContext()).transform(119, 105)
    add(geo, QgsGeometry.fromPointXY(xy))
    p = run(geo)[0].geometry().constGet().clone()
    assert p.x() == xy.x() and p.y() == xy.y() and abs(p.z() - rows[1]["Z_DEM"]) < 1e-7

    lines = QgsVectorLayer("LineString?crs=EPSG:3857&field=elev:double&field=z_dem:double",
                           "lines", "memory")
    add(lines, QgsGeometry.fromWkt("LINESTRING(105 105,105 75)"))
    row = run(lines, "elev")[0]
    assert row["z_dem"] == a and row["resid"] == round(400 - a, 2)
print("PASS 2.09")
