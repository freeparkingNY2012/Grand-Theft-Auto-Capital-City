extends Node3D
## Step 5.1.6: prototype one heightfield chunk (canonical merged Phase 5 breakdown on main; originally written as 5.1.2 against the pre-merge breakdown). Builds a fixed synthetic
## height grid (an eastward ramp with a pit in it, no DEM yet) on a
## WorkerThreadPool task, adds the mesh on the main thread, and prints PASS
## with the vertex and triangle counts when they match the grid arithmetic.
## Rendered by tools/shot.sh so the result is also a picture.
##
## Grid: 17 x 17 samples at 16 m spacing (a 256 m chunk).
## Heights: ramp 0.05 m per metre eastward (0 to 12.8 m), minus a pit of
## 8 m depth centred 192 m east / 128 m north with a 32 m falloff.

const TerrainMesh := preload("res://world/terrain/terrain_mesh.gd")

const ROWS := 17
const COLS := 17
const SPACING_M := 16.0
const EXPECTED_VERTICES := ROWS * COLS
const EXPECTED_TRIANGLES := (ROWS - 1) * (COLS - 1) * 2

var _label: Label
var _holder := {"result": {}}
var _task := -1
var _reported := false


func _ready() -> void:
	_label = $UI/Label
	var camera: Camera3D = $Camera
	camera.position = Vector3(128.0, 240.0, 150.0)
	camera.look_at(Vector3(128.0, 0.0, -128.0), Vector3(0, 0, -1))
	_label.text = "building terrain chunk..."
	_task = WorkerThreadPool.add_task(_build_chunk.bind(_holder))


## Fixed synthetic heights: eastward ramp minus a gaussian pit.
static func synthetic_heights() -> Array:
	var heights: Array = []
	for r in ROWS:
		var row: Array = []
		for c in COLS:
			var east := float(c) * SPACING_M
			var north := float(r) * SPACING_M
			var ramp := east * 0.05
			var dx := east - 192.0
			var dn := north - 128.0
			var pit := -8.0 * exp(-(dx * dx + dn * dn) / (2.0 * 32.0 * 32.0))
			row.append(ramp + pit)
		heights.append(row)
	return heights


## Worker thread: pure arrays only (Godot 4.4 has no get_task_result, so
## the result goes into the shared holder dictionary).
func _build_chunk(holder: Dictionary) -> void:
	holder["result"] = TerrainMesh.build_arrays(synthetic_heights(), SPACING_M)


func _process(_delta: float) -> void:
	if _reported or _task < 0:
		return
	if not WorkerThreadPool.is_task_completed(_task):
		return
	_reported = true
	var arrays: Dictionary = _holder.get("result", {})
	var problems: Array = []
	var vertices := int(arrays.get("vertex", PackedVector3Array()).size())
	var triangles := int(arrays.get("index", PackedInt32Array()).size()) / 3
	if vertices != EXPECTED_VERTICES:
		problems.append("vertices %d, grid says %d" % [vertices, EXPECTED_VERTICES])
	if triangles != EXPECTED_TRIANGLES:
		problems.append("triangles %d, grid says %d" % [triangles, EXPECTED_TRIANGLES])

	var mesh := TerrainMesh.make_mesh(arrays)
	if mesh.get_surface_count() != 1:
		problems.append("mesh surfaces %d, expected 1" % mesh.get_surface_count())

	if problems.is_empty():
		var instance := MeshInstance3D.new()
		instance.name = "TerrainChunk"
		instance.mesh = mesh
		instance.material_override = TerrainMesh.make_material()
		add_child(instance)
		var line := "PASS: TERRAIN CHUNK vertices=%d triangles=%d spacing_m=%d" % [vertices, triangles, int(SPACING_M)]
		print(line)
		_label.text = "PASS  TERRAIN CHUNK\nvertices: %d\ntriangles: %d\n (synthetic ramp + pit, no DEM)" % [vertices, triangles]
		_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for problem in problems:
			joined += String(problem) + "\n"
		print("FAIL: TERRAIN CHUNK " + joined.strip_edges())
		_label.text = "FAIL  TERRAIN CHUNK\n" + joined
		_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)
