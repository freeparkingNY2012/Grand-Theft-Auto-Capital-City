extends RefCounted
## Water mesh from polygons (step 5.4.3).
##
## Reads the water.geojson written by tools/data/extract_water.py (step 5.4.2):
## a GeoJSON FeatureCollection of natural=water Polygon / MultiPolygon
## features in WGS84 lon/lat (EPSG:4326). Each polygon ring is triangulated
## (ear clipping) at y = 0 m (sea level - the height the data gives; water
## polygons carry no elevation) and placed in the scene with the project
## convention: east = +X, north = -Z, Y up, metres relative to the floating
## origin. The resulting mesh replaces the flat sea-level plane of step 5.4.1
## wherever polygons exist.
##
## Pattern of game/world/roads/road_mesh.gd: the array maths is a pure static
## function (build_arrays_from_geojson) safe to run on a worker thread, and
## make_mesh() / make_material() / build_mesh() wrap it on the main thread.
##
## Coordinates: lon/lat -> UTM zone 18N (EPSG:32618, the CRS the packs'
## bounds_mm use, docs/tech/TERRAIN.md) with the standard WGS84 forward
## equations, then offset by the scene's origin_mm and divided by 1000 to
## metres, exactly as road_mesh.gd places its vertices.

const WATER_Y_M := 0.0  # sea level; water polygons carry no elevation

# WGS84 ellipsoid and UTM constants for the lon/lat -> UTM forward conversion.
const _A := 6378137.0
const _F := 0.0033528106647474805  # 1/298.257223563
const _E2 := _F * (2.0 - _F)  # first eccentricity squared
const _E2_PRIME := _E2 / (1.0 - _E2)  # second eccentricity squared
const _K0 := 0.9996  # UTM central-meridian scale factor
const _FALSE_EASTING := 500000.0


## WGS84 lon/lat (degrees) -> UTM easting/northing (metres) for the zone the
## longitude falls in. Returns (easting_m, northing_m); north hemisphere only
## (the pilot box is at +38.9 lat).
static func lon_lat_to_utm_m(lon: float, lat: float) -> Vector2:
	var zone := int(floor((lon + 180.0) / 6.0)) + 1
	var lon0 := float(zone - 1) * 6.0 - 180.0 + 3.0  # central meridian
	var lat_rad := lat * PI / 180.0
	var lon_rad := (lon - lon0) * PI / 180.0
	var sin_lat := sin(lat_rad)
	var cos_lat := cos(lat_rad)
	var tan_lat := tan(lat_rad)
	var n := _A / sqrt(1.0 - _E2 * sin_lat * sin_lat)
	var t := tan_lat * tan_lat
	var c := _E2_PRIME * cos_lat * cos_lat
	var a := lon_rad * cos_lat
	var a2 := a * a
	# Meridional arc from the equator to this latitude.
	var m := _A * (
		(1.0 - _E2 / 4.0 - 3.0 * _E2 * _E2 / 64.0 - 5.0 * _E2 * _E2 * _E2 / 256.0) * lat_rad
		- (3.0 * _E2 / 8.0 + 3.0 * _E2 * _E2 / 32.0 + 45.0 * _E2 * _E2 * _E2 / 1024.0) * sin(2.0 * lat_rad)
		+ (15.0 * _E2 * _E2 / 256.0 + 45.0 * _E2 * _E2 * _E2 / 1024.0) * sin(4.0 * lat_rad)
		- (35.0 * _E2 * _E2 * _E2 / 3072.0) * sin(6.0 * lat_rad)
	)
	var easting := _K0 * n * (
		a + (1.0 - t + c) * a2 * a / 6.0
		+ (5.0 - 18.0 * t + t * t + 72.0 * c - 58.0 * _E2_PRIME) * a2 * a2 * a / 120.0
	) + _FALSE_EASTING
	var northing := _K0 * (
		m + n * tan_lat * (
			a2 / 2.0
			+ (5.0 - t + 9.0 * c + 4.0 * c * c) * a2 * a2 / 24.0
			+ (61.0 - 58.0 * t + t * t + 600.0 * c - 330.0 * _E2_PRIME) * a2 * a2 * a2 / 720.0
		)
	)
	return Vector2(easting, northing)


## True if vertex B is a convex corner of the ring, for the ring's own
## winding. orient > 0 means CCW (the GeoJSON exterior-ring convention).
static func _is_convex(a: Vector2, b: Vector2, c: Vector2, orient: float) -> bool:
	var cross := (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)
	return cross > 0.0 if orient > 0.0 else cross < 0.0


## True if point p is strictly inside triangle (a, b, c), using barycentric
## signs. Points on an edge are not "inside" (keeps collinear ears valid).
static func _point_in_triangle(p: Vector2, a: Vector2, b: Vector2, c: Vector2) -> bool:
	var d1 := (p.x - b.x) * (a.y - b.y) - (a.x - b.x) * (p.y - b.y)
	var d2 := (p.x - c.x) * (b.y - c.y) - (b.x - c.x) * (p.y - c.y)
	var d3 := (p.x - a.x) * (c.y - a.y) - (c.x - a.x) * (p.y - a.y)
	var has_neg := d1 < 0.0 or d2 < 0.0 or d3 < 0.0
	var has_pos := d1 > 0.0 or d2 > 0.0 or d3 > 0.0
	return not (has_neg and has_pos) and (d1 != 0.0 and d2 != 0.0 and d3 != 0.0)


## Ear-clip one ring (list of (east, north) metres, in ring order) into a
## PackedInt32Array of triangle indices into the ring's vertices. The ring may
## be given closed (last == first); the duplicate is dropped. Returns an empty
## array for a degenerate ring.
static func _triangulate_ring(ring: PackedVector2Array) -> PackedInt32Array:
	var indices := PackedInt32Array()
	if ring.size() < 3:
		return indices
	var verts := PackedVector2Array()
	verts.resize(ring.size())
	for i in ring.size():
		verts[i] = ring[i]
	if verts.size() >= 2 and verts[0] == verts[-1]:
		verts.resize(verts.size() - 1)
	var n := verts.size()
	if n < 3:
		return indices

	# Signed area to fix the convexity test's winding.
	var area := 0.0
	for i in n:
		var a := verts[i]
		var b := verts[(i + 1) % n]
		area += a.x * b.y - b.x * a.y
	var orient := 1.0 if area > 0.0 else -1.0

	var remaining := []
	for i in n:
		remaining.append(i)
	while remaining.size() > 3:
		var count := remaining.size()
		var ear_idx := -1
		for k in count:
			var ia := remaining[(k + count - 1) % count]
			var ib := remaining[k]
			var ic := remaining[(k + 1) % count]
			if not _is_convex(verts[ia], verts[ib], verts[ic], orient):
				continue
			var blocked := false
			for m in count:
				var im := remaining[m]
				if im == ia or im == ib or im == ic:
					continue
				if _point_in_triangle(verts[im], verts[ia], verts[ib], verts[ic]):
					blocked = true
					break
			if blocked:
				continue
			ear_idx = k
			break
		if ear_idx < 0:
			break  # degenerate ring; emit what we have
		var ea := remaining[(ear_idx + count - 1) % count]
		var eb := remaining[ear_idx]
		var ec := remaining[(ear_idx + 1) % count]
		indices.append_array(PackedInt32Array([ea, eb, ec]))
		remaining.remove_at(ear_idx)
	if remaining.size() == 3:
		indices.append_array(PackedInt32Array([remaining[0], remaining[1], remaining[2]]))
	return indices


## Build vertex/normal/index arrays from a water.geojson FeatureCollection and
## the scene's origin_mm (EPSG:32618 millimetres). Pure maths; safe to run on a
## worker thread. Returns {"vertices", "normals", "indices", "polygon_count",
## "triangle_count", "vertex_count"}.
static func build_arrays_from_geojson(geojson_text: String, origin_mm: Array) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var polygon_count := 0

	var parsed: Variant = JSON.parse_string(geojson_text)
	if typeof(parsed) != TYPE_DICTIONARY:
		return _empty_arrays()
	var features: Array = parsed.get("features", [])
	var origin_east_m := float(int(origin_mm[0])) / 1000.0
	var origin_north_m := float(int(origin_mm[1])) / 1000.0

	for feature in features:
		var geometry: Dictionary = feature.get("geometry", {})
		var gtype: String = str(geometry.get("type", ""))
		var polys: Array = []
		if gtype == "Polygon":
			polys = geometry.get("coordinates", [])
		elif gtype == "MultiPolygon":
			for poly in geometry.get("coordinates", []):
				polys.append(poly)
		for poly in polys:
			if poly.is_empty():
				continue
			for ring in poly:
				if ring.is_empty():
					continue
				var pts := PackedVector2Array()
				pts.resize(ring.size())
				for i in ring.size():
					var pos: Array = ring[i]
					if pos.size() < 2:
						continue
					var utm: Vector2 = lon_lat_to_utm_m(float(pos[0]), float(pos[1]))
					pts[i] = Vector2(utm.x - origin_east_m, utm.y - origin_north_m)
				var tris := _triangulate_ring(pts)
				var base := vertices.size()
				for v in pts:
					vertices.append(Vector3(v.x, WATER_Y_M, -v.y))
					normals.append(Vector3.UP)
				for t in tris:
					indices.append(base + t)
				if tris.size() > 0:
					polygon_count += 1

	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"polygon_count": polygon_count,
		"triangle_count": indices.size() / 3,
		"vertex_count": vertices.size(),
	}


static func _empty_arrays() -> Dictionary:
	return {
		"vertices": PackedVector3Array(),
		"normals": PackedVector3Array(),
		"indices": PackedInt32Array(),
		"polygon_count": 0,
		"triangle_count": 0,
		"vertex_count": 0,
	}


## Make an ArrayMesh from build_arrays_from_geojson output. Main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex_count", 0)) == 0:
		return mesh
	var surface_arrays: Array = []
	surface_arrays.resize(Mesh.ARRAY_MAX)
	surface_arrays[Mesh.ARRAY_VERTEX] = arrays["vertices"]
	surface_arrays[Mesh.ARRAY_NORMAL] = arrays["normals"]
	surface_arrays[Mesh.ARRAY_INDEX] = arrays["indices"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
	return mesh


## A semi-transparent blue water material, the same look as the 5.4.1 plane.
static func make_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.15, 0.38, 0.55, 0.55)
	mat.roughness = 0.2
	mat.metalness = 0.0
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	# Flat, seen from above; disable culling so it draws from either side.
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat


## Read water.geojson from disk and return a MeshInstance3D ready to add.
## Returns null (after push_error) when the file is missing or has no polygons.
## Main thread only.
static func build_mesh(path: String, origin_mm: Array) -> MeshInstance3D:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("water_mesh: cannot open %s" % path)
		return null
	var text := file.get_as_text()
	file.close()
	var arrays := build_arrays_from_geojson(text, origin_mm)
	if int(arrays.get("vertex_count", 0)) == 0:
		push_error("water_mesh: no polygons triangulated in %s" % path)
		return null
	var instance := MeshInstance3D.new()
	instance.name = "WaterPolygons"
	instance.mesh = make_mesh(arrays)
	instance.material_override = make_material()
	return instance
