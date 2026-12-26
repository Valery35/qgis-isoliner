"""Run via python-qgis.bat, preferably with QT_QPA_PLATFORM=offscreen."""
from pathlib import Path
import sys
import json
import tempfile
import numpy as np
from osgeo import osr, gdal
from qgis.testing import start_app
from qgis.PyQt.QtWidgets import QMainWindow
from qgis.core import (QgsApplication, QgsRasterLayer, QgsProcessingContext,
                       QgsProcessingFeedback, QgsPointXY, QgsRectangle)
from qgis.gui import QgsMapCanvas
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from grid_isolines.provider import GridIsolinesProvider
from grid_isolines.grade_editor import Editor, KINDS
from grid_isolines.grading import DEFAULTS

app=start_app()
from grid_isolines.i18n import set_language
from qgis.PyQt.QtGui import QFontDatabase, QFont
import os
if os.name == "nt":
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/arial.ttf")
    app.setFont(QFont("Arial",10))
set_language("ru")
reg=QgsApplication.processingRegistry()
assert reg.addProvider(GridIsolinesProvider())
folder=Path(tempfile.mkdtemp())
print(folder)
src=folder/'test.tif'
ds=gdal.GetDriverByName("GTiff").Create(str(src),600,600,1,gdal.GDT_Float32)
srs=osr.SpatialReference()
srs.ImportFromEPSG(32640)
ds.SetProjection(srs.ExportToWkt())
ds.SetGeoTransform((500000,1,0,6600600,0,-1))
j,i=np.mgrid[:600,:600]
base=(100+.08*i+.03*j).astype('float32')
base[0,0]=-9999
ds.GetRasterBand(1).WriteArray(base)
ds.GetRasterBand(1).SetNoDataValue(-9999)
ds=None
layer=QgsRasterLayer(str(src),'Test')
win=QMainWindow()
canvas=QgsMapCanvas(win)
win.setCentralWidget(canvas)
win.resize(1200,820)
canvas.setDestinationCrs(layer.crs())
canvas.setLayers([layer])
win.show()

class Iface:
    def mainWindow(self):return win
    def mapCanvas(self):return canvas
    def activeLayer(self):return layer

ed=Editor(Iface())
from qgis.PyQt.QtCore import Qt
win.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,ed)
ed.show()
ed.bind()
canvas.setExtent(QgsRectangle(500410,6600000,500595,6600185))
canvas.refresh()
app.processEvents()
p=[(500470,6600065),(500545,6600065),(500545,6600125),(500470,6600125)]
class Click:
    def __init__(self, xy): self.xy = xy
    def mapPoint(self): return QgsPointXY(*self.xy)
    def button(self): return Qt.MouseButton.LeftButton

for xy in p:
    ed.tool.canvasPressEvent(Click(xy))
    ed.tool.canvasReleaseEvent(Click(xy))
assert ed.points == p
ed.tool.canvasPressEvent(Click(p[0]))
ed.tool.canvasMoveEvent(Click((500475,6600065)))
assert ed.points[0][0] == 500475
ed.tool.canvasMoveEvent(Click(p[0]))
ed.tool.canvasReleaseEvent(Click(p[0]))
assert ed.points == p
ed.spin['z'].setValue(155)
assert ed.refresh(),ed.stats.text()
ed.balance()
print(ed.stats.text(),ed.spin['z'].value())
assert abs(np.nansum(ed.dem.delta))<1
ed.flow.setChecked(True)
assert ed.refresh()
app.processEvents()
win.grab().save(str(folder/'panel.png'))
(folder/'pad.json').write_text(json.dumps(ed.dem.plan(ed.project())),encoding="utf-8")
ed.dem.write(folder/'pad.tif')
ed.dem.write(folder/'pad_delta.tif', True)
ed.accept_edit()
assert len(ed.ops)==1
for k in KINDS:
    points=p if k in KINDS[:5] else p[:2]
    ed.set_current(dict(DEFAULTS,kind=k,points=points,z=156,end=155))
    assert ed.refresh(),(k,ed.stats.text())
ed.set_current(dict(DEFAULTS,kind='road',points=p[:2],z=156,end=155))
ed.accept_edit()
ed.restore(ed.undo, ed.redo)
assert len(ed.ops)==1
ed.restore(ed.redo, ed.undo)
assert len(ed.ops)==2 and ed.refresh()
dem=ed.dem
assert not dem.clipped
design=folder/'design.json'
design.write_text(json.dumps(dem.plan(ed.project())),encoding="utf-8")
target=folder/'out.tif'
dem.write(folder/'diff.tif',True)
alg=reg.createAlgorithmById('isoliner:grade_dem')
fb=QgsProcessingFeedback()
result, ok=alg.run(dict(DEM=str(src),PLAN=str(design),OUTPUT=str(target)),QgsProcessingContext(),fb)
assert ok,fb.textLog()
out=gdal.Open(str(target)).ReadAsArray()
diff=gdal.Open(str(folder/'diff.tif')).ReadAsArray()
assert np.isnan(out[0,0]) and np.isnan(diff[0,0])
assert np.allclose(out[1:]-base[1:],diff[1:])
assert out[300,300]==base[300,300] and np.nanmax(abs(diff))>1
assert np.array_equal(gdal.Open(str(src)).ReadAsArray(),base)
ed.stop()
win.close()
print('PASS 2.18')
