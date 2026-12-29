extends Node3D
## Steps 5.1.6 + 5.3.2: build heightfield chunks and print PASS with counts.
##
## Phase 1 (5.1.6): a fixed synthetic grid (eastward ramp + pit, no DEM)
## built on a WorkerThreadPool task -> "PASS: TERRAIN CHUNK".
## Phase 2 (5.3.2): the synthetic DTM1 fixture tile from
## tools/make_test_terrain.py (33x33, source PROC) is read by
## terrain_mesh.gd's read_dtm(), rebuilt on a worker task, and checked
## against the header arithmetic -> "PASS: TERRAIN TILES".
## Rendered by tools/shot.sh so the result is also a picture.
##
## Phase 1 grid: 17 x 17 samples at 16 m spacing (a 256 m chunk).
## Heights: ramp 0.05 m per metre eastward (0 to 12.8 m), minus a pit of
## 8 m depth centred 192 m east / 128 m north with a 32 m falloff.

const TerrainMesh := preload("res://world/terrain/terrain_mesh.gd")

const ROWS := 17
const COLS := 17
const SPACING_M := 16.0
const EXPECTED_VERTICES := ROWS * COLS
const EXPECTED_TRIANGLES := (ROWS - 1) * (COLS - 1) * 2
const FIXTURE_RELATIVE := "../out/terrain/test/T_0_0.dtm"  # res:// is game/; out/ is repo-root
const FIXTURE_COLUMNS := 33
const FIXTURE_ROWS := 33

var _label: Label
var _holder := {"result": {}}
var _task := -1
var _stage := 0
var _reported := false

# Godot 4.4 has no WorkerThreadPool.get_task_result(), so results go into
# the shared holder dictionary (the road_mesh.gd / dcp1 pattern).
var _tile_holder := {"result": {}}
var _tile_task := -1
var _tile_done := false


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


## Worker thread: pure arrays only.
func _build_chunk(holder: Dictionary) -> void:
	holder["result"] = TerrainMesh.build_arrays(synthetic_heights(), SPACING_M)


## Worker thread, phase 2: DTM1 tile dictionary -> chunk-local arrays.
func _build_tile_chunk(holder: Dictionary) -> void:
	holder["result"] = TerrainMesh.build_arrays_from_dtm(holder["tile"])


func _process(_delta: float) -> void:
	if _stage == 0:
		_poll_synthetic()
	elif _stage == 1:
		_poll_tile()


func _poll_synthetic() -> void:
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

	if not problems.is_empty():
		_fail("TERRAIN CHUNK", problems)
		return

	var instance := MeshInstance3D.new()
	instance.name = "TerrainChunk"
	instance.mesh = mesh
	instance.material_override = TerrainMesh.make_material()
	add_child(instance)
	print("PASS: TERRAIN CHUNK vertices=%d triangles=%d spacing_m=%d" % [vertices, triangles, int(SPACING_M)])
	_label.text = "PASS  TERRAIN CHUNK\nvertices: %d\ntriangles: %d\n (synthetic ramp + pit, no DEM)" % [vertices, triangles]
	_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))

	_start_tile_phase()


## Phase 2: read the DTM1 fixture on the main thread (small file, the
## reader_test pattern), then build its arrays on a worker task.
func _start_tile_phase() -> void:
	_stage = 1
	var fixture_path := ProjectSettings.globalize_path("res://").path_join(FIXTURE_RELATIVE).simplify_path()
	var tile: Dictionary = TerrainMesh.read_dtm(fixture_path)
	if tile.is_empty():
		_fail("TERRAIN TILES", ["read_dtm returned nothing for " + fixture_path + " (run tools/make_test_terrain.py first)"])
		return
	_tile_holder["tile"] = tile
	_tile_task = WorkerThreadPool.add_task(_build_tile_chunk.bind(_tile_holder))


func _poll_tile() -> void:
	if _tile_done or _tile_task < 0:
		return
	if not WorkerThreadPool.is_task_completed(_tile_task):
		return
	_tile_done = true
	var arrays: Dictionary = _tile_holder.get("result", {})
	var header: Dictionary = _tile_holder.get("tile", {}).get("header", {})
	var problems: Array = []
	var vertices := int(arrays.get("vertex", PackedVector3Array()).size())
	var triangles := int(arrays.get("index", PackedInt32Array()).size()) / 3
	if int(header.get("columns", 0)) != FIXTURE_COLUMNS or int(header.get("rows", 0)) != FIXTURE_ROWS:
		problems.append("fixture header %dx%d, expected %dx%d" % [int(header.get("columns", 0)), int(header.get("rows", 0)), FIXTURE_COLUMNS, FIXTURE_ROWS])
	if str(header.get("tile_id", "")) != "T_0_0" or str(header.get("source", "")) != "PROC":
		problems.append("fixture identity tile_id=%s source=%s, expected T_0_0/PROC" % [str(header.get("tile_id", "")), str(header.get("source", ""))])
	if float(header.get("post_m", 0.0)) <= 0.0:
		problems.append("post_m %s not positive" % str(header.get("post_m", "?")))
	if vertices != FIXTURE_COLUMNS * FIXTURE_ROWS:
		problems.append("vertices %d, header says %d" % [vertices, FIXTURE_COLUMNS * FIXTURE_ROWS])
	var expected_triangles := (FIXTURE_COLUMNS - 1) * (FIXTURE_ROWS - 1) * 2
	if triangles != expected_triangles:
		problems.append("triangles %d, header says %d" % [triangles, expected_triangles])

	var mesh := TerrainMesh.make_mesh(arrays)
	if mesh.get_surface_count() != 1:
		problems.append("mesh surfaces %d, expected 1" % mesh.get_surface_count())

	if not problems.is_empty():
		_fail("TERRAIN TILES", problems)
		return

	var instance := MeshInstance3D.new()
	instance.name = "TerrainTile"
	instance.mesh = mesh
	instance.material_override = TerrainMesh.make_material()
	instance.position = Vector3(-260.0, 0.0, 260.0)
	add_child(instance)
	print("PASS: TERRAIN TILES tile=%s vertices=%d triangles=%d post_m=%.3f" % [str(header.get("tile_id", "?")), vertices, triangles, float(header.get("post_m", 0.0))])
	_label.text += "\nPASS  TERRAIN TILES (DTM1 fixture)"
	_stage = 2


func _fail(what: String, problems: Array) -> void:
	var joined := ""
	for problem in problems:
		joined += String(problem) + "\n"
	print("FAIL: " + what + " " + joined.strip_edges())
	_label.text = "FAIL  " + what + "\n" + joined
	_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
