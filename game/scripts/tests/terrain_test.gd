extends Node3D
## Steps 5.1.6 + 5.3.2: chunked heightfield meshes, synthetic then DTM1 fixture.
## Step 5.1.6: one chunked heightfield mesh built from a fixed synthetic
## height grid (a ramp and a pit, no DEM yet) on a WorkerThreadPool thread,
## then turned into an ArrayMesh and added to the scene on the main thread.
## Prints PASS with its vertex, triangle and draw-call counts.
## Rendered by tools/shot.sh so the result is also a picture
## (out/preview/terrain_tile.png).
##
## Sizes: docs/tech/TERRAIN_SPIKE.md and docs/tech/TERRAIN.md size a tile at
## 512 m with 16 m posts (33 x 33 samples). The prototype keeps the 16 m post
## and cuts a 128 m chunk out of it (9 x 9 samples) so the picture is legible.

const Heightfield := preload("res://world/terrain/heightfield.gd")

const TILE_M := 128.0
const POST_M := 16.0
const GRID := 9  # (128 / 16) + 1 samples per side
const EXPECTED_VERTICES := GRID * GRID
const EXPECTED_TRIANGLES := (GRID - 1) * (GRID - 1) * 2


func _ready() -> void:
	_build()


func _build() -> void:
	var label: Label = $UI/Label
	_setup_camera()
	var main_thread_id := OS.get_thread_caller_id()

	var box: Dictionary = {"result": null}
	var builder := Heightfield.new()
	var task_id := builder.request_synthetic(GRID, POST_M, box)
	if task_id < 0:
		_fail(label, ["WorkerThreadPool refused the terrain task"])
		return

	# Wait on the main thread for the worker (the road_mesh.gd polling shape,
	# but a bounded blocking wait here so a 5-frame shot cannot race it: the
	# worker does pure maths and never waits for the main thread).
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

	var mesh := Heightfield.make_mesh(arrays)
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

	var heights := Heightfield.synthetic_heights(GRID, POST_M)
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
		label.text = "PASS  TERRAIN CHUNK\n" + counts.replace(" ", "\n") + "\ngrid %d @ %.0f m posts, %.0f m chunk\nheights %.1f .. %.1f m\nbuilt on worker thread %d" % [
			GRID, POST_M, TILE_M, lowest, highest, worker_thread
		]
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
		_build_tile(label)
	else:
		_fail(label, problems)


## Phase 2 (step 5.3.2): read the synthetic DTM1 fixture tile written by
## tools/make_test_terrain.py, build its arrays on a worker task, and check
## the counts against the tile header. Prints PASS: TERRAIN TILES.
func _build_tile(label: Label) -> void:
	var fixture_path := ProjectSettings.globalize_path("res://").path_join("../out/terrain/test/T_0_0.dtm").simplify_path()
	var tile: Dictionary = Heightfield.read_dtm(fixture_path)
	if tile.is_empty():
		_fail_tiles(label, ["read_dtm returned nothing for " + fixture_path + " (run tools/make_test_terrain.py first)"])
		return
	var header: Dictionary = tile.get("header", {})
	var box: Dictionary = {"result": null}
	var task_id := WorkerThreadPool.add_task(_build_tile_worker.bind(tile, box), false, "heightfield-tile")
	if task_id < 0:
		_fail_tiles(label, ["WorkerThreadPool refused the tile task"])
		return
	WorkerThreadPool.wait_for_task_completion(task_id)
	var arrays: Dictionary = box.get("result", {})
	var problems: Array = []
	var vertex_count := int(arrays.get("vertex_count", 0))
	var triangle_count := int(arrays.get("triangle_count", 0))
	if int(header.get("columns", 0)) != 33 or int(header.get("rows", 0)) != 33:
		problems.append("fixture header %dx%d, expected 33x33" % [int(header.get("columns", 0)), int(header.get("rows", 0))])
	if str(header.get("tile_id", "")) != "T_0_0" or str(header.get("source", "")) != "PROC":
		problems.append("fixture identity tile_id=%s source=%s, expected T_0_0/PROC" % [str(header.get("tile_id", "")), str(header.get("source", ""))])
	if float(header.get("post_m", 0.0)) <= 0.0:
		problems.append("post_m %s not positive" % str(header.get("post_m", "?")))
	if vertex_count != 33 * 33:
		problems.append("expected %d vertices, built %d" % [33 * 33, vertex_count])
	if triangle_count != 32 * 32 * 2:
		problems.append("expected %d triangles, built %d" % [32 * 32 * 2, triangle_count])
	var mesh := Heightfield.make_mesh(arrays)
	if mesh.get_surface_count() != 1:
		problems.append("mesh has %d surfaces, expected 1" % mesh.get_surface_count())
	if not problems.is_empty():
		_fail_tiles(label, problems)
		return
	var instance := MeshInstance3D.new()
	instance.name = "TerrainTile"
	instance.mesh = mesh
	# Step 5.3.3: the tile takes the first terrain material (flat colour,
	# shaded by its vertex normals). PASS TILES requires the material to be
	# on the instance with the expected albedo.
	var TerrainMaterial := preload("res://world/terrain/terrain_material.gd")
	var applied_material := TerrainMaterial.apply(instance)
	if instance.material_override != applied_material \
			or applied_material.albedo_color != TerrainMaterial.ALBEDO:
		_fail_tiles(label, ["terrain material not applied with expected albedo"])
		return
	instance.position = Vector3(-320.0, 0.0, 0.0)
	add_child(instance)
	print("PASS: TERRAIN TILES tile=%s vertices=%d triangles=%d post_m=%.3f" % [str(header.get("tile_id", "?")), vertex_count, triangle_count, float(header.get("post_m", 0.0))])
	label.text += "\nPASS  TERRAIN TILES (DTM1 fixture)"


static func _build_tile_worker(tile: Dictionary, box: Dictionary) -> void:
	box["result"] = Heightfield.build_arrays_from_dtm(tile)


func _fail_tiles(label: Label, problems: Array) -> void:
	var joined := ""
	for problem in problems:
		joined += String(problem) + "\n"
	print("FAIL: TERRAIN TILES " + joined.strip_edges())
	label.text = "FAIL  TERRAIN TILES\n" + joined
	label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)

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
