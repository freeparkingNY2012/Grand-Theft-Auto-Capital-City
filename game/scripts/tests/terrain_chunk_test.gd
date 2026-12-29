extends Node3D
## Step 5.1.2: build one chunked heightfield from a fixed synthetic grid
## (a ramp rising eastward, with a pit dug at the centre) on a worker
## thread, show it, and print PASS with vertex/triangle counts.
## tools/shot.sh renders it; CI greps the PASS line (D-039).
##
## Worker pattern follows road_mesh.gd: the task writes its result into a
## shared Dictionary box and _process polls is_task_completed. (Awaiting
## WorkerThreadPool.task_completed / get_task_result does not parse in
## Godot 4.4.1 — CI runs 52603186905 and 52609375429, exact errors there.)

const Terrain := preload("res://world/terrain/terrain_mesh.gd")

const COLS := 9
const ROWS := 9
const CELL_M := 16.0

var _pending: Dictionary = {}
var _done := false


func _ready() -> void:
	var heights := PackedFloat32Array()
	for r in range(ROWS):
		for c in range(COLS):
			var h := float(c) * 0.6  # ramp rising to the east
			var d := Vector2(c - 4, r - 4).length()
			if d < 1.5:
				h -= 4.0  # the pit
			heights.append(h)
	var box: Dictionary = {"result": null}
	var task_id := WorkerThreadPool.add_task(
		_build_entry.bind(heights, box), false, "terrain_chunk_test")
	_pending[task_id] = box


static func _build_entry(heights: PackedFloat32Array, box: Dictionary) -> void:
	box["result"] = Terrain.build_heightfield(heights, COLS, ROWS, CELL_M)


func _process(_delta: float) -> void:
	if _done or _pending.is_empty():
		return
	for task_id in _pending.keys():
		if not WorkerThreadPool.is_task_completed(task_id):
			continue
		var box: Dictionary = _pending[task_id]
		_pending.erase(task_id)
		_finish(box.get("result"))


func _finish(mesh: Variant) -> void:
	_done = true
	var label: Label = $UI/Label
	var expected_verts: int = Terrain.vertex_count(COLS, ROWS)
	var tris := 0
	var got_verts := 0
	if mesh is ArrayMesh:
		var am := mesh as ArrayMesh
		if am.get_surface_count() > 0:
			var arrays: Array = am.surface_get_arrays(0)
			got_verts = (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
			tris = got_verts / 3
	if mesh is ArrayMesh and got_verts == expected_verts and tris == expected_verts / 3:
		var instance := MeshInstance3D.new()
		instance.mesh = mesh
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.45, 0.62, 0.35)
		instance.material_override = mat
		add_child(instance)
		print("PASS: terrain chunk verts=%d tris=%d grid=%dx%d cell_m=%s" % [
			got_verts, tris, COLS, ROWS, CELL_M])
		label.text = "PASS\nverts: %d\ntris: %d" % [got_verts, tris]
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var msg := "terrain chunk failed: verts=%d expected=%d" % [got_verts, expected_verts]
		push_error(msg)
		print("FAIL: " + msg)
		label.text = "FAIL\n" + msg
		label.add_theme_color_override("font_color", Color(0.95, 0.55, 0.55))
