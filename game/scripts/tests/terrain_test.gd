extends Node3D
## Step 5.1.6: terrain chunk prototype. Builds one chunked heightfield from a
## fixed synthetic height grid (no DEM yet) on a WorkerThreadPool task, adds
## it to the scene on the main thread, and prints PASS with the mesh counts
## the spike decision (5.1.3) needs: vertices, triangles, and draw calls
## (one surface on one MeshInstance3D = one draw call for the chunk).
##
## Grid: 33x33 samples at 16 m posts over 512 m. Heights are a deterministic
## formula (east ramp + sine ridge + gaussian pit), so the counts and the
## picture are reproducible. Row 0 is the south edge, as in
## world/terrain/terrain_mesh.gd.

const TerrainMesh := preload("res://world/terrain/terrain_mesh.gd")

const COLS := 33
const ROWS := 33
const POST_M := 16.0


var _label: Label
var _task_id := -1
var _box: Dictionary = {}


func _ready() -> void:
	_label = $UI/Label
	var camera: Camera3D = $Camera
	camera.position = Vector3(0, 380, 430)
	camera.look_at(Vector3(0, 5, 0), Vector3.UP)

	var heights: Array = []
	for r in ROWS:
		var row: Array = []
		var north_m := float(r - ROWS / 2) * POST_M
		for c in COLS:
			var east_m := float(c - COLS / 2) * POST_M
			var pit := -6.0 * exp(-((east_m - 80.0) * (east_m - 80.0) + north_m * north_m) / 8000.0)
			row.append(10.0 + east_m * 0.02 + 3.0 * sin(north_m * 0.02) + pit)
		heights.append(row)

	_box = {"result": null}
	_task_id = WorkerThreadPool.add_task(_build_entry.bind(heights, POST_M, _box), false, "terrain_test")
	_label.text = "building terrain chunk on worker thread..."


static func _build_entry(heights: Array, post_m: float, box: Dictionary) -> void:
	box["result"] = TerrainMesh.build_chunk_arrays(heights, post_m)


func _process(_delta: float) -> void:
	if _task_id < 0 or not WorkerThreadPool.is_task_completed(_task_id):
		return
	_task_id = -1
	var arrays: Dictionary = _box["result"]
	var expected_vertices := COLS * ROWS
	var expected_triangles := (COLS - 1) * (ROWS - 1) * 2
	var problems: Array = []
	if int(arrays.get("vertex_count", 0)) != expected_vertices:
		problems.append("vertices %d, expected %d" % [int(arrays.get("vertex_count", 0)), expected_vertices])
	if int(arrays.get("triangle_count", 0)) != expected_triangles:
		problems.append("triangles %d, expected %d" % [int(arrays.get("triangle_count", 0)), expected_triangles])

	var instance := MeshInstance3D.new()
	instance.name = "TerrainChunk"  # one chunk mesh
	instance.mesh = TerrainMesh.make_mesh(arrays)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.35, 0.42, 0.3)
	mat.roughness = 1.0
	instance.material_override = mat
	add_child(instance)

	if not problems.is_empty():
		var joined := "; ".join(PackedStringArray(problems))
		print("FAIL: TERRAIN CHUNK " + joined)
		_label.text = "FAIL  TERRAIN CHUNK\n" + joined
		_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)
		return

	print("PASS: TERRAIN CHUNK vertices=%d triangles=%d draw_calls=1 cols=%d rows=%d post_m=%d" % [
		expected_vertices, expected_triangles, COLS, ROWS, int(POST_M)])
	_label.text = "PASS  TERRAIN CHUNK\nvertices: %d\ntriangles: %d\ndraw calls: 1" % [expected_vertices, expected_triangles]
	_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
