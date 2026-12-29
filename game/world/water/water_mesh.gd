extends RefCounted
## Water polygons mesh (step 5.4.3).
##
## Builds triangulated surfaces from the water polygons of
## tools/data/extract_water.py (step 5.4.2): a GeoJSON FeatureCollection in
## WGS84 lon/lat, outer rings only, no height field — so the polygons sit at
## sea level (POLYGON_Y_M, 2 cm above the 5.4.1 plane: drawn over the plane
## where polygon data exists, the plane stays the sea everywhere else).
## Holes are not emitted by extract_water.py today (outer rings only), so
## holes are not drawn here either; a ring that fails to triangulate is
## counted in "skipped", never invented.
##
## Coordinate path: lon/lat -> EPSG:32618 millimetres -> metres relative to
## the floating origin (east +X, north -Z, the road_mesh.gd convention;
## int64 subtraction before float conversion). The fwd conversion is a
## local tangent-plane approximation at the pilot centre: WGS84 meridian /
## prime-vertical radii for the degree scales, rotation by the meridian
## convergence at the centre, k0 = 0.9996. Measured against
## tools/fuse/utm.py (the repo UTM series) this session over the whole
## pilot bbox: conversion error <= 1.20 m, plus <= 0.46 m anchor offset
## between PilotStreamed's enclosing-rect origin and UTM(centre) — about
## 1.7 m worst case at the bbox corners, shoreline-grade for v1. The
## accurate path (water records compiled into packs in mm) replaces this
## when the pack format grows water records.
##
## build_arrays/make_mesh follow the road_mesh.gd pattern: pure maths,
## safe on a worker thread; ArrayMesh creation on the main thread. The
## caller (pilot_streamed.gd) currently builds synchronously like the
## buildings; the polygons are few.

const POLYGON_Y_M := 0.07  # plane (water_plane.gd) sits at 0.05; polygons draw over it
const ALBEDO := Color(0.08, 0.28, 0.48, 0.85)
const ROUGHNESS := 0.3
const CM_LON_DEG := -75.0  # UTM zone 18 central meridian (D-003)
const K0 := 0.9996


## Convert a water GeoJSON document to outer rings in EPSG:32618 mm,
## anchored at origin_mm for centre_lonlat (lon/lat degrees). Returns
## [ring, ...], ring = [[x_mm, y_mm], ...]. Polygon and MultiPolygon
## features contribute their outer ring(s); anything else is skipped.
static func rings_mm_from_geojson(doc: Dictionary, centre_lonlat: Vector2, origin_mm: Array) -> Array:
	var lat0 := deg_to_rad(centre_lonlat.y)
	var sin_lat := sin(lat0)
	var f := 1.0 / 298.257223563
	var e2 := 2.0 * f - f * f
	var den := 1.0 - e2 * sin_lat * sin_lat
	var n_rad := 6378137.0 / sqrt(den)
	var m_rad := 6378137.0 * (1.0 - e2) / pow(den, 1.5)
	var mpd_lon := deg_to_rad(1.0) * n_rad * cos(lat0)
	var mpd_lat := deg_to_rad(1.0) * m_rad
	var gamma := atan(tan(deg_to_rad(centre_lonlat.x - CM_LON_DEG)) * sin_lat)
	var cos_g := cos(gamma)
	var sin_g := sin(gamma)
	var origin_x := int(origin_mm[0])
	var origin_y := int(origin_mm[1])

	var rings: Array = []
	var features: Array = doc.get("features", [])
	for feature in features:
		if typeof(feature) != TYPE_DICTIONARY:
			continue
		var geom: Dictionary = feature.get("geometry", {})
		if typeof(geom) != TYPE_DICTIONARY:
			continue
		var polys: Array = []
		match String(geom.get("type", "")):
			"Polygon":
				polys = [geom.get("coordinates", [])]
			"MultiPolygon":
				polys = geom.get("coordinates", [])
			_:
				continue
		for poly in polys:
			if typeof(poly) != TYPE_ARRAY or poly.is_empty():
				continue
			var ring_geo: Array = poly[0]
			var ring_mm: Array = []
			for pt in ring_geo:
				if typeof(pt) != TYPE_ARRAY or pt.size() < 2:
					continue
				var em := (float(pt[0]) - centre_lonlat.x) * mpd_lon
				var nm := (float(pt[1]) - centre_lonlat.y) * mpd_lat
				var gx := K0 * (em * cos_g - nm * sin_g)
				var gy := K0 * (em * sin_g + nm * cos_g)
				ring_mm.append([origin_x + int(round(gx * 1000.0)),
					origin_y + int(round(gy * 1000.0))])
			if ring_mm.size() >= 3:
				rings.append(ring_mm)
	return rings


## Triangulate mm rings into vertex/normal/index arrays at sea level.
## Returns {"vertices", "normals", "indices", "vertex_count",
## "triangle_count", "polygon_count", "skipped"}.
static func build_arrays(rings_mm: Array, origin_mm: Array) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var origin_x := int(origin_mm[0])
	var origin_y := int(origin_mm[1])
	var built := 0
	var skipped := 0
	for ring in rings_mm:
		var pts := PackedVector2Array()
		for pair in ring:
			# east_m, north_m relative to origin (int64 mm diff first)
			pts.append(Vector2(float(int(pair[0]) - origin_x) / 1000.0,
				float(int(pair[1]) - origin_y) / 1000.0))
		if pts.size() > 1 and pts[0] == pts[pts.size() - 1]:
			pts.resize(pts.size() - 1)  # GeoJSON rings repeat the closing point
		if pts.size() < 3:
			skipped += 1
			continue
		var tris := Geometry2D.triangulate_polygon(pts)
		if tris.is_empty():
			skipped += 1
			continue
		var base := vertices.size()
		for p in pts:
			vertices.append(Vector3(p.x, POLYGON_Y_M, -p.y))
			normals.append(Vector3.UP)
		for idx in tris:
			indices.append(base + idx)
		built += 1
	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"vertex_count": vertices.size(),
		"triangle_count": int(indices.size() / 3),
		"polygon_count": built,
		"skipped": skipped,
	}


## Opaque-ish polygon material: reads over the translucent plane.
static func make_material() -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = ALBEDO
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.roughness = ROUGHNESS
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	return material


## Wrap build_arrays() output in an ArrayMesh. Main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex_count", 0)) == 0 or int(arrays.get("triangle_count", 0)) == 0:
		return mesh
	var surface_arrays: Array = []
	surface_arrays.resize(Mesh.ARRAY_MAX)
	surface_arrays[Mesh.ARRAY_VERTEX] = arrays["vertices"]
	surface_arrays[Mesh.ARRAY_NORMAL] = arrays["normals"]
	surface_arrays[Mesh.ARRAY_INDEX] = arrays["indices"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
	return mesh
