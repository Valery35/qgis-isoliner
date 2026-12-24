"""Integration checks with python-qgis. Optional path to Isoliner-Hydro sample."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from qgis.testing import start_app
app=start_app()
from qgis.core import (QgsApplication,QgsProcessingContext,QgsProcessingFeedback,QgsProcessingUtils,
                       QgsFeature,QgsGeometry,QgsVectorLayer,QgsRasterLayer)
from grid_isolines.provider import GridIsolinesProvider
from grid_isolines import natural_traces as nat
registry=QgsApplication.processingRegistry()
provider=GridIsolinesProvider()
assert registry.addProvider(provider)
tmp="TEMPORARY_OUTPUT"


def create(kind,*rows):
    layer=QgsVectorLayer(kind+"?crs=EPSG:32640&field=kind:string","test","memory")
    for label,geom in rows:
        f=QgsFeature(layer.fields())
        f.setAttributes([label])
        f.setGeometry(QgsGeometry.fromWkt(geom))
        assert layer.dataProvider().addFeature(f)
    return layer


def verify(folder):
    ctx=QgsProcessingContext()
    ctx.setTemporaryFolder(folder)
    def run(name,**kw):
        fb=QgsProcessingFeedback()
        tool=registry.createAlgorithmById("isoliner:lineament_"+name)
        params=dict(OUTPUT=tmp,**kw)
        ok,msg=tool.checkParameterValues(params,ctx)
        assert ok,msg
        out,ok=tool.run(params,ctx,fb)
        assert ok,fb.textLog()
        return {k:QgsProcessingUtils.mapLayerFromString(v,ctx) for k,v in out.items() if k not in ('GRID','STATS')}
    def rows(lyr):
        return list(lyr.getFeatures())
    def seg(x,y):
        return "LINESTRING ("+",".join(f"{x+i} {y}" for i in range(0,401,100))+")"
    hydro=create("LineString",("river",seg(0,0)),("ditch",seg(0,100)),("skip",seg(0,200)))
    lake=create("Polygon",("lake","POLYGON ((0 500,400 500,400 700,0 700,0 500))"))
    springs=create("Point",*(("spring",f"POINT ({x} 900)") for x in (0,200,400)))
    out=run("extract",NATURAL=[hydro,lake,springs],REVIEW=tmp,ASPECT=1.5,INNER=0,REJECT='"kind" = \'skip\'')
    assert set(f['reason'] for f in rows(out['REVIEW']))=={'artificial','expression','hypothesis'}
    assert set(f['kind'] for f in rows(out['OUTPUT']))=={'river','lake'}
    assert 'polygon_axis' in [f['kind'] for f in rows(out['REVIEW'])]
    mask=create("LineString",("road","LINESTRING (100 0,300 0)"))
    out=run("extract",NATURAL=[hydro],MASK=mask,REJECT='"kind" = \'skip\'')
    assert [f["len_m"] for f in rows(out["OUTPUT"])]==[100,100]
    pair=create("LineString",("a",seg(0,0)),("b",seg(450,0)),("c",seg(0,1)))
    out=run("merge",INPUT=pair,DUP_WIDTH=2,DUPLICATES=tmp,LINKS=tmp,OBSERVED=True,STRICT=True)
    assert len(rows(out["DUPLICATES"]))==1
    assert [f["gap_m"] for f in rows(out["OUTPUT"])]==[50,50]
    assert rows(out["LINKS"])[0]["decision"]=="joined"
    cut=create("Polygon",("cut","POLYGON ((410 -10,440 -10,440 10,410 10,410 -10))"))
    out=run("merge",INPUT=pair,DUP_WIDTH=2,LINKS=tmp,AREA_MASK=cut)
    assert rows(out["LINKS"])[0]['decision']=='mask'
    contested=create("LineString",*(("a",seg(i,0)) for i in (0,450,460)))
    out=run("merge",INPUT=contested,LINKS=tmp,STRICT=True)
    assert all(f["decision"]=="ambiguous" for f in rows(out['LINKS']))
    out=run("anomaly",INPUT=pair,SOURCES=[hydro],GROUPS='DEM,DEM',EVIDENCE=tmp,GRID=tmp,CELL=250)
    assert all(f['indep']==0 for f in rows(out['EVIDENCE']))
    out=run("compare",INPUT=pair,OTHERS=[hydro],REVERSE=tmp,INCLUDE='"kind" = \'a\'')
    assert [f["pct"] for f in rows(out["REVERSE"])]==[100,0,0]
    lines=create("LineString",("a",seg(0,0)),("b","LINESTRING (0 0,0 100)"))
    tool=registry.createAlgorithmById("isoliner:lineament_rose")
    fb=QgsProcessingFeedback()
    rose,ok=tool.run(dict(INPUT=lines,CELL=500,OUTPUT=folder+"/test.html",ROSES=tmp),ctx,fb)
    assert ok,fb.textLog()
    records=rows(QgsProcessingUtils.mapLayerFromString(rose["ROSES"],ctx))
    assert sorted(round(f["region_pct"]) for f in records)==[20,80]
    assert all(abs(f["delta_pp"])<1e-6 for f in records)
    pos=[(0,0),(400,0),(400,400),(0,400),(0,0)]
    def cut(pts):
        return list(nat.sections(pts,300,30,15,1.05,lambda:None))
    assert cut(pos)==cut(pos[::-1])==cut(pos[1:]+[pos[1]])
    assert cut(pos[:-1])==cut(pos[:-1][::-1])
    print("PASS natural features, masks, points, expression, duplicate, ambiguous, gaps, evidence")
    if len(sys.argv)>1:
        real(Path(sys.argv[1]),run,rows)


def real(d,run,rows):
    import json
    from collections import Counter
    import shapely
    from pyproj import Transformer
    transform=Transformer.from_crs(4326,32640,always_xy=True).transform
    bbox=shapely.box(540000,6270000,555000,6285000)
    items=[]
    for e in json.loads((d/"data.json").read_bytes())["elements"]:
        t=e["tags"]
        if not t.get("waterway"):
            continue
        path=shapely.LineString([transform(p['lon'],p['lat']) for p in e['geometry']])
        for piece in shapely.get_parts(path.intersection(bbox)):
            if piece.geom_type=='LineString':
                items.append((t["waterway"],piece.wkt))
    river=create("LineString",*items)
    out=run("extract",NATURAL=[river],REVIEW=tmp)
    axes=out['OUTPUT']
    features=rows(axes)
    print("Rivers",Counter(f['kind'] for f in features),sum(f['len_m'] for f in features),
          "review",Counter(f['reason'] for f in rows(out['REVIEW'])))
    for span,tol in [(300,30),(600,15)]:
        trial=rows(run("extract",NATURAL=[river],SPAN=span,DEVIATION=tol)["OUTPUT"])
        print("Sensitivity",span,tol,len(trial),round(sum(f["len_m"] for f in trial),2))
    assert not any(f["kind"] in ("ditch","drain") for f in features)
    assert all(f["err_m"]<=15.0001 for f in features)
    dem=QgsRasterLayer(str(d/"dem.tif"),"DEM")
    from grid_isolines import local_orientation as loc
    from shapely import LineString,union_all
    from grid_isolines import lineaments as lin
    import osgeo.ogr as ogr
    ds=ogr.Open(str(d/"Hydro.gpkg"))
    orig=[shapely.from_wkb(bytes(f.geometry().ExportToWkb())) for f in ds.GetLayerByName("01_river_axes")]
    current=[shapely.from_wkb(bytes(f.geometry().asWkb())) for f in features]
    vals=[shapely.from_wkb(bytes(f.geometry().ExportToWkb())) for f in ds.GetLayerByName("05_valleys")]
    flat=loc.lookup([list(x.coords) for x in vals],60)
    for paths in (orig,current):
        round_n=flat_n=0
        for line in paths:
            az=lin.bearing(list(line.coords))
            buf=union_all([v.buffer(60,quad_segs=16) for v in vals if abs((az-lin.bearing(list(v.coords))+90)%180-90)<=15])
            round_n+=int(buf.intersection(line).length>=line.length*.5)
            _,hit=lin.split_infrastructure(list(line.coords),flat,60,15,0)
            flat_n+=int(sum(map(lin.length,hit))>=line.length*.5)
        print("Segments/round/flat",len(paths),round_n,flat_n)
    params=dict(INPUT=dem,MIN_PIXELS=6,PERCENTILE=92,WEAK_PCT=60)
    valley=run("extract",FORM=1,**params)["OUTPUT"]
    lit=run("extract",AUTO_SCALE=True,SPAN=750,LIGHT_MIN=1,**params)["OUTPUT"]
    print("Light histogram",Counter(int(f["n_light"]) for f in rows(lit)))
    assert all(f["n_light"]>=1 and f["scales"]==3 for f in rows(lit))
    out=run("anomaly",INPUT=axes,SOURCES=[valley],GROUPS="OSM,DEM",SRC_WIDTH=60,
            SRC_ANGLE=15,SRC_MIN=50,GRID=tmp,CELL=500,REPRO=tmp,EVIDENCE=tmp)
    print("Valleys",valley.featureCount(),"lighting",lit.featureCount(),
          "aligned",sum(f["passes"] for f in rows(out["EVIDENCE"])))
    assert len(features)==45 and valley.featureCount()==187 and lit.featureCount()==236
    assert sum(f["passes"] for f in rows(out["EVIDENCE"]))==10
    if len(sys.argv)>2:
        from qgis.core import QgsVectorFileWriter,QgsProject
        dest=Path(sys.argv[2])
        if dest.exists():
            raise FileExistsError(dest)
        for key,layer in [('01_rivers',axes),('02_valleys',valley),('03_lighting',lit),
                          ('04_comparison',out['REPRO']),('05_sources',out['EVIDENCE'])]:
            opt=QgsVectorFileWriter.SaveVectorOptions()
            opt.driverName='GPKG'
            opt.layerName=key
            if dest.exists():
                opt.actionOnExistingFile=QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteLayer
            status=QgsVectorFileWriter.writeAsVectorFormatV3(layer,str(dest),QgsProject.instance().transformContext(),opt)
            assert not status[0],status
        db=ogr.Open(str(dest))
        assert [l.GetFeatureCount() for l in db]==[45,187,236,45,45]
        print('Verified GPKG',dest)



try:
    with TemporaryDirectory() as folder:
        verify(folder)
finally:
    registry.removeProvider(provider)
