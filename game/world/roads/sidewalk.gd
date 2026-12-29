extends Node3D
## Kerbs and sidewalks from pack records (step 6.5.1).
##
## Each road record is a centreline: "xy" holds [x_mm, y_mm] int64 pairs in
## EPSG:32618 millimetres, plus "highway" and "sidewalk" (docs/tech/DCP2.md
## §3: 0 unknown, 1 no, 2 both sides, 3 left, 4 right). For every side the
## record allows, the builder emits two flat strips behind the road edge,
## in the same centreline maths as road_mesh.gd (direction from neighbouring
## segments, side vector at right angles):
##
##   - a 0.15 m kerb strip against the road edge, and
##   - a 2 m footway strip behind the kerb.
##
## The kerb sits 2 cm above the road ribbon and the footway 4 cm above it,
## so the three surfaces never z-fight. Heights follow the terrain the same
## way road_mesh.gd drapes its ribbons (Heightfield.sample_height at the
## strip centre); with no terrain dictionary everything is flat.
##
## Which sides get a footway (sides_for): the pack's "sidewalk" tag first —
## 2 both, 3 left only, 4 right only, 1 none. A 0 (unknown) falls back to the
## road class, the same table the compiler uses for its PROC value
## (tools/fuse/run.py SIDEWALK_BY_CLASS: residential, tertiary and secondary
## get both sides, nothing else does). The fallback matters because schema 1
## packs carry no sidewalk column at all, so every record reads 0; without
## it those packs would draw no footways anywhere. A side is never invented
## for a class the table does not name.
##
## Skipped: records with fewer than 2 points, zero-length centrelines, and —
## when pilot_bounds_m is given — roads whose centreline centroid lies
## outside the box. The box is [west, south, east, north] in the same local
## metres as the geometry (east +X, north -Z). The compiler only PROC-fills
## sidewalk inside the pilot box (config/fusion.yaml), so in the streamed
## scene the box check is a second guard, not the only one.
##
## Coordinates follow road_mesh.gd: east becomes +X, north becomes -Z, and
## the origin subtraction is int64 before any float conversion.
##
## Threading: build_sidewalk_arrays() touches no scene nodes and no engine
## singletons, so it runs on a WorkerThreadPool task (the road_mesh.gd
## pattern). Creating the ArrayMeshes and adding the MeshInstance3Ds happens
## here on the main thread when the task completes. Usage:
##
##     var walks := Sidewalk.new()          # preload this script, add as child
##     walks.build_finished.connect(_on_walks_done)
##     walks.request_sidewalks("P_1_1", pack["road"], origin_mm)
##
## signal build_finished(pack_id, node, stats)

signal build_finished(pack_id: String, node: Node3D, stats: Dictionary)

const Heightfield := preload("res://world/terrain/heightfield.gd")
const RoadMesh := preload("res://world/roads/road_mesh.gd")

const KERB_WIDTH_M := 0.15
const FOOTWAY_WIDTH_M := 2.0
const ROAD_LIFT_M := 0.15  # road_mesh.gd LIFT_M: the ribbon height above ground
const KERB_LIFT_M := 0.17  # 2 cm above the ribbon
const FOOTWAY_LIFT_M := 0.19  # 4 cm above the ribbon
# Same table as tools/fuse/run.py SIDEWALK_BY_CLASS and config/fusion.yaml's
# sidewalk fallback_rule. Used only when the pack says 0 (unknown), which is
# every record in a schema 1 pack.
const SIDEWALK_BY_CLASS := {
	"residential": 2, "tertiary": 2, "secondary": 2,
}

var _pending: Dictionary = {}  # task_id -> {"pack_id", "box"}


## Which sides of one road record get a footway: [left, right] booleans.
## Pure; safe on a worker thread. "Left" is the +side direction of
## road_mesh.gd (the side the ribbon builder calls left).
static func sides_for(record: Dictionary) -> Array:
	var code := int(record.get("sidewalk", 0))
	if code == 0:
		code = int(SIDEWALK_BY_CLASS.get(String(record.get("highway", "")), 0))
	match code:
		2:
			return [true, true]
		3:
			return [true, false]
		4:
			return [false, true]
		_:
			return [false, false]


## Queue one pack's sidewalks for building on a worker thread. Returns the
## WorkerThreadPool task id, or -1 when there is nothing to build. The worker
## writes its arrays into a shared box (@see _build_entry); the box is read
## here only after the task reports completion (the road_mesh.gd idiom).
func request_sidewalks(pack_id: String, records: Array, origin_mm: Array, terrain: Dictionary = {}, pilot_bounds_m: Array = []) -> int:
	if records.is_empty():
		return -1
	var box: Dictionary = {"result": null}
	var terrain_copy := terrain.duplicate(true)
	var task_id := WorkerThreadPool.add_task(
		_build_entry.bind(records, origin_mm.duplicate(), terrain_copy, pilot_bounds_m.duplicate(), box), false, "sidewalk:" + pack_id)
	_pending[task_id] = {"pack_id": pack_id, "box": box}
	return task_id


## Worker-thread entry point. Pure maths (build_sidewalk_arrays) plus one
## write into the shared box; nothing here touches the scene tree.
static func _build_entry(records: Array, origin_mm: Array, terrain: Dictionary, pilot_bounds_m: Array, box: Dictionary) -> void:
	box["result"] = build_sidewalk_arrays(records, origin_mm, terrain, pilot_bounds_m)


func _process(_delta: float) -> void:
	if _pending.is_empty():
		return
	for task_id in _pending.keys():
		if not WorkerThreadPool.is_task_completed(task_id):
			continue
		var info: Dictionary = _pending[task_id]
		var pack_id := String(info["pack_id"])
		_pending.erase(task_id)
		var arrays: Dictionary = info["box"]["result"]
		add_child(build_nodes(arrays, pack_id))
		build_finished.emit(pack_id, self, arrays)


## Build the kerb and footway meshes synchronously and return them as a node
## with two MeshInstance3D children. For tests and small packs; streaming
## code uses request_sidewalks().
static func build_mesh_sync(records: Array, origin_mm: Array, terrain: Dictionary = {}, pilot_bounds_m: Array = []) -> Node3D:
	return build_nodes(build_sidewalk_arrays(records, origin_mm, terrain, pilot_bounds_m), "sync")


## Wrap build_sidewalk_arrays output in a node with one MeshInstance3D per
## strip kind (kerb, footway), each with its own material. Main thread only.
static func build_nodes(arrays: Dictionary, pack_id: String) -> Node3D:
	var root := Node3D.new()
	root.name = "Sidewalks_" + pack_id
	var kerb := MeshInstance3D.new()
	kerb.name = "Kerbs_" + pack_id
	kerb.mesh = make_mesh(arrays["kerb"])
	var kerb_material := StandardMaterial3D.new()
	kerb_material.albedo_color = Color(0.62, 0.62, 0.60)
	kerb_material.roughness = 0.9
	kerb_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	kerb.material_override = kerb_material
	root.add_child(kerb)
	var footway := MeshInstance3D.new()
	footway.name = "Footways_" + pack_id
	footway.mesh = make_mesh(arrays["footway"])
	var footway_material := StandardMaterial3D.new()
	footway_material.albedo_color = Color(0.52, 0.52, 0.50)
	footway_material.roughness = 0.95
	footway_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	footway.material_override = footway_material
	root.add_child(footway)
	return root


## Turn one pack's road records into kerb and footway strip arrays. Pure
## maths; safe to run on a worker thread. Returns {"kerb", "footway",
## "road_count", "strip_count", "kerb_count", "skipped"} where "kerb" and
## "footway" are each {"vertices", "normals", "indices", "vertex_count"}.
## strip_count counts footway strips (one per road per side), kerb_count the
## kerb strips beside them. With no terrain dictionary the strips are flat
## at their lift heights; with one, every strip centre is sampled.
static func build_sidewalk_arrays(records: Array, origin_mm: Array, terrain: Dictionary = {}, pilot_bounds_m: Array = []) -> Dictionary:
	var kerb := {"vertices": PackedVector3Array(), "normals": PackedVector3Array(), "indices": PackedInt32Array()}
	var footway := {"vertices": PackedVector3Array(), "normals": PackedVector3Array(), "indices": PackedInt32Array()}
	var built := 0
	var strips := 0
	var kerbs := 0
	var skipped := 0
	var origin_x := int(origin_mm[0])
	var origin_y := int(origin_mm[1])
	var has_box := pilot_bounds_m.size() == 4

	for record in records:
		var xy: Array = record.get("xy", [])
		if xy.size() < 2:
			skipped += 1
			continue
		var sides := sides_for(record)
		if not bool(sides[0]) and not bool(sides[1]):
			skipped += 1
			continue
		var half_width := RoadMesh.width_m_for(record) * 0.5

		var points: Array = []
		for pair in xy:
			var east_m := float(int(pair[0]) - origin_x) / 1000.0
			var north_m := float(int(pair[1]) - origin_y) / 1000.0
			points.append(Vector2(east_m, north_m))
		if has_box and _outside_box(points, pilot_bounds_m):
			skipped += 1
			continue

		var road_built := false
		for side_index in 2:
			if not bool(sides[side_index]):
				continue
			var sign := 1.0 if side_index == 0 else -1.0
			if _append_strip(kerb, points, half_width, sign, KERB_WIDTH_M, KERB_LIFT_M, terrain):
				kerbs += 1
			if _append_strip(footway, points, half_width + KERB_WIDTH_M, sign, FOOTWAY_WIDTH_M, FOOTWAY_LIFT_M, terrain):
				strips += 1
				road_built = true
		if road_built:
			built += 1
		else:
			skipped += 1

	kerb["vertex_count"] = (kerb["vertices"] as PackedVector3Array).size()
	footway["vertex_count"] = (footway["vertices"] as PackedVector3Array).size()
	return {
		"kerb": kerb,
		"footway": footway,
		"road_count": built,
		"strip_count": strips,
		"kerb_count": kerbs,
		"skipped": skipped,
	}


## Append one strip (inner offset to inner offset + width) along a centreline
## to a strip dictionary. Returns true when at least two points survived.
## The strip sits on the "sign" side of the centreline: +1 is the left side
## of road_mesh.gd, -1 the right. Heights are sampled at the strip centre.
static func _append_strip(strip: Dictionary, points: Array, inner_offset: float, sign: float, width: float, lift: float, terrain: Dictionary) -> bool:
	var vertices: PackedVector3Array = strip["vertices"]
	var normals: PackedVector3Array = strip["normals"]
	var indices: PackedInt32Array = strip["indices"]
	var first_vertex := vertices.size()
	var kept := 0
	for i in points.size():
		var dir: Vector2
		if i == 0:
			dir = points[1] - points[0]
		elif i == points.size() - 1:
			dir = points[i] - points[i - 1]
		else:
			dir = points[i + 1] - points[i - 1]
		if dir.length_squared() <= 0.0:
			continue
		dir = dir.normalized()
		var side := Vector2(-dir.y, dir.x) * sign
		var centre: Vector2 = points[i]
		var inner_east := centre.x + side.x * inner_offset
		var inner_north := centre.y + side.y * inner_offset
		var outer_east := centre.x + side.x * (inner_offset + width)
		var outer_north := centre.y + side.y * (inner_offset + width)
		var centre_east := (inner_east + outer_east) * 0.5
		var centre_north := (inner_north + outer_north) * 0.5
		var y := lift
		if not terrain.is_empty():
			var ground := Heightfield.sample_height(terrain, centre_east, centre_north)
			if bool(ground.get("found", false)):
				y = float(ground.get("height", 0.0)) + lift
		vertices.append(Vector3(inner_east, y, -inner_north))
		vertices.append(Vector3(outer_east, y, -outer_north))
		normals.append(Vector3.UP)
		normals.append(Vector3.UP)
		kept += 1
	if kept < 2:
		vertices.resize(first_vertex)
		normals.resize(first_vertex)
		return false
	for i in range(first_vertex, vertices.size() - 2, 2):
		indices.append_array(PackedInt32Array([i, i + 1, i + 2, i + 1, i + 3, i + 2]))
	return true


## True when the centreline centroid is outside [west, south, east, north]
## (local metres). The centroid is the mean of the points, so a road that
## only clips the box corner still counts as inside.
static func _outside_box(points: Array, box: Array) -> bool:
	var east_sum := 0.0
	var north_sum := 0.0
	for point in points:
		east_sum += (point as Vector2).x
		north_sum += (point as Vector2).y
	var east := east_sum / float(points.size())
	var north := north_sum / float(points.size())
	return east < float(box[0]) or north < float(box[1]) or east > float(box[2]) or north > float(box[3])


## Make an ArrayMesh from one strip dictionary. Main thread only.
static func make_mesh(strip: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(strip.get("vertex_count", 0)) == 0:
		return mesh
	var surface_arrays: Array = []
	surface_arrays.resize(Mesh.ARRAY_MAX)
	surface_arrays[Mesh.ARRAY_VERTEX] = strip["vertices"]
	surface_arrays[Mesh.ARRAY_NORMAL] = strip["normals"]
	surface_arrays[Mesh.ARRAY_INDEX] = strip["indices"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
	return mesh
