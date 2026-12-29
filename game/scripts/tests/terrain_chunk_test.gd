extends Node3D
## Step 5.1.2: prototype one chunked heightfield in CI.
##
## Builds a single terrain chunk from a fixed, hand-written height grid (a ramp
## plus a pit - no DEM is involved, D-009 spike option (a)) the way the real
## builder will: the pure maths runs on a WorkerThreadPool task, the ArrayMesh
## and the MeshInstance3D are created here on the main thread when the task
## reports completion (the `road_mesh.gd` pattern, 4.4.1).
##
## Coordinate convention, same as the roads and buildings: east is +X, north is
## -Z, so a vertex is Vector3(east_m, height_m, -north_m). Heights come from
## height_at(), which is also what the assertions below re-evaluate, so the mesh
## and the expected surface cannot drift apart.
##
## Prints one PASS line with the vertex and triangle counts for the CI check-run
## annotation. Rendered by tools/shot.sh, so the same run also saves a picture.
##
## Deliberately not in this step: real terrain heights (5.3.3 puts them in the
## packs), stitching/LOD between chunks, and the production builder file
## game/world/terrain/terrain_mesh.gd (5.4.1) - this stays a test scene.

const CORNERS := 17          # 17 x 17 corner samples, 16 x 16 cells
const CHUNK_M := 256.0       # metres on a side; the pack tile is 128 m, so 2 x 2
const SPACING_M := CHUNK_M / float(CORNERS - 1)  # 16 m
const RAMP_M_PER_M := 0.02   # a 5.12 m rise from west edge to east edge
const PIT_DEPTH_M := 8.0
const PIT_RADIUS_M := 48.0
const PIT_EAST_M := 128.0
const PIT_NORTH_M := 128.0
const EXPECTED_VERTICES := CORNERS * CORNERS
const EXPECTED_TRIANGLES := 2 * (CORNERS - 1) * (CORNERS - 1)

var _task_id := -1
var _box: Dictionary = {}
var _done := false
var _main_thread_id := 0


func _ready() -> void:
	_main_thread_id = OS.get_thread_caller_id()
	_frame_the_chunk()
	_box = {"result": null}
	var heights := make_heights()
	_task_id = WorkerThreadPool.add_task(
		_build_entry.bind(heights, _box), false, "terrain_chunk_test:prototype")


## The height surface the prototype is testing: a plane ramp east to west plus
## a smooth round pit. Pure maths, no engine singletons.
static func height_at(east_m: float, north_m: float) -> float:
	var ramp := RAMP_M_PER_M * east_m
	var dx := east_m - PIT_EAST_M
	var dn := north_m - PIT_NORTH_M
	var dist := sqrt(dx * dx + dn * dn)
	var pit := 0.0
	if dist < PIT_RADIUS_M:
		var t := 1.0 - dist / PIT_RADIUS_M
		pit = -PIT_DEPTH_M * t * t
	return ramp + pit


## Corner heights, north row by north row, east along each row.
static func make_heights() -> PackedFloat32Array:
	var heights := PackedFloat32Array()
	heights.resize(EXPECTED_VERTICES)
	for row in CORNERS:
		for col in CORNERS:
			heights[row * CORNERS + col] = height_at(col * SPACING_M, row * SPACING_M)
	return heights


## Worker-thread entry point: fill the shared box with the arrays. Nothing here
## touches the scene tree.
func _build_entry(heights: PackedFloat32Array, box: Dictionary) -> void:
	var arrays := build_heightfield_arrays(heights)
	arrays["thread_id"] = OS.get_thread_caller_id()
	box["result"] = arrays


## Turn one chunk's corner heights into vertex/normal/index arrays. Pure maths;
## safe on a worker thread. Normals come from the height gradient, so no
## neighbour averaging is needed and a flat surface gives exactly Vector3.UP.
static func build_heightfield_arrays(heights: PackedFloat32Array) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	if heights.size() != EXPECTED_VERTICES:
		return {"vertices": vertices, "normals": normals, "indices": indices,
			"vertex_count": 0, "triangle_count": 0, "heights": heights}

	vertices.resize(EXPECTED_VERTICES)
	normals.resize(EXPECTED_VERTICES)
	for row in CORNERS:
		for col in CORNERS:
			var east := col * SPACING_M
			var north := row * SPACING_M
			var index := row * CORNERS + col
			vertices[index] = Vector3(east, heights[index], -north)
			# central differences, one-sided at the edges
			var east_lo := heights[row * CORNERS + maxi(col - 1, 0)]
			var east_hi := heights[row * CORNERS + mini(col + 1, CORNERS - 1)]
			var north_lo := heights[maxi(row - 1, 0) * CORNERS + col]
			var north_hi := heights[mini(row + 1, CORNERS - 1) * CORNERS + col]
			var col_span := float((mini(col + 1, CORNERS - 1) - maxi(col - 1, 0))) * SPACING_M
			var row_span := float((mini(row + 1, CORNERS - 1) - maxi(row - 1, 0))) * SPACING_M
			var dh_de := (east_hi - east_lo) / col_span
			var dh_dn := (north_hi - north_lo) / row_span
			normals[index] = Vector3(-dh_de, 1.0, dh_dn).normalized()

	for row in CORNERS - 1:
		for col in CORNERS - 1:
			var a := row * CORNERS + col
			var b := a + 1
			var c := a + CORNERS
			var d := c + 1
			# counter-clockwise seen from above, so the face points at +Y
			indices.append_array(PackedInt32Array([a, b, c, b, d, c]))

	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"vertex_count": vertices.size(),
		"triangle_count": indices.size() / 3,
		"heights": heights,
	}


## Main thread only: wrap the arrays in an ArrayMesh.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex_count", 0)) == 0:
		return mesh
	var surface := []
	surface.resize(Mesh.ARRAY_MAX)
	surface[Mesh.ARRAY_VERTEX] = arrays["vertices"]
	surface[Mesh.ARRAY_NORMAL] = arrays["normals"]
	surface[Mesh.ARRAY_INDEX] = arrays["indices"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface)
	return mesh


func _process(_delta: float) -> void:
	if _done or _task_id < 0:
		return
	if not WorkerThreadPool.is_task_completed(_task_id):
		return
	WorkerThreadPool.wait_for_task_completion(_task_id)
	_done = true
	_finish()


## Main thread: build the mesh, add it to the scene, then check what came back.
func _finish() -> void:
	var arrays: Dictionary = _box["result"]
	_box = {}
	var label: Label = $UI/Label
	var problems: Array = []
	var lines: Array = []

	var mesh := make_mesh(arrays)
	if mesh.get_surface_count() != 1:
		problems.append("expected 1 surface, mesh has %d" % mesh.get_surface_count())
	var chunk := MeshInstance3D.new()
	chunk.name = "TerrainChunk"
	chunk.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.42, 0.47, 0.36)
	material.roughness = 1.0
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	chunk.material_override = material
	add_child(chunk)

	var vertices: PackedVector3Array = arrays["vertices"]
	var normals: PackedVector3Array = arrays["normals"]
	var indices: PackedInt32Array = arrays["indices"]
	var heights: PackedFloat32Array = arrays["heights"]

	if vertices.size() != EXPECTED_VERTICES:
		problems.append("expected %d vertices, got %d" % [EXPECTED_VERTICES, vertices.size()])
	if indices.size() / 3 != EXPECTED_TRIANGLES:
		problems.append("expected %d triangles, got %d" % [EXPECTED_TRIANGLES, indices.size() / 3])

	var worker_id := int(arrays.get("thread_id", -1))
	if worker_id == _main_thread_id:
		problems.append("arrays were built on the main thread (id %d), not a worker" % worker_id)

	# the mesh must be the surface height_at() describes: no drift between the
	# grid the worker was handed and the corners the scene checks
	var worst := 0.0
	for row in CORNERS:
		for col in CORNERS:
			var expected := height_at(col * SPACING_M, row * SPACING_M)
			var vertex: Vector3 = vertices[row * CORNERS + col]
			worst = maxf(worst, absf(vertex.y - expected))
			if absf(vertex.x - col * SPACING_M) > 0.001 or absf(vertex.z + row * SPACING_M) > 0.001:
				problems.append("vertex %d is at %s, not east %d / north %d" %
					[row * CORNERS + col, str(vertex), col, row])
				break
	if worst > 0.0001:
		problems.append("height differs from height_at() by %.6f m" % worst)

	var bad_normals := 0
	for normal in normals:
		if absf(normal.length() - 1.0) > 0.001 or normal.y <= 0.0:
			bad_normals += 1
	if bad_normals != 0:
		problems.append("%d of %d normals are not unit-length and upward" % [bad_normals, normals.size()])

	var h_min := heights[0]
	var h_max := heights[0]
	var h_sum := 0.0
	for h in heights:
		h_min = minf(h_min, h)
		h_max = maxf(h_max, h)
		h_sum += h
	var h_mean := h_sum / float(heights.size())
	if h_max < 4.0:
		problems.append("the ramp end is only %.2f m high" % h_max)
	if h_min > -5.0:
		problems.append("the pit floor is only %.2f m low" % h_min)

	# the pit floor must be a local minimum, not a ridge
	var pit_index := int(PIT_NORTH_M / SPACING_M) * CORNERS + int(PIT_EAST_M / SPACING_M)
	var pit_height := heights[pit_index]
	for offset in [-1, 1, -CORNERS, CORNERS]:
		if heights[pit_index + offset] <= pit_height:
			problems.append("the pit floor is not lower than its neighbour at offset %d" % offset)

	# a flat patch must give flat normals: the ramp has a constant gradient, so
	# the corner normals away from the pit have to point the same way
	var flat_a: Vector3 = normals[0]
	var flat_b: Vector3 = normals[CORNERS - 1]
	if absf(flat_a.angle_to(flat_b)) > 0.001:
		problems.append("ramp corner normals disagree: %s vs %s" % [str(flat_a), str(flat_b)])

	lines.append("chunk %d x %d m, %d m spacing, %d corners" %
		[int(CHUNK_M), int(CHUNK_M), int(SPACING_M), CORNERS])
	lines.append("vertices %d, triangles %d" % [vertices.size(), indices.size() / 3])
	lines.append("heights min %.2f m max %.2f m mean %.2f m" % [h_min, h_max, h_mean])
	lines.append("thread worker %d (main %d)" % [worker_id, _main_thread_id])
	_report(label, problems, lines)


func _report(label: Label, problems: Array, lines: Array) -> void:
	var text := ""
	for line in lines:
		text += String(line) + "\n"
	if problems.is_empty():
		print("PASS: TERRAIN CHUNK %s" % "; ".join(PackedStringArray(lines)))
		label.text = "PASS  TERRAIN CHUNK\n" + text
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for problem in problems:
			joined += String(problem) + "\n"
		print("FAIL: TERRAIN CHUNK %s" % joined.strip_edges())
		label.text = "FAIL  TERRAIN CHUNK\n" + joined + "\n" + text
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)


## Camera and light, so the saved picture shows the chunk rather than an empty
## sky: high above the south-east corner, looking at the pit.
func _frame_the_chunk() -> void:
	var camera: Camera3D = $Camera
	camera.position = Vector3(CHUNK_M * 0.95, 190.0, CHUNK_M * 0.55)
	camera.look_at(Vector3(CHUNK_M * 0.5, 0.0, -CHUNK_M * 0.5), Vector3.UP)
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.light_energy = 1.1
	sun.rotation_degrees = Vector3(-55.0, -35.0, 0.0)
	add_child(sun)
