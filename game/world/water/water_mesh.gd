extends RefCounted
## Water surfaces from GeoJSON polygons (step 5.4.3).
##
## Input records are extract_water.py features (WGS84 lon/lat outer rings;
## Polygon and MultiPolygon, inner rings are not written by the extractor
## and are ignored here). Rings are projected to EPSG:32618 millimetres
## with the same transverse Mercator series as tools/fuse/utm.py, placed
## at y = 0 (the data carries no height; the sea-level plane of 5.4.1 is
## the datum), triangulated with Geometry2D, and emitted as flat arrays
## in metres relative to the floating origin, matching building_mesh.gd.

const A := 6378137.0
const F := 1.0 / 298.257223563
const K0 := 0.9996
const LON0 := -75.0  # degrees, UTM zone 18 central meridian
const FALSE_EASTING := 500000.0


static func _meridional_arc(phi: float) -> float:
	var e2 := 2.0 * F - F * F
	var e4 := e2 * e2
	var e6 := e4 * e2
	var m0 := A * (1.0 - e2 / 4.0 - 3.0 * e4 / 64.0 - 5.0 * e6 / 256.0)
	var m2 := A * (3.0 * e2 / 8.0 + 3.0 * e4 / 32.0 + 45.0 * e6 / 1024.0)
	var m4 := A * (15.0 * e4 / 256.0 + 45.0 * e6 / 1024.0)
	var m6 := A * (35.0 * e6 / 3072.0)
	return m0 * phi - m2 * sin(2.0 * phi) + m4 * sin(4.0 * phi) - m6 * sin(6.0 * phi)


## Lon/lat degrees -> UTM 18N millimetres (Vector2 x=easting, y=northing).
## Mirrors tools/fuse/utm.py to_utm18n (Snyder series, k0 0.9996).
static func ll_to_utm_mm(lon: float, lat: float) -> Vector2:
	var e2 := 2.0 * F - F * F
	var ep2 := e2 / (1.0 - e2)
	var phi := deg_to_rad(lat)
	var lam := deg_to_rad(lon)
	var sin_phi := sin(phi)
	var cos_phi := cos(phi)
	var tan_phi := tan(phi)
	var n := A / sqrt(1.0 - e2 * sin_phi * sin_phi)
	var t := tan_phi * tan_phi
	var c := ep2 * cos_phi * cos_phi
	var a := cos_phi * (lam - deg_to_rad(LON0))
	var a2 := a * a
	var a3 := a2 * a
	var a4 := a2 * a2
	var a5 := a4 * a
	var a6 := a3 * a3
	var easting := FALSE_EASTING + K0 * n * (
		a + (1.0 - t + c) * a3 / 6.0
		+ (5.0 - 18.0 * t + t * t + 72.0 * c - 58.0 * ep2) * a5 / 120.0)
	var northing := K0 * (
		_meridional_arc(phi)
		+ n * tan_phi * (
			a2 / 2.0
			+ (5.0 - t + 9.0 * c + 4.0 * c * c) * a4 / 24.0
			+ (61.0 - 58.0 * t + t * t + 600.0 * c - 330.0 * ep2) * a6 / 720.0))
	return Vector2(round(easting * 1000.0), round(northing * 1000.0))


## features: GeoJSON Feature Dictionaries (extract_water.py shape).
## origin_mm: [x_mm, y_mm] of the floating origin.
## Returns {"vertices", "normals", "triangles"} or {} when nothing built.
static func build_arrays(features: Array, origin_mm: Array) -> Dictionary:
	var ox := float(int(origin_mm[0]))
	var oy := float(int(origin_mm[1]))
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var tris := 0
	for feature in features:
		var geometry: Dictionary = feature.get("geometry", {})
		var rings: Array = _outer_rings(geometry)
		for ring in rings:
			var pts2d := PackedVector2Array()
			var pts3d: Array = []
			for ll in ring:
				var mm := ll_to_utm_mm(float(ll[0]), float(ll[1]))
				var x_m := (mm.x - ox) / 1000.0
				var z_m := -(mm.y - oy) / 1000.0
				pts2d.append(Vector2(x_m, z_m))
				pts3d.append(Vector3(x_m, 0.0, z_m))
			if pts2d.size() < 3:
				continue
			var indices := Geometry2D.triangulate_polygon(pts2d)
			if indices.is_empty():
				continue
			for idx in indices:
				verts.append(pts3d[int(idx)])
				normals.append(Vector3.UP)
			tris += indices.size() / 3
	if tris == 0:
		return {}
	return {"vertices": verts, "normals": normals, "triangles": tris}


static func _outer_rings(geometry: Dictionary) -> Array:
	var rings: Array = []
	match String(geometry.get("type", "")):
		"Polygon":
			var coords: Array = geometry.get("coordinates", [])
			if not coords.is_empty():
				rings.append(coords[0])  # outer ring only (v1: no holes)
		"MultiPolygon":
			for poly in geometry.get("coordinates", []):
				if not poly.is_empty():
					rings.append(poly[0])
	return rings


static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var packed: Array = []
	packed.resize(Mesh.ARRAY_MAX)
	packed[Mesh.ARRAY_VERTEX] = arrays["vertices"]
	packed[Mesh.ARRAY_NORMAL] = arrays["normals"]
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, packed)
	return mesh


static func make_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(0.15, 0.35, 0.60, 0.55)
	mat.roughness = 0.25
	return mat
