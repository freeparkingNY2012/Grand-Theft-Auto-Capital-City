extends RefCounted
## Water surfaces from the extracted OSM polygons (step 5.4.3).
##
## read_water() parses the GeoJSON written by tools/data/extract_water.py
## (WGS84 lon/lat FeatureCollection, Polygon/MultiPolygon features,
## data/clean/water.geojson). build_arrays() projects each outer ring to
## EPSG:32618 metres relative to the floating origin (the transverse
## Mercator series of tools/fuse/utm.py, mirrored here so the game needs
## no projection library), triangulates it with Geometry2D, and emits a
## flat sheet at water_y_m. Inner rings (holes) are counted and skipped:
## Geometry2D.triangulate_polygon takes one ring, and the sea-level plane
## (5.4.1) still shows through a skipped hole, which is the safe failure.
##
## Coordinates: x east, z = -north (the heightfield convention), y up.

const WATER_Y_M := 0.05

# WGS84 / UTM18N constants, mirroring tools/fuse/utm.py (Snyder 8-9/8-10).
const _A := 6378137.0
const _F := 1.0 / 298.257223563
const _K0 := 0.9996
const _LON0 := -75.0
const _FALSE_EASTING := 500000.0


## Parse a water GeoJSON file. Returns {} (after push_error) on failure,
## else {"features": [...], "polygons": int, "holes_skipped": int} where
## each polygon is {"outer": [[lon, lat], ...]} in degrees.
static func read_water(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("WATER: cannot open %s" % path)
		return {}
	var text := file.get_as_text()
	file.close()
	var root: Dictionary = JSON.parse_string(text)
	if root.is_empty() or str(root.get("type", "")) != "FeatureCollection":
		push_error("WATER: %s is not a GeoJSON FeatureCollection" % path)
		return {}
	var polygons: Array = []
	var holes := 0
	for feature in root.get("features", []):
		var geometry: Dictionary = (feature as Dictionary).get("geometry", {})
		var kind := str(geometry.get("type", ""))
		var polys: Array = []
		if kind == "Polygon":
			polys = [geometry.get("coordinates", [])]
		elif kind == "MultiPolygon":
			polys = geometry.get("coordinates", [])
		else:
			continue
		for poly in polys:
			var rings: Array = poly
			if rings.is_empty():
				continue
			holes += maxi(rings.size() - 1, 0)
			polygons.append({"outer": rings[0]})
	return {"features": (root.get("features", []) as Array).size(),
			"polygons": polygons.size(), "holes_skipped": holes,
			"rings": polygons}


## Flat triangulated arrays for every polygon in a read_water() result,
## metres relative to origin_mm. Returns {"vertex", "normal", "index",
## "vertex_count", "triangle_count", "polygons", "holes_skipped"}; a ring
## Geometry2D refuses (degenerate) is skipped and counted in the result.
static func build_arrays(water: Dictionary, origin_mm: Array) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var built := 0
	var skipped_holes := int(water.get("holes_skipped", 0))
	for ring_entry in water.get("rings", []):
		var ring: Array = (ring_entry as Dictionary).get("outer", [])
		var points := PackedVector2Array()
		for coord in ring:
			var pair: Array = coord
			if pair.size() < 2:
				continue
			var mm := lonlat_to_mm(float(pair[0]), float(pair[1]))
			points.append(Vector2(float(mm[0] - int(origin_mm[0])) / 1000.0,
					float(mm[1] - int(origin_mm[1])) / 1000.0))
		if points.size() > 1 and points[0] == points[points.size() - 1]:
			points.remove_at(points.size() - 1)  # GeoJSON rings close on themselves
		if points.size() < 3:
			continue
		var tris := Geometry2D.triangulate_polygon(points)
		if tris.is_empty():
			skipped_holes += 1
			continue
		var base := vertices.size()
		for p in points:
			vertices.append(Vector3(p.x, WATER_Y_M, -p.y))
			normals.append(Vector3(0, 1, 0))
		for idx in tris:
			indices.append(base + int(idx))
		built += 1
	return {"vertex": vertices, "normal": normals, "index": indices,
			"vertex_count": vertices.size(),
			"triangle_count": int(indices.size() / 3),
			"polygons": built, "holes_skipped": skipped_holes}


static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex_count", 0)) == 0:
		return mesh
	var packed: Array = []
	packed.resize(Mesh.ARRAY_MAX)
	packed[Mesh.ARRAY_VERTEX] = arrays["vertex"]
	packed[Mesh.ARRAY_NORMAL] = arrays["normal"]
	packed[Mesh.ARRAY_INDEX] = arrays["index"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, packed)
	return mesh


static func make_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.10, 0.30, 0.60, 0.85)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.4
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat


## WGS84 lon/lat degrees -> EPSG:32618 millimetres [x_mm, y_mm], mirroring
## tools/fuse/utm.py to_utm18n (Snyder eq. 8-9/8-10, k0=0.9996, lon0=-75).
static func lonlat_to_mm(lon_deg: float, lat_deg: float) -> Array:
	var e2 := 2.0 * _F - _F * _F
	var ep2 := e2 / (1.0 - e2)
	var phi := deg_to_rad(lat_deg)
	var lam := deg_to_rad(lon_deg)
	var lon0 := deg_to_rad(_LON0)
	var sin_phi := sin(phi)
	var cos_phi := cos(phi)
	var tan_phi := tan(phi)
	var n := _A / sqrt(1.0 - e2 * sin_phi * sin_phi)
	var t := tan_phi * tan_phi
	var c := ep2 * cos_phi * cos_phi
	var a := cos_phi * (lam - lon0)
	var easting := _FALSE_EASTING + _K0 * n * (a
			+ (1.0 - t + c) * pow(a, 3.0) / 6.0
			+ (5.0 - 18.0 * t + t * t + 72.0 * c - 58.0 * ep2) * pow(a, 5.0) / 120.0)
	var e4 := e2 * e2
	var e6 := e4 * e2
	var m0 := _A * (1.0 - e2 / 4.0 - 3.0 * e4 / 64.0 - 5.0 * e6 / 256.0)
	var m2 := _A * (3.0 * e2 / 8.0 + 3.0 * e4 / 32.0 + 45.0 * e6 / 1024.0)
	var m4 := _A * (15.0 * e4 / 256.0 + 45.0 * e6 / 1024.0)
	var m6 := _A * (35.0 * e6 / 3072.0)
	var arc := m0 * phi - m2 * sin(2.0 * phi) + m4 * sin(4.0 * phi) - m6 * sin(6.0 * phi)
	var northing := _K0 * (arc + n * tan_phi * (a * a / 2.0
			+ (5.0 - t + 9.0 * c + 4.0 * c * c) * pow(a, 4.0) / 24.0
			+ (61.0 - 58.0 * t + t * t + 600.0 * c - 330.0 * ep2) * pow(a, 6.0) / 720.0))
	return [int(round(easting * 1000.0)), int(round(northing * 1000.0))]
