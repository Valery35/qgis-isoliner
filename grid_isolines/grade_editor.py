# SPDX-License-Identifier: GPL-2.0-or-later
"""Interactive map editor for Isoliner 2.18."""
from copy import deepcopy
import json
import math
from pathlib import Path
import numpy as np
from qgis.PyQt.QtCore import Qt, QTimer, QPointF, QRectF
from qgis.PyQt.QtGui import QImage, QColor, QPen, QPolygonF
from qgis.PyQt.QtWidgets import (QDockWidget, QWidget, QLabel, QPushButton, QComboBox,
                                QDoubleSpinBox, QVBoxLayout, QHBoxLayout, QFormLayout,
                                QScrollArea, QFileDialog, QMessageBox, QCheckBox)
from qgis.core import QgsPointXY, QgsRectangle, QgsRasterLayer, QgsGeometry, QgsProject
from qgis.gui import QgsMapTool, QgsMapCanvasItem
from .grade_io import Terrain
from .grading import AREAS, LINES, BRUSHES, DEFAULTS
from .i18n import tr
from osgeo import gdal, ogr


def contours(z, interval):
    """Subpixel contour vertices in local grid coordinates."""
    if not interval:
        return []
    bands = np.floor(z/interval)
    if np.nanmax(bands)-np.nanmin(bands) > 500 or sum(
            np.nansum(np.abs(np.diff(bands, axis=i))) for i in (0,1)) > 150000:
        raise ValueError(tr("Слишком много горизонталей. Увеличьте сечение."))
    src = gdal.GetDriverByName("MEM").Create("", z.shape[1], z.shape[0], 1, gdal.GDT_Float64)
    src.SetGeoTransform((0, 1, 0, 0, 0, 1))
    band = src.GetRasterBand(1)
    band.WriteArray(np.where(np.isfinite(z), z, -1e30))
    mem = ogr.GetDriverByName("Memory").CreateDataSource("preview")
    lines = mem.CreateLayer("contours", geom_type=ogr.wkbLineString)
    if gdal.ContourGenerate(band, interval, 0, [], 1, -1e30, lines, -1, -1):
        raise ValueError(tr("Не удалось построить горизонтали."))
    paths = []
    for line in lines:
        geom = line.GetGeometryRef().Simplify(.1)
        if geom is None:
            continue
        paths.append(QPolygonF([QPointF(x,y) for x,y in geom.GetPoints()]))
    return paths

KINDS = AREAS + LINES + BRUSHES


class Overlay(QgsMapCanvasItem):
    def __init__(self, canvas):
        super().__init__(canvas)
        self.view = canvas
        self.image = None
        self.arrows = []
        self.points = []
        self.box = None
        self.paths = []
        self.setZValue(8)
        self.setRect(canvas.extent())

    def updatePosition(self):
        self.setRect(self.view.extent())

    def local(self, x, y):
        return self.toCanvasCoordinates(QgsPointXY(float(x), float(y))) - self.pos()

    def paint(self, painter, *args):
        if self.image is not None:
            x, y, w, h = self.box
            a = self.local(x, y)
            b = self.local(x+w, y-h)
            painter.drawImage(QRectF(a, b), self.image)
            painter.save()
            painter.translate(a)
            painter.scale((b.x()-a.x())/self.image.width(), (b.y()-a.y())/self.image.height())
            pen = QPen(QColor(48, 34, 20, 180), 1.1)
            pen.setCosmetic(True)
            painter.setPen(pen)
            for path in self.paths:
                painter.drawPolyline(path)
            painter.restore()
            painter.setPen(QPen(QColor("#143453"), 1.4))
            for u, v, angle in self.arrows:
                start = self.local(u, v)
                stop = start + QPointF(10*math.cos(angle), 10*math.sin(angle))
                painter.drawLine(start, stop)
                for side in (-.6, .6):
                    painter.drawLine(stop, stop-QPointF(4*math.cos(angle+side), 4*math.sin(angle+side)))
        poly = QPolygonF([self.local(x, y) for x, y in self.points])
        painter.setPen(QPen(QColor("#152133"), 4))
        painter.drawPolyline(poly)
        painter.setPen(QPen(QColor("#ffcf42"), 2))
        painter.drawPolyline(poly)
        painter.setBrush(QColor("white"))
        painter.setPen(QPen(QColor("#152133"), 1.5))
        for pt in poly:
            painter.drawEllipse(pt, 3.5, 3.5)

    def preview(self, dem, interval, flow):
        z, delta = dem.z, dem.delta
        rgba = np.zeros(z.shape+(4,), np.uint8)
        changed = np.abs(delta) > 1e-8
        scale = max(float(np.nanmax(np.abs(delta))), .01)
        rgba[delta > 0, :3] = [230, 104, 35]
        rgba[delta < 0, :3] = [30, 147, 226]
        rgba[changed, 3] = 60+140*np.abs(delta[changed])/scale
        self.paths = contours(z, interval)
        edge = changed & ~(np.roll(changed, 1, 0) & np.roll(changed, -1, 0) &
                           np.roll(changed, 1, 1) & np.roll(changed, -1, 1))
        rgba[edge] = [24, 66, 57, 245]
        self.image = QImage(rgba.tobytes(), z.shape[1], z.shape[0], z.shape[1]*4,
                            QImage.Format.Format_RGBA8888).copy()
        i, j, w, h = dem.win
        ox, dx, _, oy, _, dy = dem.gt
        x, y = ox+i*dx, oy+j*dy
        self.box = x, y, w*dx, -h*dy
        self.arrows = []
        if flow and min(z.shape) > 1:
            sy, sx = np.gradient(z, -dy, dx)
            stride = max(1, int(math.ceil(max(w, h)/20)), int(24*self.view.mapUnitsPerPixel()/min(dx, -dy)))
            for r in range(stride//2, h, stride):
                for c in range(stride//2, w, stride):
                    if math.hypot(sx[r,c], sy[r,c]) > 1e-8:
                        self.arrows.append((x+(c+.5)*dx, y+(r+.5)*dy, math.atan2(-sy[r,c], -sx[r,c])))
        self.update()


class Sketch(QgsMapTool):
    def __init__(self, panel):
        super().__init__(panel.map)
        self.panel = panel
        self.drag = None

    def canvasPressEvent(self, e):
        panel = self.panel
        if e.button() == Qt.MouseButton.RightButton:
            panel.accept_edit()
            return
        if e.button() != Qt.MouseButton.LeftButton:
            return
        v = e.mapPoint()
        pt = (v.x(), v.y())
        panel.snapshot()
        pts = panel.points
        if panel.kind() not in BRUSHES:
            for i, a in enumerate(pts):
                if math.hypot(a[0]-pt[0], a[1]-pt[1]) < 8*panel.map.mapUnitsPerPixel():
                    self.drag = i
                    return
        if not pts:
            panel.pick(pt)
        pts.append(pt)
        self.drag = len(pts)-1
        panel.schedule()

    def canvasMoveEvent(self, e):
        if self.drag is None or not self.panel.points:
            return
        v = e.mapPoint()
        pt = (v.x(), v.y())
        p = self.panel
        if p.kind() in BRUSHES:
            prev = p.points[-1]
            if math.hypot(prev[0]-pt[0], prev[1]-pt[1]) > max(p.map.mapUnitsPerPixel()*4, p.spin["width"].value()/6):
                p.points.append(pt)
        elif self.drag < len(p.points):
            p.points[self.drag] = pt
        p.schedule()

    def canvasReleaseEvent(self, e):
        self.drag = None


class Editor(QDockWidget):
    def __init__(self, iface):
        super().__init__(tr("2.18 Редактор рельефа"), iface.mainWindow())
        self.setObjectName("IsolinerGrading")
        self.iface, self.map = iface, iface.mapCanvas()
        self.ops, self.points, self.undo, self.redo = [], [], [], []
        self.dem = self.overlay = self.tool = None
        self.busy = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.refresh)
        self.scroller = QScrollArea()
        self.scroller.setWidgetResizable(True)
        self.setMinimumWidth(375)
        self.setWidget(self.scroller)
        body = QWidget()
        self.scroller.setWidget(body)
        layout = QVBoxLayout(body)

        def row(*items):
            bar = QHBoxLayout()
            for item in items:
                if isinstance(item, tuple):
                    title, callback = item
                    button = QPushButton(title)
                    button.clicked.connect(lambda checked=False, fn=callback: fn())
                    bar.addWidget(button)
                else:
                    bar.addWidget(item)
            layout.addLayout(bar)

        self.source = QLabel()
        self.source.setWordWrap(True)
        self.source.setTextFormat(Qt.TextFormat.PlainText)
        self.source.setStyleSheet("font-weight: bold; padding: 4px;")
        layout.addWidget(self.source)
        row((tr("Взять активную ЦМР"), self.bind), (tr("Рисовать"), self.draw))
        self.objects = QComboBox()
        self.objects.setMinimumWidth(140)
        row(self.objects, (tr("Править"), self.edit_last), (tr("Удалить"), self.remove))
        self.mode = QComboBox()
        self.mode.addItems([tr("Площадка"), tr("Насыпь"), tr("Выемка"), tr("Карьер"),
                            tr("Отвал"), tr("Дорога"), tr("Дамба"), tr("Русло"),
                            tr("Кисть"), tr("Сглаживание")])
        self.mode.currentIndexChanged.connect(self.mode_changed)
        layout.addWidget(self.mode)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        self.form = QFormLayout()
        layout.addLayout(self.form)
        self.spin = {}
        self.labels = {}
        for key, title, low, high, value in [
                ("z", tr("Отметка начала, м"), -12000, 20000, 0),
                ("end", tr("Отметка конца, м"), -12000, 20000, 0),
                ("width", tr("Ширина / диаметр, м"), .01, 50000, 10),
                ("lift", tr("Поднять (+) / снять (-), м"), -500, 500, 1),
                ("grade", tr("Уклон, %"), -100, 100, 0),
                ("az", tr("Азимут стока, °"), 0, 360, 0),
                ("cut", tr("Выемка 1 : m"), .01, 100, 1.5),
                ("fill", tr("Насыпь 1 : m"), .01, 100, 2),
                ("step", tr("Высота уступа, м"), .01, 1000, 5),
                ("berm", tr("Ширина бермы, м"), 0, 1000, 2),
                ("reach", tr("Поиск подошвы, м"), .1, 5000, 50),
                ("factor", tr("Выход уплотнённого грунта"), .01, 10, 1),
                ("target", tr("Целевой избыток, м³"), -1e10, 1e10, 0),
                ("interval", tr("Горизонтали, м (0 выкл.)"), 0, 5000, 1)]:
            s = QDoubleSpinBox()
            s.setDecimals(6 if key == "z" else 3)
            s.setRange(low, high)
            s.setValue(value)
            s.setKeyboardTracking(False)
            if key in ("z", "end"):
                s.valueChanged.connect(self.manual_height)
            s.valueChanged.connect(self.schedule)
            self.labels[key] = QLabel(title)
            s.setMinimumWidth(118)
            self.spin[key] = s
            self.form.addRow(self.labels[key], s)
        self.flow = QCheckBox(tr("Направления стока"))
        self.flow.toggled.connect(self.schedule)
        self.balance_button = QPushButton(tr("Подобрать отметку"))
        self.balance_button.clicked.connect(self.balance)
        row(self.flow, self.balance_button)
        self.stats = QLabel()
        self.stats.setStyleSheet("QLabel {padding: 7px; background: rgba(99,145,152,34); border-radius: 4px;}")
        self.stats.setWordWrap(True)
        self.stats.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.stats)
        row((tr("Отменить"), lambda: self.restore(self.undo, self.redo)),
            (tr("Повторить"), lambda: self.restore(self.redo, self.undo)),
            (tr("Применить объект"), self.accept_edit))
        row((tr("Открыть проект"), self.load), (tr("Сохранить проект"), self.save))
        row((tr("Проектная ЦМР"), lambda: self.export(False)),
            (tr("Разность высот"), lambda: self.export(True)))
        layout.addStretch()
        self.map.destinationCrsChanged.connect(self.schedule)
        self.map.rotationChanged.connect(self.schedule)
        self.mode_changed()
        self.visibilityChanged.connect(self.visibility)

    def manual_height(self):
        self.auto_height = False

    def kind(self):
        return KINDS[self.mode.currentIndex()]

    def mode_changed(self):
        k = self.kind()
        visible = {"interval"}
        if k not in BRUSHES:
            visible.update(("reach", "grade", "z"))
            if k not in ("channel", "cut", "pit"):
                visible.add("fill")
            if k not in ("dam", "fill", "dump"):
                visible.add("cut")
        if k in AREAS:
            visible.add("az")
        else:
            visible.add("width")
        if k in LINES:
            visible.add("end")
        if k == "brush":
            visible.add("lift")
        if k in ("pit", "dump"):
            visible.update(("step", "berm"))
        if k == "pad":
            visible.update(("factor", "target"))
        for key, s in self.spin.items():
            s.setVisible(key in visible)
            self.labels[key].setVisible(key in visible)
        self.balance_button.setVisible(k == "pad")
        self.labels["grade"].setText(tr("Поперечный уклон, %") if k in LINES else tr("Уклон, %"))
        self.hint.setText((tr("Обведите полигон. Отметка задана в первой вершине.") if k in AREAS else
                           tr("Проведите ось от начала к концу.") if k in LINES else
                           tr("Щёлкните или проведите кистью.")) + " " +
                          tr("Правая кнопка применяет объект."))
        self.schedule()

    def visibility(self, shown):
        if not shown:
            self.stop()
        elif self.dem:
            self.draw()

    def stop(self):
        self.timer.stop()
        if self.tool and self.map.mapTool() == self.tool:
            self.map.unsetMapTool(self.tool)
        if self.overlay:
            self.map.scene().removeItem(self.overlay)
            self.overlay = None

    def warn(self, text):
        self.stats.setText(str(text))

    def bind(self):
        layer = self.iface.activeLayer()
        if not isinstance(layer, QgsRasterLayer):
            self.warn(tr("Выберите слой ЦМР в списке слоёв."))
            return
        if self.ops or self.points:
            if QMessageBox.question(self, self.windowTitle(), tr("Закрыть текущий проект без сохранения?")) != QMessageBox.StandardButton.Yes:
                return
        try:
            dem = Terrain(layer.source())
        except Exception as exc:
            self.warn(exc)
            return
        self.stop()
        self.dem, self.crs = dem, layer.crs()
        self.source.setText(tr("ЦМР") + " · " + layer.name() + " · %.3g × %.3g m" % (dem.gt[1], -dem.gt[5]))
        self.ops, self.points, self.undo, self.redo = [], [], [], []
        self.position = None
        self.update_objects()
        self.auto_height = True
        self.draw()

    def draw(self):
        if not self.dem:
            self.bind()
            return
        if self.map.mapSettings().destinationCrs() != self.crs or self.map.rotation():
            self.stop()
            self.warn(tr("Для рисования задайте СК проекта по ЦМР и поворот карты 0°."))
            return
        if not self.overlay:
            self.overlay = Overlay(self.map)
        if not self.tool:
            self.tool = Sketch(self)
        self.map.setMapTool(self.tool)
        self.schedule()

    def pick(self, pt):
        if self.kind() in BRUSHES:
            return
        z = self.dem.sample(*pt)
        if np.isfinite(z) and self.auto_height:
            self.spin["z"].setValue(z)
            self.spin["end"].setValue(z)

    def schedule(self, *args):
        if not self.busy and self.overlay:
            if self.map.mapSettings().destinationCrs() != self.crs or self.map.rotation():
                self.stop()
                self.warn(tr("Для рисования задайте СК проекта по ЦМР и поворот карты 0°."))
                return
            pts = self.points
            self.overlay.points = pts+[pts[0]] if len(pts) >= 3 and self.kind() in AREAS else pts[:]
            self.overlay.update()
            if not self.timer.isActive():
                self.timer.start(90)

    def current(self):
        return dict(kind=self.kind(), points=self.points[:],
                    **{k: self.spin[k].value() for k in DEFAULTS})

    def project(self):
        ops = self.ops[:]
        if self.points:
            ops.insert(len(ops) if self.position is None else self.position, self.current())
        for op in ops:
            if op["kind"] in AREAS:
                pts = [QgsPointXY(*xy) for xy in op["points"]]
                if not QgsGeometry.fromPolygonXY([pts+[pts[0]]]).isGeosValid():
                    raise ValueError(tr("Проверьте контур полигона."))
        return ops

    def refresh(self):
        self.timer.stop()
        if not self.overlay:
            return False
        ov = self.overlay
        try:
            required = 3 if self.kind() in AREAS else 2 if self.kind() in LINES else 1
            if 0 < len(self.points) < required:
                self.warn(tr("Добавьте вершины на карте. Минимум: %d") % required)
                return False
            ops = self.project()
            if not ops:
                ov.image = None
                ov.update()
                self.warn(tr("Задайте объект на карте."))
                return False
            cut, fill = self.dem.replay(ops)
            ov.preview(self.dem, self.spin["interval"].value(), self.flow.isChecked())
            msg = tr("Выемка (синий) %.2f м³ · Насыпь (оранжевый) %.2f м³ · Разность %+.2f м³") % (cut, fill, 0. if abs(cut-fill) < .005 else cut-fill)
            if self.dem.clipped:
                msg += "\n" + tr("Откос или объект обрезан. Проверьте охват ЦМР и расстояние поиска.")
            self.warn(msg)
            return True
        except Exception as exc:
            ov.image = None
            self.warn(exc)
            return False
        finally:
            ov.update()

    def state(self):
        return deepcopy((self.ops, self.current(), self.position))

    def snapshot(self):
        self.undo = self.undo[-39:] + [self.state()]
        self.redo.clear()

    def set_current(self, op):
        self.busy = True
        try:
            self.mode.setCurrentIndex(KINDS.index(op["kind"]))
            self.points = op["points"][:]
            for k in DEFAULTS:
                self.spin[k].setValue(op[k])
        finally:
            self.busy = False
        self.update_objects()
        self.schedule()

    def restore(self, src, dest):
        if src:
            dest.append(self.state())
            self.ops, current, self.position = src.pop()
            self.set_current(current)

    def update_objects(self):
        self.objects.clear()
        for i, op in enumerate(self.ops):
            self.objects.addItem("%d · %s" % (i+1, self.mode.itemText(KINDS.index(op["kind"]))))
        self.objects.setCurrentIndex(len(self.ops)-1)

    def edit_last(self):
        idx = self.objects.currentIndex()
        if idx < 0:
            return
        if self.points:
            self.warn(tr("Сначала примените текущий объект или отмените ввод."))
            return
        self.snapshot()
        self.position = idx
        self.set_current(self.ops.pop(idx))
        self.draw()

    def remove(self):
        idx = self.objects.currentIndex()
        if not self.ops and not self.points:
            return
        self.snapshot()
        if self.points:
            self.points = []
            self.position = None
        elif idx >= 0:
            self.ops.pop(idx)
        self.update_objects()
        self.schedule()

    def accept_edit(self):
        if self.points and self.refresh() and not self.dem.clipped:
            self.snapshot()
            self.ops = self.project()
            self.points = []
            self.position = None
            self.update_objects()
            self.schedule()

    def balance(self):
        if not self.points or self.kind() != "pad" or self.position not in (None, len(self.ops)):
            self.warn(tr("Для баланса начертите площадку последним объектом."))
            return
        try:
            params = (self.spin["factor"].value(), self.spin["target"].value())
            level = self.dem.replay(self.project(), params)
            self.snapshot()
            self.spin["z"].setValue(level)
            if self.refresh():
                cut, fill = self.dem.last_volumes
                surplus = cut*params[0]-fill
                self.warn(self.stats.text() + tr(" · Баланс площадки с учётом выхода %+.2f м³") % (0. if abs(surplus) < .005 else surplus))
        except Exception as exc:
            self.warn(exc)

    def save(self):
        if not self.dem or not self.refresh():
            return
        name = QFileDialog.getSaveFileName(self, self.windowTitle(), "", "JSON (*.json)")[0]
        if name:
            try:
                path = Path(name)
                if path.suffix.lower() != ".json":
                    path = Path(name+".json")
                    if path.exists():
                        raise ValueError(tr("Выберите новое имя файла."))
                path.write_text(json.dumps(self.dem.plan(self.project()), indent=2), encoding="utf-8")
            except Exception as exc:
                self.warn(exc)

    def load(self):
        if not self.dem:
            self.warn(tr("Выберите слой ЦМР в списке слоёв."))
            return
        name = QFileDialog.getOpenFileName(self, self.windowTitle(), "", "JSON (*.json)")[0]
        if name:
            try:
                ops = self.dem.load(name)
                self.snapshot()
                self.ops, self.points, self.position = ops, [], None
                self.update_objects()
                self.draw()
            except Exception as exc:
                self.warn(exc)

    def export(self, diff):
        if not self.refresh() or self.dem.clipped:
            return
        name = QFileDialog.getSaveFileName(self, self.windowTitle(), "", "GeoTIFF (*.tif)")[0]
        if name:
            try:
                path = Path(name).with_suffix(".tif")
                self.dem.write(path, diff)
                self.iface.addRasterLayer(str(path), path.stem)
            except Exception as exc:
                self.warn(exc)


def show_editor(plugin):
    panel = getattr(plugin, "grading_panel", None)
    if panel is None:
        panel = Editor(plugin.iface)
        plugin.grading_panel = panel
        plugin.iface.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, panel)
    panel.show()
    panel.raise_()
    if not panel.dem:
        panel.bind()
    else:
        panel.draw()
