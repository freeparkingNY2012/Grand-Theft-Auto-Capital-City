extends Node3D
## Buildings from the packs (GDScript). Step 4.4.2.
##
## Extrudes each building footprint (the DCP1 `ring` field, a polygon of
## "easting,northing" pairs in EPSG:32618 metres) to its `height`, with a flat
## colour per building. The footprint lies in the XZ plane; the building
## rises along Y. Meshes are built on a background thread (WorkerThreadPool)
## and added to the scene on the main thread.

const BASE_Y: float = 0.0
const BUILDING_GREY: Color = Color(0.62, 0.58, 0.54)

@export var pack_path: String = "out/packs/pilot/P_0_0.pack"

var _reader: RefCounted


func _ready() -> void:
	_reader = load("res://world/streaming/dcp1_reader.gd")
	build_buildings()


func build_buildings() -> void:
	var result: Dictionary = _reader.call("read_pack", pack_path)
	if result.is_empty():
		push_error("building_mesh: failed to read " + pack_path)
		return
	var buildings: Array = result.get("records", {}).get("building", [])
	if buildings.is_empty():
		return
	var out_array := []
	var task_id := WorkerThreadPool.add_task(_build_task.create_func(buildings, out_array), "building_mesh_build")
	WorkerThreadPool.wait_for_task_completion(task_id)
	_add_mesh(out_array)


func parse_ring(ring_str: String) -> Array:
	## "x,y x,y ..." -> Array of Vector3 (x, BASE_Y, z).
	var pts: Array = []
	for tok in ring_str.split(" "):
		if tok.is_empty():
			continue
		var parts: Array = tok.split(",")
		if parts.size() < 2:
			continue
		pts.append(Vector3(float(parts[0]), BASE_Y, float(parts[1])))
	return pts


func _build_task(buildings: Array, out_array: Array) -> void:
	## Runs on a worker thread. Appends [verts, indices, normals] to out_array.
	var verts: PackedVector3Array = PackedVector3Array()
	var indices: PackedInt32Array = PackedInt32Array()
	var v: int = 0
	for b in buildings:
		var ring: Array = parse_ring(b["ring"])
		if ring.size() < 3:
			continue
		var height: float = float(b.get("height", 10.0))
		if height <= 0.0:
			height = 10.0
		# Side walls around the perimeter (extruded up to `height`).
		var n: int = ring.size()
		for i in n:
			var a: Vector3 = ring[i]
			var b_pt: Vector3 = ring[(i + 1) % n]
			verts.append(Vector3(a.x, BASE_Y, a.z))
			verts.append(Vector3(b_pt.x, BASE_Y, b_pt.z))
			verts.append(Vector3(b_pt.x, BASE_Y + height, b_pt.z))
			verts.append(Vector3(a.x, BASE_Y + height, a.z))
			indices.append_array([v, v + 1, v + 2, v, v + 2, v + 3])
			v += 4
		# Top face (fan triangulation at height) and bottom face (reversed).
		for i in n - 2:
			# Top.
			verts.append(Vector3(ring[0].x, BASE_Y + height, ring[0].z))
			verts.append(Vector3(ring[i + 1].x, BASE_Y + height, ring[i + 1].z))
			verts.append(Vector3(ring[i + 2].x, BASE_Y + height, ring[i + 2].z))
			indices.append_array([v, v + 1, v + 2])
			v += 3
			# Bottom (reverse winding for correct normal).
			verts.append(Vector3(ring[0].x, BASE_Y, ring[0].z))
			verts.append(Vector3(ring[i + 2].x, BASE_Y, ring[i + 2].z))
			verts.append(Vector3(ring[i + 1].x, BASE_Y, ring[i + 1].z))
			indices.append_array([v, v + 1, v + 2])
			v += 3
	out_array.append(verts)
	out_array.append(indices)


func _add_mesh(arrays: Array) -> void:
	## Runs on the main thread. Assembles one ArrayMesh for all buildings.
	if arrays.is_empty() or arrays.size() < 2:
		return
	var verts: PackedVector3Array = arrays[0]
	var indices: PackedInt32Array = arrays[1]
	var mesh := ArrayMesh.new()
	var surface := MeshSurface.new()
	surface.set_vertex_array(verts)
	surface.set_index_array(indices)
	surface.set_material(_building_material())
	mesh.add_surface(surface)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	add_child(mi)


func _building_material() -> Material:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = BUILDING_GREY
	mat.roughness = 0.85
	return mat
