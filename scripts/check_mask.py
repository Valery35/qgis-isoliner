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
    def call(name, **params):
        alg = registry.createAlgorithmById("isoliner:lineament_"+name)
        fb = QgsProcessingFeedback()
        outputs, ok = alg.run(params,ctx,fb)
        assert ok, fb.textLog()
        return outputs

    def features(outputs,key):
        return list(QgsProcessingUtils.mapLayerFromString(outputs[key],ctx).getFeatures())

    masked = call("nodes", INPUT=layer(road), MASK=mask, CELL=100, GRID=temp,
                  TOPOLOGY=temp, BRANCHES=temp)
    ends = features(masked,"TOPOLOGY")
    assert sorted(f["kind"] for f in ends)==["E","E","I","I"]
    assert {round(f.geometry().asPoint().x()) for f in ends if f["cut_by"]=="mask"}=={450020,450080}
    assert all(f["unknown_pc"]==100 for f in ends)
    assert sum(f["len_m"] for f in features(masked,"BRANCHES"))==40
    branches = features(call("nodes", INPUT=network, GRID=temp, BRANCHES=temp),"BRANCHES")
    assert len(branches)==4 and all(f["branch"]=="I-C" and f["comp_pct"]==100 for f in branches)
    area_nodes = call("nodes", INPUT=network, AREA_MASK=polygon, GRID=temp, TOPOLOGY=temp)
    assert sum(f["cut_by"]=="area" for f in features(area_nodes,"TOPOLOGY"))==1
    print("PASS E nodes at 20/80 m, branch length 40 m, four I-C branches and area boundary")

    circle = call("density",INPUT=network,WINDOW=40,CELL=100,GRID=temp,
                  P21=temp,P20=temp,N_CROSS=temp,N_END=temp,MEAN_TRACE=temp)
    assert pixel(circle,"N_CROSS")==4 and pixel(circle,"N_END")==0
    assert pixel(circle,"P21")==25 and pixel(circle,"P20")==0 and pixel(circle,"MEAN_TRACE")==-9999
    for extra in [dict(MASK=mask),dict(AREA_MASK=polygon),dict(STUDY=polygon)]:
        invalid = call("density",INPUT=network,WINDOW=40,CELL=100,GRID=temp,P21=temp,**extra)
        assert pixel(invalid,"P21")==-9999
    partial = layer(road,crossing,"450050 6420060,450050 6420080")
    circle = call("density",INPUT=partial,WINDOW=40,CELL=100,GRID=temp,
                  P21=temp,P20=temp,N_CROSS=temp,N_END=temp,MEAN_TRACE=temp)
    assert pixel(circle,"N_END")==2 and np.isclose(pixel(circle,"MEAN_TRACE"),40*np.pi)
    print("PASS Mauldon P21=25, P20=0, mean NoData, masked NoData, mean 40*pi")

    duplicate = layer(road,road,"450101 6420050,450130 6420050","450070 6420040,450070 6420051")
    flags = call("merge", INPUT=duplicate, CHECK_TOL=2, ISSUES=temp, OUTPUT=temp,GAP=0)
    assert {"duplicate","gap","overshoot"} <= {f["issue"] for f in features(flags,"ISSUES")}
    axes = layer(*([road,crossing]*6))
    rose = call("rose",INPUT=axes,OUTPUT=folder+"/sets.html",FAMILIES=temp,BOOT=100)
    assert {f["set_id"] for f in features(rose,"FAMILIES")}=={1,2}
    source = layer("450000 6420050,450060 6420050")
    other = layer("450040 6420050,450100 6420050")
    test = call("anomaly",INPUT=network,GRID=temp,SOURCES=[source,other,layer(crossing)],
                GROUPS="DEM, SAR, SAR, DEM",SRC_WIDTH=2,REPRO=temp)
    data = features(test,"REPRO")
    assert sorted((f["n_src"],f["n_match"],f["best_m"]) for f in data)==[(1,0,0),(1,1,100)]
    print("PASS geometry diagnostics, two axial families, grouped source union")

    dem_path = str(Path(folder)/"step.tif")
    ds = gdal.GetDriverByName("GTiff").Create(dem_path,120,120,1,gdal.GDT_Float32)
    ds.SetProjection(QgsCoordinateReferenceSystem("EPSG:32640").toWkt())
    ds.SetGeoTransform(gt_test)
    ds.GetRasterBand(1).WriteArray(np.clip(x-55,0,10))
    ds = None
    profiles = call("compare",INPUT=layer("450600 6420000,450600 6420900"),
                    OUTPUT=temp,DEM=dem_path,HALF_PROFILE=200,PROFILE_STEP=100,SCARPS=temp)
    scarps = features(profiles,"SCARPS")
    assert len(scarps)==9 and all(np.isclose(f["height_m"],10) and np.isclose(f["width_m"],80)
                                 and np.isclose(f["down_deg"],270) for f in scarps)
    print("PASS 9 profiles, 10 m high, 80 m transition, west-facing")

    boundary = call("nodes", INPUT=layer(road), GRID=temp, EDGE_MASK=polygon, TOPOLOGY=temp)
    assert sum(f["cut_by"]=="border" for f in features(boundary,"TOPOLOGY"))==1
    # A two-arm join is not a new branch. A separate trace contributes 25 percent.
    joined = layer("0 0,10 0","10 0,30 0","0 50,10 50")
    graph = call("nodes",INPUT=joined,GRID=temp,BRANCHES=folder+"/branches.gpkg")
    from osgeo import ogr
    ds = ogr.Open(graph["BRANCHES"].split("|")[0])
    out = [dict(f.items()) for f in ds.GetLayer(0)]
    ds = None
    assert sorted(f["comp_pct"] for f in out)==[25,75]
    assert all(f["branch"]=="I-I" for f in out)
    tee = layer("0 0,20 0","10 10,10 0","10 10,20 10","0 10,10 10")
    graph = call("nodes",INPUT=tee,GRID=temp,BRANCHES=temp,TOPOLOGY=temp)
    graph_rows = features(graph,"BRANCHES")
    assert sorted(f["branch"] for f in graph_rows)==["C-C"]+["I-C"]*4
    assert all(np.isclose(f["conn_br"],1.2) for f in features(graph,"TOPOLOGY"))
    print("PASS survey boundary, degree-two join, GPKG components 25/75 and two Y junctions")

    ramp = str(Path(folder)/"weak.tif")
    ds = gdal.GetDriverByName("GTiff").Create(ramp,120,120,1,gdal.GDT_Float32)
    ds.SetProjection(QgsCoordinateReferenceSystem("EPSG:32640").toWkt())
    ds.SetGeoTransform(gt_test)
    band = ds.GetRasterBand(1)
    heights = np.where(x>=60, np.where(y<50,10.,6.),0.)
    heights[90:93,:]=-9999
    band.SetNoDataValue(-9999)
    band.WriteArray(heights)
    band = ds = None
    def traces(low):
        result = call("extract",INPUT=ramp,WEAK_PCT=low,MIN_PIXELS=8,
                      PERCENTILE=99.8,SMOOTH=0,OUTPUT=temp)
        return [f.geometry().boundingBox() for f in features(result,"OUTPUT")]
    strong,extended = traces(100),traces(50)
    assert max(g.height() for g in extended)>max(g.height() for g in strong)
    assert all(g.yMinimum()>6420070 or g.yMaximum()<6420100 for g in extended)
    print("PASS continuation reaches weak pixels and stops at NoData")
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
