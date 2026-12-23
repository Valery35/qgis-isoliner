# SPDX-License-Identifier: GPL-2.0-or-later
"""Spatial lookup of artificial lines in the analysis CRS."""
from qgis.core import (QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsFeature,
                       QgsFeatureRequest, QgsGeometry, QgsPointXY, QgsProcessingException,
                       QgsRectangle, QgsSpatialIndex)
from . import osm_overpass
from .i18n import tr as _tr


def build_index(lines, crs, source, osm, width, context, feedback):
    extent = QgsRectangle()
    extent.setNull()
    for line in lines:
        for x, y in line:
            extent.combineExtentWith(x, y)
    extent.grow(width)
    index = QgsSpatialIndex()
    segments = []

    def add(points):
        for a, b in zip(points, points[1:]):
            if a == b:
                continue
            feature = QgsFeature(len(segments))
            feature.setGeometry(QgsGeometry.fromPolylineXY([a, b]))
            index.addFeature(feature)
            segments.append(((a.x(), a.y()), (b.x(), b.y())))

    if source is not None:
        if not source.sourceCrs().isValid():
            raise QgsProcessingException(_tr("Укажите систему координат слоя исключений."))
        request = QgsFeatureRequest().setDestinationCrs(crs, context.transformContext())
        request.setFilterRect(extent)
        for feature in source.getFeatures(request):
            if feedback.isCanceled():
                raise QgsProcessingException(_tr("Расчёт отменён."))
            geometry = feature.geometry()
            if not geometry.isEmpty():
                for part in geometry.asMultiPolyline() if geometry.isMultipart() else [geometry.asPolyline()]:
                    add(part)
    if osm:
        geo = QgsCoordinateReferenceSystem("EPSG:4326")
        box = QgsCoordinateTransform(crs, geo, context.transformContext()).transformBoundingBox(extent)
        west, south, east, north = box.xMinimum(), box.yMinimum(), box.xMaximum(), box.yMaximum()
        try:
            osm_overpass.check_bbox(west, south, east, north)
            tags = ('[highway]', '[railway~"^(rail|light_rail|tram|narrow_gauge|disused)$"]',
                    '[man_made~"^(cutline|pipeline)$"]', '[power~"^(line|minor_line)$"]',
                    '[waterway=canal]')
            query = f'[out:json][timeout:60][bbox:{south},{west},{north},{east}];('
            query += ''.join('way'+tag+';' for tag in tags) + ');out geom;'
            data = osm_overpass.run_query(query, feedback=feedback)
        except osm_overpass.OsmSourceError as exc:
            raise QgsProcessingException(str(exc)) from exc
        if data.get("remark") or not isinstance(data.get("elements"), list):
            raise QgsProcessingException(_tr("Неполный ответ OSM. Уменьшите участок."))
        transform = QgsCoordinateTransform(geo, crs, context.transformContext())
        for way in data["elements"]:
            if feedback.isCanceled():
                raise QgsProcessingException(_tr("Расчёт отменён."))
            if way.get("tags", {}).get("area") != "yes":
                add([transform.transform(QgsPointXY(pt["lon"], pt["lat"])) for pt in way["geometry"]])
        feedback.pushInfo("© OpenStreetMap contributors · https://www.openstreetmap.org/copyright")
    feedback.pushInfo(_tr("Отрезков в слое исключений: {}").format(len(segments)))

    def candidates(a, b):
        rect = QgsRectangle(*a, *b)
        rect.grow(width)
        for fid in index.intersects(rect):
            yield segments[fid]
    return candidates
