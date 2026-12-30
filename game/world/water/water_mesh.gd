extends RefCounted
## Water mesh from polygons (GDScript). Step 5.4.3.
##
## Reads the water polygons written by tools/data/extract_water.py (step 5.4.2,
## data/clean/water.geojson: a GeoJSON FeatureCollection in WGS84 lon/lat, with
## Polygon and MultiPolygon geometries) and builds flat water surfaces at the
## height the data gives (default 0 m, sea level), replacing the sea-level plane
## where polygons exist. The 5.4.1 plane stays as the fallback where no polygon
## covers the ground.
##
## Coordinates follow the game convention: east is +X, north is -Z, Y is up, in
## metres relative to the floating origin. WGS84 lon/lat is converted to UTM 18N
## (EPSG:32618) with the transverse-Mercator series from Snyder (the same maths
## tools/fuse/utm.py uses), then offset by the scene's origin so the numbers stay
## small. Each polygon ring becomes a flat surface (triangle fan) with thin
## walls so the water edge is visible.
##
## Rings are clipped to the pilot box in lon/lat before projection
## (Sutherland-Hodgman against the `box` the geojson carries, written by
## tools/data/extract_water.py and tools/make_test_water.py), so a polygon
## that crosses the box edge keeps only its inside part and a ring wholly
## outside contributes nothing. A file with no usable `box` is not clipped.
##
## build_arrays() is pure data and runs on a WorkerThreadPool thread;
## make_mesh() must be called on the main thread (the building_mesh.gd pattern).

const WATER_HEIGHT_M: float = 0.0
const WALL_DEPTH_M: float = 1.0

# WGS84 / UTM 18N constants (tools/fuse/utm.py).
const A_M := 6378137.0
const F_M := 1.0 / 298.257223563
const E2 := 2.0 * F_M - F_M * F_M
const EP2 := E2 / (1.0 - E2)
const K0 := 0.9996
const LON0 := -75.0 * PI / 180.0
const FALSE_EASTING := 500000.0
const _E4 := E2 * E2
const _E6 := _E4 * E2
const _M0 := A_M * (1.0 - E2 / 4.0 - 3.0 * _E4 / 64.0 - 5.0 * _E6 / 256.0)
const _M2 := A_M * (3.0 * E2 / 8.0 + 3.0 * _E4 / 32.0 + 45.0 * _E6 / 1024.0)
const _M4 := A_M * (15.0 * _E4 / 256.0 + 45.0 * _E6 / 1024.0)
const _M6 := A_M * (35.0 * _E6 / 3072.0)


static func _meridional_arc(phi: float) -> float:
	return _M0 * phi - _M2 * sin(2.0 * phi) + _M4 * sin(4.0 * phi) - _M6 * sin(6.0 * phi)


## WGS84 lon/lat (degrees) -> UTM 18N (easting, northing) metres.
static func to_utm18n(lon: float, lat: float) -> Vector2:
	var phi := deg_to_rad(lat)
	var lam := deg_to_rad(lon)
	var sin_phi := sin(phi)
	var cos_phi := cos(phi)
	var tan_phi := tan(phi)
	var n := A_M / sqrt(1.0 - E2 * sin_phi * sin_phi)
	var t := tan_phi * tan_phi
	var c := EP2 * cos_phi * cos_phi
	var a := cos_phi * (lam - LON0)
	var a2 := a * a
	var a3 := a2 * a
	var a4 := a2 * a2
	var a5 := a4 * a
	var a6 := a3 * a3
	var easting := FALSE_EASTING + K0 * n * (
		a
		+ (1.0 - t + c) * a3 / 6.0
		+ (5.0 - 18.0 * t + t * t + 72.0 * c - 58.0 * EP2) * a5 / 120.0
	)
	var northing := K0 * (
		_meridional_arc(phi)
		+ n * tan_phi * (
			a2 / 2.0
			+ (5.0 - t + 9.0 * c + 4.0 * c * c) * a4 / 24.0
			+ (61.0 - 58.0 * t + t * t + 600.0 * c - 330.0 * EP2) * a6 / 720.0
		)
	)
	return Vector2(easting, northing)


## Read a water.geojson file. Returns an Array of polygon rings, each ring an
## Array of Vector3 (x east, z = -north, y = 0), in metres relative to origin.
## When the file carries a usable `box` (west/east/south/north in degrees),
## each ring is clipped to it in lon/lat first; see the file header.
static func load_water(path: String, origin: Vector2) -> Array:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("water_mesh: cannot open " + path)
		return []
	var data = JSON.parse_string(f.get_as_text())
	f.close()
	if data == null or not typeof(data) == TYPE_DICTIONARY:
		push_error("water_mesh: bad geojson")
		return []
	var clip_box := _usable_box(data.get("box", {}))
	var rings: Array = []
	for feature in data.get("features", []):
		var geom: Dictionary = feature.get("geometry", {})
		var gtype: String = geom.get("type", "")
		var coords: Array = geom.get("coordinates", [])
		var poly_rings: Array = []
		if gtype == "Polygon":
			poly_rings = coords
		elif gtype == "MultiPolygon":
			for poly in coords:
				poly_rings.append(poly[0])  # outer ring of each polygon
		for ring in poly_rings:
			var lonlat: Array = []
			for coord in ring:
				lonlat.append(Vector2(float(coord[0]), float(coord[1])))
			if not clip_box.is_empty():
				lonlat = _clip_ring_to_box(lonlat, clip_box)
			var pts: Array = []
			for ll in lonlat:
				var e_n := to_utm18n(ll.x, ll.y)
				pts.append(Vector3(e_n.x - origin.x, 0.0, -(e_n.y - origin.y)))
			if pts.size() >= 3:
				rings.append(pts)
	return rings


## The `box` a geojson carries, as floats, or {} when it is missing or
## unusable (not a Dictionary, a missing key, or east/north not beyond
## west/south), meaning "do not clip".
static func _usable_box(raw) -> Dictionary:
	var box: Dictionary = {}
	if typeof(raw) != TYPE_DICTIONARY:
		return box
	var d: Dictionary = raw
	if not (d.has("west") and d.has("east") and d.has("south") and d.has("north")):
		return box
	var west := float(d["west"])
	var east := float(d["east"])
	var south := float(d["south"])
	var north := float(d["north"])
	if east <= west or north <= south:
		return box
	box["west"] = west
	box["east"] = east
	box["south"] = south
	box["north"] = north
	return box


static func _axis_value(p: Vector2, axis: int) -> float:
	if axis == 0:
		return p.x
	return p.y


static func _inside_half(p: Vector2, axis: int, value: float, keep_greater: bool) -> bool:
	var v := _axis_value(p, axis)
	if keep_greater:
		return v >= value
	return v <= value


static func _edge_point(a: Vector2, b: Vector2, axis: int, value: float) -> Vector2:
	var av := _axis_value(a, axis)
	var denom := _axis_value(b, axis) - av
	if absf(denom) < 0.000000000001:
		return b
	var t := (value - av) / denom
	return a.lerp(b, t)


static func _clip_half_plane(poly: Array, axis: int, value: float, keep_greater: bool) -> Array:
	var out: Array = []
	for i in poly.size():
		var cur: Vector2 = poly[i]
		var prev: Vector2 = poly[(i + poly.size() - 1) % poly.size()]
		var cur_in := _inside_half(cur, axis, value, keep_greater)
		var prev_in := _inside_half(prev, axis, value, keep_greater)
		if cur_in:
			if not prev_in:
				out.append(_edge_point(prev, cur, axis, value))
			out.append(cur)
		elif prev_in:
			out.append(_edge_point(prev, cur, axis, value))
	return out


## Clip one lon/lat ring to the box (west/east/south/north, degrees) with
## Sutherland-Hodgman clipping, four half-planes. The duplicated closing
## point GeoJSON rings carry is dropped first, so the result is an open ring
## like the other rings build_arrays() triangulates; a ring wholly outside
## the box comes back empty.
static func _clip_ring_to_box(lonlat: Array, box: Dictionary) -> Array:
	var poly: Array = lonlat.duplicate()
	if poly.size() > 1:
		var first: Vector2 = poly[0]
		var last: Vector2 = poly[poly.size() - 1]
		if first.distance_squared_to(last) < 0.000000000001:
			poly.pop_back()
	poly = _clip_half_plane(poly, 0, float(box["west"]), true)
	poly = _clip_half_plane(poly, 0, float(box["east"]), false)
	poly = _clip_half_plane(poly, 1, float(box["south"]), true)
	poly = _clip_half_plane(poly, 1, float(box["north"]), false)
	return poly


## Turn water rings into vertex/normal/color/index arrays. Pure data; safe to
## run on a worker thread. Returns a Dictionary with the arrays and counts.
static func build_arrays(rings: Array, height_m: float = WATER_HEIGHT_M) -> Dictionary:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	var water_colour := Color(0.25, 0.45, 0.62, 0.7)
	var top_h := height_m
	var bottom_h := height_m - WALL_DEPTH_M
	for points in rings:
		# drop a duplicated closing point
		if points.size() > 1 and points[0].distance_squared_to(points[points.size() - 1]) < 0.000001:
			points.pop_back()
		if points.size() < 3:
			continue
		# top surface (fan), normal up
		var top_base := verts.size()
		for pt in points:
			verts.append(Vector3(pt.x, top_h, pt.z))
			normals.append(Vector3.UP)
			colors.append(water_colour)
		for i in range(1, points.size() - 1):
			indices.append_array(PackedInt32Array([top_base, top_base + i, top_base + i + 1]))
		# walls around the edge
		for i in points.size():
			var a: Vector3 = points[i]
			var b: Vector3 = points[(i + 1) % points.size()]
			var wall_base := verts.size()
			verts.append(Vector3(a.x, bottom_h, a.z))
			verts.append(Vector3(a.x, top_h, a.z))
			verts.append(Vector3(b.x, top_h, b.z))
			verts.append(Vector3(b.x, bottom_h, b.z))
			normals.append(Vector3(0.0, 0.0, -1.0))
			normals.append(Vector3(0.0, 0.0, -1.0))
			normals.append(Vector3(0.0, 0.0, -1.0))
			normals.append(Vector3(0.0, 0.0, -1.0))
			colors.append(water_colour)
			colors.append(water_colour)
			colors.append(water_colour)
			colors.append(water_colour)
			indices.append_array(PackedInt32Array([wall_base, wall_base + 1, wall_base + 2, wall_base, wall_base + 2, wall_base + 3]))
	return {
		"vertices": verts, "normals": normals, "colors": colors, "indices": indices,
		"vertex_count": verts.size(), "triangle_count": int(indices.size() / 3),
	}


## Wrap build_arrays() output in an ArrayMesh. Main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex_count", 0)) == 0:
		return mesh
	var surface_arrays: Array = []
	surface_arrays.resize(Mesh.ARRAY_MAX)
	surface_arrays[Mesh.ARRAY_VERTEX] = arrays["vertices"]
	surface_arrays[Mesh.ARRAY_NORMAL] = arrays["normals"]
	surface_arrays[Mesh.ARRAY_COLOR] = arrays["colors"]
	surface_arrays[Mesh.ARRAY_INDEX] = arrays["indices"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
	return mesh
