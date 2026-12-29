extends RefCounted
## Water polygons from the pilot box (step 5.4.3): flat, transparent meshes
## at 2 cm above 0 m, so the Potomac / Tidal Basin / harbour read as water
## where the polygons exist, instead of relying on the sea-level plane alone.
##
## The polygons arrive as EPSG:32618 millimetres (the pack pipeline projects
## WGS84 -> UTM 18N on the runner; see tools/fuse/utm.py). This builder does
## no geodesy: it converts mm to metres relative to the floating origin the
## same way road_mesh.gd and building_mesh.gd do (east -> +X, north -> -Z,
## int64 subtraction before float conversion).
##
## Height: OSM water polygons carry no height; the water sits at sea level
## (y = 0, lifted by LIFT_M so it does not z-fight the ground plane or the
## 0.02 m plane it replaces). Polygon interior rings (holes) are not built:
## the extractor emits outer rings only (tools/data/extract_water.py);
## MultiPolygon parts are treated as separate polygons. Degenerate rings
## (fewer than 3 distinct points, zero-area) are skipped and counted.
##
## Triangulation is ear clipping in the (x, z) plane. A fan is wrong for the
## concave river fixture the CI test uses, so the clipper handles both; it is
## O(n^2) in the worst case, fine for city-block-sized OSM water ways.
##
## Coordinates are relative to the floating origin passed in; nothing here
## touches the scene tree. build_arrays() is pure maths, so it can run on a
## WorkerThreadPool task; make_mesh() must be called on the main thread.

const LIFT_M := 0.02  # same lift as the sea-level plane in PilotStreamed
const EPS := 1e-9


## rings_mm: Array of rings; each ring is an Array of [x_mm, y_mm] Int arrays
## (GeoJSON outer rings, closed first==last). origin_mm: [x_mm, y_mm] int64.
## Returns {"vertex", "normal", "index", "polygons", "skipped"}.
static func build_arrays(rings_mm: Array, origin_mm: Array) -> Dictionary:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var ox := float(int(origin_mm[0]))
	var oy := float(int(origin_mm[1]))
	var kept := 0
	var skipped := 0
	for ring in rings_mm:
		var pts := _local_points(ring, ox, oy)
		if pts.size() < 3:
			skipped += 1
			continue
		var tris := _ear_clip(pts)
		if tris.is_empty():
			skipped += 1
			continue
		var base := verts.size()
		for pt in pts:
			verts.append(pt)
			normals.append(Vector3.UP)
		for t in tris:
			var a: int = int(t[0]) + base
			var b: int = int(t[1]) + base
			var c: int = int(t[2]) + base
			# force +Y facing regardless of ring winding
			var cross := (verts[b] - verts[a]).cross(verts[c] - verts[a])
			if cross.y < 0.0:
				indices.append_array(PackedInt32Array([a, c, b]))
			else:
				indices.append_array(PackedInt32Array([a, b, c]))
		kept += 1
	return {"vertex": verts, "normal": normals, "index": indices,
			"polygons": kept, "skipped": skipped}


## GeoJSON ring -> local metres. Drops the duplicated closing point.
static func _local_points(ring: Array, ox: float, oy: float) -> Array:
	var pts: Array = []
	for p in ring:
		if p is Array and p.size() >= 2:
			pts.append(Vector3((float(int(p[0])) - ox) / 1000.0, LIFT_M, -(float(int(p[1])) - oy) / 1000.0))
	if pts.size() > 1 and pts[0].distance_squared_to(pts[pts.size() - 1]) < 1e-6:
		pts.pop_back()
	return pts


## Signed area of the ring in the (x, z) plane; > 0 means counter-clockwise.
static func _signed_area(pts: Array) -> float:
	var area := 0.0
	var n := pts.size()
	for i in n:
		var a: Vector3 = pts[i]
		var b: Vector3 = pts[(i + 1) % n]
		area += a.x * b.z - b.x * a.z
	return area * 0.5


## 2D cross of (b-a) x (c-a) in the (x, z) plane.
static func _cross2d(a: Vector3, b: Vector3, c: Vector3) -> float:
	return (b.x - a.x) * (c.z - a.z) - (b.z - a.z) * (c.x - a.x)


## Strictly-inside test with a small negative tolerance for on-edge points.
static func _inside_triangle(p: Vector3, a: Vector3, b: Vector3, c: Vector3) -> bool:
	var d1 := _cross2d(a, b, p)
	var d2 := _cross2d(b, c, p)
	var d3 := _cross2d(c, a, p)
	var neg := d1 < -EPS or d2 < -EPS or d3 < -EPS
	var pos := d1 > EPS or d2 > EPS or d3 > EPS
	return not (neg and pos)


## Ear clipping: trim one convex, empty triangle per iteration until three
## remain. Normalises winding to CCW first; guards against degenerate input.
static func _ear_clip(pts: Array) -> Array:
	var tris: Array = []
	var idx: Array = []
	for i in pts.size():
		idx.append(i)
	if _signed_area(pts) < 0.0:
		idx.reverse()
	var guard := 0
	var guard_max := pts.size() * pts.size() * 3
	while idx.size() > 3:
		guard += 1
		if guard > guard_max:
			break
		var m := idx.size()
		var clipped := false
		for i in m:
			var i0: int = (i - 1 + m) % m
			var i1: int = i
			var i2: int = (i + 1) % m
			var a: Vector3 = pts[idx[i0]]
			var b: Vector3 = pts[idx[i1]]
			var c: Vector3 = pts[idx[i2]]
			if _cross2d(a, b, c) <= EPS:
				continue  # reflex or collinear — not an ear
			var contains := false
			for j in m:
				if j == i0 or j == i1 or j == i2:
					continue
				if _inside_triangle(pts[idx[j]], a, b, c):
					contains = true
					break
			if contains:
				continue
			tris.append([idx[i0], idx[i1], idx[i2]])
			idx.remove_at(i)
			clipped = true
			break
		if not clipped:
			break
	if idx.size() == 3:
		tris.append([idx[0], idx[1], idx[2]])
	return tris


## Wrap build_arrays() output in a mesh. Call on the main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex", PackedVector3Array()).size()) == 0:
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
	mat.albedo_color = Color(0.10, 0.30, 0.55, 0.55)  # same as the sea-level plane
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.2
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat
