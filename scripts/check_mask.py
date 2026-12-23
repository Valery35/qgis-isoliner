"""Run with python-qgis to check lineament filtering on metric layers."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qgis.testing import start_app
app = start_app()
from qgis.core import (QgsApplication, QgsVectorLayer, QgsFeature, QgsGeometry,
                       QgsProcessingContext, QgsProcessingFeedback, QgsProcessingUtils)
from grid_isolines.provider import GridIsolinesProvider
from osgeo import gdal

registry = QgsApplication.processingRegistry()
provider = GridIsolinesProvider()
assert registry.addProvider(provider)


def layer(*lines):
    result = QgsVectorLayer("LineString?crs=EPSG:32640", "test", "memory")
    for line in lines:
        f = QgsFeature()
        f.setGeometry(QgsGeometry.fromWkt("LINESTRING ("+line+")"))
        assert result.dataProvider().addFeature(f)
    return result


def check(folder):
    ctx = QgsProcessingContext()
    ctx.setTemporaryFolder(folder)
    road = "450000 6420050,450100 6420050"
    crossing = "450050 6420000,450050 6420100"
    network = layer(road, crossing)
    mask = layer("450080 6420051,450020 6420051")

    def run(name, **args):
        tool = registry.createAlgorithmById("isoliner:lineament_"+name)
        fb = QgsProcessingFeedback()
        outputs, ok = tool.run(dict(INPUT=network, CELL=100, GRID="TEMPORARY_OUTPUT", **args), ctx, fb)
        assert ok, fb.textLog()
        ds = gdal.Open(outputs["GRID"])
        return ds.GetGeoTransform(), ds.ReadAsArray().item(), outputs

    gt, value, _ = run("density")
    assert abs(value-20) < .001, value
    same, value, result = run("density", MASK=mask, EXCLUDED="TEMPORARY_OUTPUT")
    assert gt == same and abs(value-14) < .001, value
    dropped = QgsProcessingUtils.mapLayerFromString(result["EXCLUDED"], ctx)
    assert sum(f.geometry().length() for f in dropped.getFeatures()) == 60
    assert abs(run("density", MASK=mask, MASK_COVER=65)[1]-20) < .001
    assert run("density", MASK=network)[:2] == (gt, 0)
    merge = registry.createAlgorithmById("isoliner:lineament_merge")
    merged, ok = merge.run(dict(INPUT=network, MASK=mask, GAP=100, ANGLE=10,
                                 OFFSET=5, OUTPUT="TEMPORARY_OUTPUT"), ctx, QgsProcessingFeedback())
    assert ok
    out = QgsProcessingUtils.mapLayerFromString(merged["OUTPUT"], ctx)
    assert sorted(f.geometry().length() for f in out.getFeatures()) == [20, 20, 100]
    assert run("nodes", MASK=mask)[1] == 0
    assert run("anomaly", MASK=network)[1] == 0
    with patch("grid_isolines.osm_overpass.run_query", return_value={"elements": []}) as osm:
        assert abs(run("density", OSM_MASK=True)[1]-20) < .001
        assert "cutline" in osm.call_args.args[0]
    print("PASS 20 / 14 / 0 km per sq km, 60 m removed, crossing retained, nodes, anomaly, OSM")


try:
    with TemporaryDirectory() as folder:
        check(folder)
finally:
    registry.removeProvider(provider)
