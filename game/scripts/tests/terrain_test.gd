extends Node3D
## Step 5.1.6 prototype: one chunked heightfield mesh built from a fixed
## synthetic height grid (a ramp with a pit in the middle), on a
## WorkerThreadPool task; mesh assembly happens here on the main thread.
##
## The grid matches one DTM1 tile's worth of samples: 33 x 33 posts at 16 m
## spacing (docs/tech/TERRAIN.md). No DEM yet. Heights are metres, Y is up,
## X is east, Z is south (row index), centred on the origin.
##
## Prints "PASS: terrain chunk ..." with its vertex and triangle counts.

const GRID := 33
const POST_M := 16.0
const PIT_RADIUS_CELLS_SQ := 25.0   # 5 cells
const PIT_DEPTH_M := 12.0

# --- pure maths, worker-thread safe (no scene nodes, no engine singletons) ---

static func build_samples() -> PackedFloat32Array:
	var samples := PackedFloat32Array()
	samples.resize(GRID * GRID)
	for row in range(GRID):
		for col in range(GRID):
			var h := float(col) * 0.8 - float(row) * 0.4   # the ramp
			var dx := float(col - 16)
			var dy := float(row - 16)
			if dx * dx + dy * dy < PIT_RADIUS_CELLS_SQ:
				h -= PIT_DEPTH_M                             # the pit
			samples[row * GRID + col] = h
	return samples

static func build_arrays(samples: PackedFloat32Array) -> Dictionary:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	var half := (float(GRID) - 1.0) * POST_M * 0.5
	for row in range(GRID):
		for col in range(GRID):
			var h := samples[row * GRID + col]
			verts.append(Vector3(float(col) * POST_M - half, h, float(row) * POST_M - half))
			normals.append(Vector3.UP)  # placeholder, set from the gradient below
			colors.append(_band_color(h))
	for row in range(GRID - 1):
		for col in range(GRID - 1):
			var a := row * GRID + col
			var b := a + 1
			var c := a + GRID
			var d := c + 1
			# (a, c, b) and (b, c, d) face +Y
			indices.append_array(PackedInt32Array([a, c, b, b, c, d]))
	# smooth normals from the height gradient (central differences, clamped edges)
	for row in range(GRID):
		for col in range(GRID):
			var hl := samples[row * GRID + max(col - 1, 0)]
			var hr := samples[row * GRID + min(col + 1, GRID - 1)]
			var ht := samples[max(row - 1, 0) * GRID + col]
			var hb := samples[min(row + 1, GRID - 1) * GRID + col]
			var dhdx := (hr - hl) / (float(min(col + 1, GRID - 1) - max(col - 1, 0)) * POST_M)
			var dhdz := (hb - ht) / (float(min(row + 1, GRID - 1) - max(row - 1, 0)) * POST_M)
			normals[row * GRID + col] = Vector3(-dhdx, 1.0, -dhdz).normalized()
	return {"vertex": verts, "normal": normals, "color": colors, "index": indices}

static func _band_color(h: float) -> Color:
	if h < -2.0:
		return Color(0.36, 0.30, 0.42)   # the pit — shadowed low ground
	if h < 9.0:
		return Color(0.30, 0.48, 0.25)   # lowland green
	if h < 18.0:
		return Color(0.42, 0.38, 0.30)   # urban grey-brown
	return Color(0.62, 0.60, 0.58)      # rock-ish high ground

static func _build_entry(samples: PackedFloat32Array, box: Dictionary) -> void:
	box["result"] = build_arrays(samples)

static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex", PackedVector3Array()).size()) == 0:
		return mesh
	var packed: Array = []
	packed.resize(Mesh.ARRAY_MAX)
	packed[Mesh.ARRAY_VERTEX] = arrays["vertex"]
	packed[Mesh.ARRAY_NORMAL] = arrays["normal"]
	packed[Mesh.ARRAY_COLOR] = arrays["color"]
	packed[Mesh.ARRAY_INDEX] = arrays["index"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, packed)
	return mesh

# --- main thread ---

func _ready() -> void:
	var label: Label = $UI/Label
	var samples := build_samples()
	var box: Dictionary = {"result": null}
	var task := _build_entry.bind(samples, box)
	var task_id := WorkerThreadPool.add_task(task, false, "terrain_test:synthetic_ramp_pit")
	WorkerThreadPool.wait_for_task_completion(task_id)
	var arrays: Dictionary = box["result"]
	var mesh_instance := MeshInstance3D.new()
	mesh_instance.name = "TerrainChunk"
	mesh_instance.mesh = make_mesh(arrays)
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.roughness = 0.95
	mesh_instance.material_override = material
	add_child(mesh_instance)

	var verts := int(arrays["vertex"].size())
	var tris := int(arrays["index"].size()) / 3
	var camera: Camera3D = $Camera3D
	camera.look_at(Vector3(0.0, 0.0, 0.0), Vector3.UP)

	if verts == GRID * GRID and tris == (GRID - 1) * (GRID - 1) * 2:
		var msg := "PASS: terrain chunk verts=%d tris=%d grid=%dx%d post_m=%.0f"
		print(msg % [verts, tris, GRID, GRID, POST_M])
		label.text = "PASS\nterrain chunk\nverts = %d\ntris = %d\n33x33 posts @ 16 m" % [verts, tris]
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var want_tris := (GRID - 1) * (GRID - 1) * 2
		var msg := "FAIL: terrain chunk verts=%d tris=%d (expected verts=%d tris=%d)"
		print(msg % [verts, tris, GRID * GRID, want_tris])
		label.text = "FAIL\nverts = %d\ntris = %d" % [verts, tris]
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)
