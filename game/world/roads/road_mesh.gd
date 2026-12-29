extends RefCounted
## Road ribbons (step 4.4.1). Turns each road record's `geom`
## ("lon,lat;lon,lat;...") into a flat grey strip mesh.
##
## Geometry data (vertices/indices) is built on a WorkerThreadPool task;
## the MeshInstance3D is created and added to the scene on the main thread
## via call_deferred, per the step requirement.
##
## Local coordinates: metres relative to (origin_lon, origin_lat) with
## x east, z towards the south (Godot -Z is north):
##   x = (lon - origin_lon) * 111320 * cos(origin_lat)
##   z = -(lat - origin_lat) * 111320
## Ribbon width: record width_m when present, else lanes * 3.2 m, else 7 m.
## Normals are all +Y (flat roads); one shared grey material for all roads.

const METRES_PER_DEG := 111320.0


static func lonlat_to_local(lon: float, lat: float, origin_lon: float, origin_lat: float) -> Vector3:
	var x := (lon - origin_lon) * METRES_PER_DEG * cos(deg_to_rad(origin_lat))
	var z := -(lat - origin_lat) * METRES_PER_DEG
	return Vector3(x, 0.0, z)


static func parse_geom(geom: String) -> Array:
	var pts: Array = []
	for pair in geom.split(";"):
		if pair.is_empty():
			continue
		var parts := pair.split(",")
		if parts.size() == 2:
			pts.append(Vector2(parts[0].to_float(), parts[1].to_float()))
	return pts


static func road_width(record: Dictionary) -> float:
	if record.has("width_m"):
		return maxf(float(record["width_m"]), 1.0)
	if record.has("lanes"):
		return maxf(float(record["lanes"]) * 3.2, 2.0)
	return 7.0


static func build_road_data(records: Array, origin_lon: float, origin_lat: float) -> Dictionary:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	for record in records:
		var r: Dictionary = record
		var lonlat_pts := parse_geom(String(r.get("geom", "")))
		if lonlat_pts.size() < 2:
			continue
		var pts: Array = []
		for p in lonlat_pts:
			var v: Vector2 = p
			pts.append(lonlat_to_local(v.x, v.y, origin_lon, origin_lat))
		var half := road_width(r) * 0.5
		var base := verts.size()
		for i in pts.size():
			var prev: Vector3 = pts[maxi(i - 1, 0)]
			var next: Vector3 = pts[mini(i + 1, pts.size() - 1)]
			var dir := (next - prev)
			dir.y = 0.0
			if dir.length() < 0.0001:
				dir = Vector3.RIGHT
			dir = dir.normalized()
			var side := Vector3(-dir.z, 0.0, dir.x) * half
			verts.append(pts[i] - side)
			verts.append(pts[i] + side)
			normals.append(Vector3.UP)
			normals.append(Vector3.UP)
		for i in pts.size() - 1:
			var a := base + i * 2
			indices.append_array([a, a + 1, a + 2, a + 1, a + 3, a + 2])
	return {"verts": verts, "normals": normals, "indices": indices}


static func make_mesh(data: Dictionary) -> ArrayMesh:
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = data.get("verts", PackedVector3Array())
	arrays[Mesh.ARRAY_NORMAL] = data.get("normals", PackedVector3Array())
	arrays[Mesh.ARRAY_INDEX] = data.get("indices", PackedInt32Array())
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


static func grey_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.35, 0.35, 0.37)
	mat.roughness = 0.95
	return mat


## Build road geometry on a background thread, then add it under parent
## on the main thread. Safe to call with an empty record list (no-op mesh
## of zero triangles is still added so callers/tests can find the node).
func build_roads_async(parent: Node3D, records: Array, origin_lon: float, origin_lat: float) -> void:
	var task := func() -> void:
		var data := build_road_data(records, origin_lon, origin_lat)
		_finish.call_deferred(data, parent)
	WorkerThreadPool.add_task(task)


func _finish(data: Dictionary, parent: Node3D) -> void:
	if not is_instance_valid(parent):
		return
	var mi := MeshInstance3D.new()
	mi.name = "Roads"
	mi.mesh = make_mesh(data)
	mi.material_override = grey_material()
	parent.add_child(mi)
