extends Node3D
## Road ribbons (GDScript). Step 4.4.1.
##
## Turns each road from a DCP1 pack into a flat grey strip mesh. Roads are
## stored in EPSG:32618 metres (easting=x, northing=z); the strip is built in
## the XZ plane at a fixed Y (flat on the ground), extruded across the road's
## width. Vertex arrays are built on a background thread (WorkerThreadPool) and
## the resulting ArrayMesh is added to the scene on the main thread.

const Y_LEVEL: float = 0.2
const ROAD_GREY: Color = Color(0.42, 0.42, 0.45)

@export var pack_path: String = "out/packs/pilot/P_0_0.pack"

var _reader: RefCounted


func _ready() -> void:
	_reader = load("res://world/streaming/dcp1_reader.gd")
	build_roads()


func build_roads() -> void:
	var result: Dictionary = _reader.call("read_pack", pack_path)
	if result.is_empty():
		push_error("road_mesh: failed to read " + pack_path)
		return
	var roads: Array = result.get("records", {}).get("road", [])
	if roads.is_empty():
		return
	# out_array is a refcounted Array; the worker mutates it and the main
	# thread reads it after wait_to_finish() returns.
	var out_array := []
	var task_id := WorkerThreadPool.add_task(_build_task.create_func(roads, out_array), "road_mesh_build")
	WorkerThreadPool.wait_for_task_completion(task_id)
	_add_mesh(out_array)


func _build_task(roads: Array, out_array: Array) -> void:
	## Runs on a worker thread. Appends [vertices, indices] to out_array.
	var verts: PackedVector3Array = PackedVector3Array()
	var indices: PackedInt32Array = PackedInt32Array()
	var v: int = 0
	for road in roads:
		var x1: float = float(road["x1"])
		var y1: float = float(road["y1"])
		var x2: float = float(road["x2"])
		var y2: float = float(road["y2"])
		var width: float = float(road.get("width", 6.0))
		var half: float = width * 0.5
		var dx: float = x2 - x1
		var dy: float = y2 - y1
		var len: float = sqrt(dx * dx + dy * dy)
		if len < 1e-6:
			continue
		# Perpendicular offset (in the XZ plane) for the two ribbon edges.
		var nx: float = -dy / len * half
		var nz: float = dx / len * half
		# Quad corners.
		verts.append(Vector3(x1 + nx, Y_LEVEL, y1 + nz))
		verts.append(Vector3(x2 + nx, Y_LEVEL, y2 + nz))
		verts.append(Vector3(x2 - nx, Y_LEVEL, y2 - nz))
		verts.append(Vector3(x1 - nx, Y_LEVEL, y1 - nz))
		indices.append_array([v, v + 1, v + 2, v, v + 2, v + 3])
		v += 4
	out_array.append(verts)
	out_array.append(indices)


func _add_mesh(arrays: Array) -> void:
	## Runs on the main thread. Assembles the ArrayMesh and adds it to the scene.
	if arrays.is_empty() or arrays.size() < 2:
		return
	var verts: PackedVector3Array = arrays[0]
	var indices: PackedInt32Array = arrays[1]
	var mesh := ArrayMesh.new()
	var surface := MeshSurface.new()
	surface.set_vertex_array(verts)
	surface.set_index_array(indices)
	surface.set_material(_road_material())
	mesh.add_surface(surface)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	add_child(mi)


func _road_material() -> Material:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = ROAD_GREY
	mat.roughness = 0.9
	return mat
