extends Node3D
## Step 5.3.2: build one ArrayMesh per DTM1 tile with terrain_mesh.gd.
##
## Reads the .dtm tiles compiled by tools/terrain/compile.py (5.3.1) from
## out/terrain/pilot/, builds each tile's heightfield mesh on a WorkerThreadPool
## thread, and adds the MeshInstance3D to the scene on the main thread. Prints
## PASS with the tile count, vertex and triangle counts. Rendered by tools/shot.sh
## so the result is also a picture (out/preview/terrain_tiles.png).
##
## The tile path is overridable with the --tiles= argument so CI can point at
## the compiled pilot tiles; the default is out/terrain/pilot.

const TerrainMesh := preload("res://world/terrain/terrain_mesh.gd")

const DEFAULT_TILES_DIR := "out/terrain/pilot"


func _ready() -> void:
	_build()


func _build() -> void:
	var label: Label = $UI/Label
	_setup_camera()
	var tiles_dir := DEFAULT_TILES_DIR
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--tiles="):
			tiles_dir = a.substr(8)

	var dir := DirAccess.open(tiles_dir)
	if dir == null:
		_fail(label, ["cannot open tiles dir " + tiles_dir])
		return
	var files: Array = []
	dir.list_dir_begin()
	var fname := dir.get_next()
	while fname != "":
		if fname.ends_with(".dtm"):
			files.append(tiles_dir.rstrip("/") + "/" + fname)
		fname = dir.get_next()
	files.sort()
	if files.is_empty():
		_fail(label, ["no .dtm tiles in " + tiles_dir])
		return

	var builder := TerrainMesh.new()
	var main_thread_id := OS.get_thread_caller_id()
	var total_verts := 0
	var total_tris := 0
	var problems: Array = []

	for path in files:
		var box: Dictionary = {"result": null}
		var task_id := builder.request_tile(path, box)
		if task_id < 0:
			problems.append("WorkerThreadPool refused " + path)
			continue
		WorkerThreadPool.wait_for_task_completion(task_id)
		var arrays: Dictionary = box.get("result", {})
		if int(arrays.get("vertex_count", 0)) == 0:
			problems.append("no mesh for " + path)
			continue
		var mesh := TerrainMesh.make_mesh(arrays)
		var instance := MeshInstance3D.new()
		instance.mesh = mesh
		instance.position = arrays.get("position", Vector3.ZERO)
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(0.42, 0.5, 0.34)
		material.roughness = 0.95
		instance.material_override = material
		add_child(instance)
		total_verts += int(arrays.get("vertex_count", 0))
		total_tris += int(arrays.get("triangle_count", 0))

	if problems.is_empty():
		print("PASS: TERRAIN TILES tiles=%d vertices=%d triangles=%d" % [files.size(), total_verts, total_tris])
		label.text = "PASS  TERRAIN TILES\ntiles %d\nvertices %d\ntriangles %d" % [files.size(), total_verts, total_tris]
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		_fail(label, problems)


func _setup_camera() -> void:
	var camera: Camera3D = $Camera
	camera.fov = 55.0
	camera.position = Vector3(0, 300, 400)
	camera.look_at(Vector3(0, 0, 0), Vector3.UP)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-50, -45, 0)
	light.light_energy = 1.3
	add_child(light)


func _fail(label: Label, problems: Array) -> void:
	var joined := ""
	for problem in problems:
		joined += String(problem) + "\n"
	print("FAIL: TERRAIN TILES " + joined.strip_edges())
	label.text = "FAIL  TERRAIN TILES\n" + joined
	label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
