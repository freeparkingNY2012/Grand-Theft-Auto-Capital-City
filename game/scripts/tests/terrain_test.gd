extends Node3D
## Step 5.1.2: prototype one heightfield chunk. Builds a fixed synthetic
## height grid (a west-to-east ramp with a pit in it, no DEM yet) covering
## one 128 m pack tile, hands it to terrain_mesh.gd on a worker thread, and
## prints PASS with the vertex, triangle and draw-call counts when the mesh
## that comes back is the grid that went in. tools/shot.sh renders it, so
## the ramp and the pit are also a picture. The counts are the numbers the
## 5.1.3 decision (and TERRAIN_SPIKE.md) asked this prototype to publish.

const SIZE := 17  # vertices per side: 16 cells of 8 m = one 128 m tile
const SPACING_M := 8.0
const CHUNK_ID := "prototype"

var _label: Label
var _expected_min := 0.0
var _expected_max := 0.0


func _ready() -> void:
	_label = $UI/Label
	_setup_camera_and_light()

	var heights: Array = []
	for j in SIZE:
		var row: Array = []
		for i in SIZE:
			var x := float(i) * SPACING_M - 64.0
			var z := float(j) * SPACING_M - 64.0
			row.append(_synthetic_height(x, z))
		heights.append(row)
	_expected_min = INF
	_expected_max = -INF
	for row in heights:
		for h in row:
			_expected_min = minf(_expected_min, float(h))
			_expected_max = maxf(_expected_max, float(h))

	var terrain = $Terrain
	terrain.build_finished.connect(_on_terrain_finished)
	if terrain.request_heights(CHUNK_ID, heights, SPACING_M) < 0:
		_fail("terrain_mesh refused the synthetic grid")
		return
	_label.text = "building heightfield chunk..."


## Ramp rising west to east (0 m to 10 m across the tile) with one round
## pit west of centre, 7 m deep at its middle. Pure function of position,
## so the grid is fixed and reproducible.
func _synthetic_height(x: float, z: float) -> float:
	var ramp := (x + 64.0) / 128.0 * 10.0
	var dx := x - (-24.0)
	var dz := z - 16.0
	var pit := -7.0 * exp(-(dx * dx + dz * dz) / (2.0 * 14.0 * 14.0))
	return ramp + pit


func _on_terrain_finished(chunk_id: String, mesh_instance: MeshInstance3D, stats: Dictionary) -> void:
	var expected_vertices := SIZE * SIZE
	var expected_triangles := (SIZE - 1) * (SIZE - 1) * 2
	var problems: Array = []
	if chunk_id != CHUNK_ID:
		problems.append("chunk_id %s, expected %s" % [chunk_id, CHUNK_ID])
	if int(stats.get("vertex_count", 0)) != expected_vertices:
		problems.append("vertices %d, grid says %d" % [int(stats.get("vertex_count", 0)), expected_vertices])
	if int(stats.get("triangle_count", 0)) != expected_triangles:
		problems.append("triangles %d, grid says %d" % [int(stats.get("triangle_count", 0)), expected_triangles])
	if mesh_instance == null or mesh_instance.mesh == null:
		problems.append("no mesh came back")
	elif mesh_instance.mesh.get_surface_count() != 1:
		problems.append("surfaces %d, expected 1" % mesh_instance.mesh.get_surface_count())
	var h_min := float(stats.get("height_min_m", 0.0))
	var h_max := float(stats.get("height_max_m", 0.0))
	if absf(h_min - _expected_min) > 0.01 or absf(h_max - _expected_max) > 0.01:
		problems.append("height range %.2f..%.2f, grid says %.2f..%.2f" % [h_min, h_max, _expected_min, _expected_max])

	if not problems.is_empty():
		var joined := ""
		for problem in problems:
			joined += String(problem) + "\n"
		_fail(joined.strip_edges())
		return

	# One chunk, one surface, one MeshInstance3D: one draw call.
	var draw_calls := mesh_instance.mesh.get_surface_count()
	print("PASS: TERRAIN_CHUNK vertices=%d triangles=%d draw_calls=%d height_min_m=%.2f height_max_m=%.2f" % [
		expected_vertices, expected_triangles, draw_calls, h_min, h_max])
	_label.text = "PASS  TERRAIN CHUNK\nvertices: %d\ntriangles: %d\ndraw calls: %d\nheight: %.2f .. %.2f m" % [
		expected_vertices, expected_triangles, draw_calls, h_min, h_max]
	_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))


func _setup_camera_and_light() -> void:
	var camera: Camera3D = $Camera
	camera.position = Vector3(95, 105, 135)
	camera.look_at(Vector3(0, 2, 0), Vector3.UP)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.light_energy = 1.1
	add_child(sun)


func _fail(message: String) -> void:
	print("FAIL: TERRAIN_CHUNK " + message)
	_label.text = "FAIL  TERRAIN CHUNK\n" + message
	_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
