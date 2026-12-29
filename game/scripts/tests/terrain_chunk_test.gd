extends Node3D
## Step 5.1.2: one chunked heightfield mesh built from a fixed synthetic
## height grid (a ramp and a pit, no DEM yet) on a WorkerThreadPool thread,
## then turned into an ArrayMesh and added to the scene on the main thread.
## Prints PASS with its vertex, triangle and draw-call counts.
## Rendered by tools/shot.sh so the result is also a picture.
##
## Numbers to report: docs/tech/TERRAIN_SPIKE.md sizes a chunk as a 128 m tile
## at 16 m posts, which is a 9 x 9 sample grid; the prototype uses that grid.

const TerrainMesh := preload("res://world/terrain/terrain_mesh.gd")

const TILE_M := 128.0
const POST_M := 16.0
const GRID := 9  # (128 / 16) + 1 samples per side
const EXPECTED_VERTICES := GRID * GRID
const EXPECTED_TRIANGLES := (GRID - 1) * (GRID - 1) * 2


func _ready() -> void:
	_build.call_deferred()


func _build() -> void:
	var label: Label = $UI/Label
	_setup_camera()
	var main_thread_id := OS.get_thread_caller_id()

	var box: Dictionary = {"result": null}
	var builder := TerrainMesh.new()
	var task_id := builder.request_synthetic(GRID, POST_M, box)
	if task_id < 0:
		_fail(label, ["WorkerThreadPool refused the terrain task"])
		return

	# Poll on the main thread until the worker reports completion (the
	# road_mesh.gd loop), then read the box. Bounded so a stuck pool fails
	# loudly instead of hanging the CI job.
	var waited := 0
	while not WorkerThreadPool.is_task_completed(task_id):
		await get_tree().process_frame
		waited += 1
		if waited > 600:
			_fail(label, ["terrain worker did not finish within 600 frames"])
			return
	WorkerThreadPool.wait_for_task_completion(task_id)

	var arrays: Dictionary = box["result"]
	var problems: Array = []
	var vertex_count := int(arrays.get("vertex_count", 0))
	var triangle_count := int(arrays.get("triangle_count", 0))
	var indices: PackedInt32Array = arrays.get("indices", PackedInt32Array())

	if vertex_count != EXPECTED_VERTICES:
		problems.append("expected %d vertices, built %d" % [EXPECTED_VERTICES, vertex_count])
	if triangle_count != EXPECTED_TRIANGLES:
		problems.append("expected %d triangles, built %d" % [EXPECTED_TRIANGLES, triangle_count])
	if indices.size() != triangle_count * 3:
		problems.append("index count is not 3 per triangle")

	var worker_thread := int(box.get("thread_id", 0))
	if worker_thread == 0:
		problems.append("the worker did not record its thread id")
	elif worker_thread == main_thread_id:
		problems.append("the chunk was built on the main thread, not a worker")

	var mesh := TerrainMesh.make_mesh(arrays)
	if mesh.get_surface_count() != 1:
		problems.append("mesh has %d surfaces, expected 1" % mesh.get_surface_count())

	var instance := MeshInstance3D.new()
	instance.name = "TerrainChunk"
	instance.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.42, 0.5, 0.34)
	material.roughness = 0.95
	instance.material_override = material
	add_child(instance)

	var heights := TerrainMesh.synthetic_heights(GRID, POST_M)
	var lowest := 1.0e9
	var highest := -1.0e9
	for h in heights:
		lowest = minf(lowest, float(h))
		highest = maxf(highest, float(h))

	var counts := "vertices=%d triangles=%d draw_calls=1" % [vertex_count, triangle_count]
	if problems.is_empty():
		print("PASS: TERRAIN CHUNK %s grid=%d spacing_m=%.0f tile_m=%.0f worker_thread=%d main_thread=%d height_m=%.1f..%.1f" % [
			counts, GRID, POST_M, TILE_M, worker_thread, main_thread_id, lowest, highest
		])
		label.text = "PASS  TERRAIN CHUNK\n" + counts.replace(" ", "\n") + "\ngrid %d @ %.0f m posts, %.0f m tile\nheights %.1f .. %.1f m\nbuilt on worker thread %d" % [
			GRID, POST_M, TILE_M, lowest, highest, worker_thread
		]
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		_fail(label, problems)


func _setup_camera() -> void:
	var camera: Camera3D = $Camera
	camera.fov = 55.0
	# low south-east view across the ramp toward the pit in the north-east
	camera.position = Vector3(150, 95, 165)
	camera.look_at(Vector3(-10, 28, -20), Vector3.UP)

	var light := DirectionalLight3D.new()
	light.name = "Sun"
	light.rotation_degrees = Vector3(-45, -40, 0)
	light.light_energy = 1.3
	add_child(light)


func _fail(label: Label, problems: Array) -> void:
	var joined := ""
	for problem in problems:
		joined += String(problem) + "\n"
	print("FAIL: TERRAIN CHUNK " + joined.strip_edges())
	label.text = "FAIL  TERRAIN CHUNK\n" + joined
	label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
