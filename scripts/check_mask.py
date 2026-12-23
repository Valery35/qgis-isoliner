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
    for tool in provider.algorithms():
        if tool.groupId()=="lineaments":
            assert len(tool.shortHelpString())>60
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
    temp = "TEMPORARY_OUTPUT"
    def pixel(out, name):
        return gdal.Open(out[name]).ReadAsArray().item()
    _, _, test = run("density", MASK=mask, CLASSES=temp, IMPACT=temp)
    assert pixel(test, "IMPACT") == 30 and pixel(test, "CLASSES") == 2
    _, _, test = run("density", MASK=network, WINDOW=50, IMPACT=temp)
    assert pixel(test, "IMPACT") == 100
    _, _, test = run("nodes", TOPOLOGY=temp)
    points = list(QgsProcessingUtils.mapLayerFromString(test["TOPOLOGY"],ctx).getFeatures())
    assert sorted(f["kind"] for f in points)==["I","I","I","I","X"]
    assert all(f["conn_br"] == 1 for f in points)
    _, _, initial = run("anomaly", RANK=temp)
    _, _, test = run("anomaly", PREVIOUS=initial["GRID"], STABILITY=temp)
    assert pixel(test,"STABILITY")==100 and pixel(initial,"RANK")==2
    segments = layer("0 0,10 0","15 0,25 0","30 0,40 0")
    tool = registry.createAlgorithmById("isoliner:lineament_merge")
    data, ok = tool.run(dict(INPUT=segments, GAP=6, ANGLE=5, OFFSET=1,
                             OUTPUT=temp, ZONES=temp), ctx, QgsProcessingFeedback())
    assert ok
    zones = list(QgsProcessingUtils.mapLayerFromString(data["ZONES"],ctx).getFeatures())
    assert len(zones)==3 and all(f["total_m"]==30 for f in zones)
    print("PASS 30% / 100% infrastructure, topology, classes, stability, chains")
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
    import math
    import numpy as np
    from grid_isolines import local_orientation as local
    assert abs(run("density", WINDOW=50)[1]-200000/(math.pi*2500)) < .001
    assert abs(run("density", AZIMUTH=90, HALF_ANGLE=5)[1]-10) < .001
    polygon = QgsVectorLayer("Polygon?crs=EPSG:32640", "area", "memory")
    f = QgsFeature()
    f.setGeometry(QgsGeometry.fromWkt(
        "POLYGON ((450000 6420000,450025 6420000,450025 6420100,450000 6420100,450000 6420000))"))
    assert polygon.dataProvider().addFeature(f)
    _, value, outputs = run("density", AREA_MASK=polygon, COVERAGE="TEMPORARY_OUTPUT")
    assert abs(value-175000/7500)<.001, value
    assert gdal.Open(outputs["COVERAGE"]).ReadAsArray().item()==75
    assert run("density", AREA_MASK=polygon, VALID_PCT=80)[1]==-9999
    _,_,maps = run("anomaly", WINDOW=50, ELONG="TEMPORARY_OUTPUT", CROSS="TEMPORARY_OUTPUT")
    assert gdal.Open(maps["ELONG"]).ReadAsArray().item()<1e-6
    assert gdal.Open(maps["CROSS"]).ReadAsArray().item()>.999
    step = np.tile([0.,0.,1.,1.,1.], (4,1))
    grad, rows = local.boundaries(step,(0,100,0,400,0,-100),90)
    assert np.isclose(grad.max(),5.) and len(rows)==8
    assert len(local.join_field(rows,100,float))==2
    assert all(abs(entry[1][1])<1e-6 for entry in rows)
    gt_test = (450000,10,0,6421000,0,-10)
    y,x = np.mgrid[:120,:120]
    surface = (x-60.)**2*.01
    for form, dem in [(1,surface),(2,-surface)]:
        nets = list(local.pyramid(dem,gt_test,form,3,1,80,5,float))
        print("form", form, [len(n) for n in nets])
        assert all(len(n)==1 for n in nets), nets
        support = local.support(nets[0][0],[local.lookup(n,60) for n in nets[1:]],10)
        assert support==3
        from qgis.core import QgsCoordinateReferenceSystem
        path = str(Path(folder)/f"profile-{form}.tif")
        ds = gdal.GetDriverByName("GTiff").Create(path,120,120,1,gdal.GDT_Float32)
        ds.SetProjection(QgsCoordinateReferenceSystem("EPSG:32640").toWkt())
        ds.SetGeoTransform(gt_test)
        ds.GetRasterBand(1).WriteArray(dem)
        ds = None
        tool = registry.createAlgorithmById("isoliner:lineament_extract")
        fb = QgsProcessingFeedback()
        outputs, ok = tool.run(dict(INPUT=path, FORM=form, LEVELS=3, PERSIST=95,
                                   SMOOTH=1, MIN_PIXELS=5, PERCENTILE=80,
                                   SECOND=path, SECOND_LINES=temp, STATS=folder+"/levels.csv",
                                   OUTPUT="TEMPORARY_OUTPUT"),ctx,fb)
        assert ok, fb.textLog()
        assert "SECOND_LINES" in outputs
        assert len(Path(outputs["STATS"]).read_text().splitlines())==7
        layer_out = QgsProcessingUtils.mapLayerFromString(outputs["OUTPUT"],ctx)
        line, = list(layer_out.getFeatures())
        assert line["stable_pct"] == 100 and line["form"] == form and line["hits"] == 3
        assert list(local.pyramid(-dem,gt_test,form,1,1,80,5,float)) == [[]]
    # An independent field with a known mean along the full 100 m trace.
    field = str(Path(folder)/"field.tif")
    ds = gdal.GetDriverByName("GTiff").Create(field,10,10,1,gdal.GDT_Float32)
    ds.SetProjection(network.crs().toWkt())
    ds.SetGeoTransform((450000,10,0,6420100,0,-10))
    band = ds.GetRasterBand(1)
    band.SetNoDataValue(-9999)
    band.WriteArray(np.tile([-9999]+list(range(1,10)),(10,1)))
    band = ds = None
    tool = registry.createAlgorithmById("isoliner:lineament_compare")
    fb = QgsProcessingFeedback()
    peer = layer("450000 6420052,450100 6420052")
    ctx.temporaryLayerStore().addMapLayer(peer)
    result, ok = tool.run(dict(INPUT=network, OTHERS=[peer.id()], MAGNETIC=field,
                                GRAVITY=field, OUTPUT=temp),ctx,fb)
    assert ok, fb.textLog()
    records = list(QgsProcessingUtils.mapLayerFromString(result["OUTPUT"],ctx).getFeatures())
    horizontal = next(ft for ft in records if ft["magnetic_n"]==9)
    assert horizontal["magnetic"]==5 and horizontal["gravity"]==5
    assert horizontal["horizons"]==2
    print("PASS geophysical sampling, 9 valid values, mean 5")
    print("PASS circle, direction, 75% coverage, NoData, cross, gradient, profiles and scales")
    with patch("grid_isolines.osm_overpass.run_query", return_value={"elements": []}) as osm:
        assert abs(run("density", OSM_MASK=True)[1]-20) < .001
        assert "cutline" in osm.call_args.args[0]
    print("PASS 20 / 14 / 0 km per sq km, 60 m removed, crossing retained, nodes, anomaly, OSM")


try:
    with TemporaryDirectory() as folder:
        check(folder)
finally:
    registry.removeProvider(provider)
