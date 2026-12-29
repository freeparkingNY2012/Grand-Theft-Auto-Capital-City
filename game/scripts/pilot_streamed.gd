extends Node3D
## PilotStreamed (step 4.4.1): stream the packs near the pilot centre with
## keep-near (4.2.1), build each pack's roads as grey ribbons on worker
## threads (road_mesh.gd), and add the meshes to the scene on the main
## thread as they finish.
##
## Coordinates: the camera sits at the pilot centre. FloatingOrigin moves
## its origin there, and road vertices are metres relative to the same
## origin, so the camera is at local [0, 0] looking at the packs around it.
## Packs come from out/packs/pilot/ (tools/pack/compile.py); on the synthetic
## set (D-016) most cells are empty, so only the packs holding the synthetic
## roads near the centre load geometry.

const Reader := preload("res://world/streaming/dcp1_reader.gd")
const PackIndex := preload("res://world/streaming/pack_index.gd")
const KeepNear := preload("res://world/streaming/keep_near.gd")
const FloatingOrigin := preload("res://world/streaming/floating_origin.gd")
const BuildingMesh := preload("res://world/buildings/building_mesh.gd")
const Terrain := preload("res://world/terrain/terrain_mesh.gd")
# Roads node ($Roads in the scene) carries world/roads/road_mesh.gd.

const PACKS_RELATIVE := "../out/packs/pilot"
const FRAMES_RELATIVE := "../reports/frames_sandbox.txt"

var _label: Label
var _expected := 0
var _finished := 0
var _total_roads := 0
var _total_vertices := 0
var _total_buildings := 0
var _building_packs := 0
var _frame_times_ms: Array = []
var _problems: Array = []
# Terrain (step 5.4.3): worker tasks keyed by task id, pack_id -> terrain data
# kept for centroid lifting of roads/buildings instances.
var _terrain_pending: Dictionary = {}
var _terrain_expected := 0
var _terrain_chunks := 0
var _pack_terrain: Dictionary = {}


func _ready() -> void:
	_label = $UI/Label
	_setup_camera_and_ground()

	var packs_dir := ProjectSettings.globalize_path("res://").path_join(PACKS_RELATIVE).simplify_path()
	var manifest: Dictionary = PackIndex.load_manifest(packs_dir.path_join("manifest.json"))
	if manifest.is_empty():
		_fail("manifest not readable at " + packs_dir.path_join("manifest.json"))
		return

	# Overall centre of the pilot grid, as the floating origin and camera point.
	var west := 0
	var south := 0
	var east := 0
	var north := 0
	var first := true
	for info in PackIndex.packs(manifest):
		var b: Array = info["bounds_mm"]
		if first:
			west = int(b[0]); south = int(b[1]); east = int(b[2]); north = int(b[3])
			first = false
		else:
			west = mini(west, int(b[0])); south = mini(south, int(b[1]))
			east = maxi(east, int(b[2])); north = maxi(north, int(b[3]))
	var centre_mm := [(west + east) / 2, (south + north) / 2]

	var origin := FloatingOrigin.new()
	origin.update(centre_mm)  # origin_mm now equals centre_mm
	_add_water(west, east, south, north)

	var streamer := KeepNear.new()
	var changes := streamer.update(centre_mm, manifest)
	if changes["load"].is_empty():
		_fail("keep-near loaded no packs at the pilot centre")
		return

	var bounds_by_pack: Dictionary = {}
	for info in PackIndex.packs(manifest):
		bounds_by_pack[String(info["id"])] = info["bounds_mm"]

	var roads_node = $Roads
	roads_node.build_finished.connect(_on_roads_finished)
	for pack_id in changes["load"]:
		var pack: Dictionary = Reader.read_pack(packs_dir.path_join(String(pack_id) + ".dcp"))
		if pack.is_empty():
			_problems.append("pack %s did not read" % String(pack_id))
			continue
		var terrain_records: Array = pack.get("terrain", [])
		if not terrain_records.is_empty():
			_queue_terrain(String(pack_id), terrain_records[0], origin.origin_mm, bounds_by_pack.get(String(pack_id), []))
		else:
			print("terrain: pack %s has no terrain record, skipped" % String(pack_id))
		var records: Array = pack.get("road", [])
		# Buildings (step 4.4.2): extrude this pack's footprints on the main
		# thread (the packs near the centre are tiny on the synthetic set) and
		# add them to the scene before the road workers finish.
		var building_records: Array = pack.get("building", [])
		if not building_records.is_empty():
			var arrays := BuildingMesh.build_arrays(building_records, origin.origin_mm)
			var instance := MeshInstance3D.new()
			instance.name = "Buildings_" + String(pack_id)
			instance.mesh = BuildingMesh.make_mesh(arrays)
			instance.material_override = BuildingMesh.make_material()
			instance.position.y = _lift_m(String(pack_id))
			add_child(instance)
			_total_buildings += building_records.size()
			_building_packs += 1
		if records.is_empty():
			continue
		_expected += 1
		roads_node.request_roads(String(pack_id), records, origin.origin_mm)

	if _total_buildings > 0:
		print("PASS: BUILDINGS packs=%d buildings=%d" % [_building_packs, _total_buildings])
	else:
		_problems.append("no loaded pack near the centre has buildings")

	if _expected == 0:
		_fail("no loaded pack near the centre has roads (synthetic set: roads sit in %s)" % str(changes["load"]))
		return
	_label.text = "building %d pack(s) of roads..." % _expected


func _on_roads_finished(pack_id: String, _mesh_instance: MeshInstance3D, stats: Dictionary) -> void:
	if _mesh_instance != null:
		_mesh_instance.position.y = _lift_m(pack_id)
	_finished += 1
	_total_roads += int(stats.get("road_count", 0))
	_total_vertices += int(stats.get("vertex_count", 0))
	print("roads built: %s roads=%d vertices=%d" % [pack_id, int(stats.get("road_count", 0)), int(stats.get("vertex_count", 0))])
	if _finished < _expected:
		return
	if not _problems.is_empty() or _total_roads == 0 or _total_vertices == 0:
		_fail("finished with problems=%s roads=%d vertices=%d" % [str(_problems), _total_roads, _total_vertices])
		return
	print("PASS: ROADS packs=%d roads=%d vertices=%d terrain_chunks=%d" % [_expected, _total_roads, _total_vertices, _terrain_expected])
	_label.text = "PASS  ROADS\npacks built: %d\nroads: %d\nvertices: %d" % [_expected, _total_roads, _total_vertices]
	_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))


## Queue one pack's terrain chunk on a worker thread (road_mesh box pattern).
## Heights are the DCP1 terrain record's h_mm (9x9 corners, D-043); the grid
## side is derived from the count. bounds_mm is the manifest's enclosing UTM
## rectangle, so cell size and offset are approximate to a few metres (5.3.3
## packs carry exact bounds_wgs84; the v1 lift tolerates the slack).
func _queue_terrain(pack_id: String, record: Dictionary, origin_mm: Array, bounds_mm: Array) -> void:
	var heights := PackedInt32Array()
	for v in record.get("h_mm", []):
		heights.append(int(v))
	var side := int(sqrt(float(heights.size())))
	if side < 2 or side * side != heights.size() or bounds_mm.size() < 4:
		print("terrain: pack %s heights unusable (n=%d), skipped" % [pack_id, heights.size()])
		return
	var width_m := (float(int(bounds_mm[2])) - float(int(bounds_mm[0]))) / 1000.0
	var cell_m := width_m / float(side - 1)
	var offset_m := Vector3(
		(float(int(bounds_mm[0])) - float(int(origin_mm[0]))) / 1000.0,
		0.0,
		-(float(int(bounds_mm[1])) - float(int(origin_mm[1]))) / 1000.0)
	_pack_terrain[pack_id] = {"heights": heights, "side": side, "cell_m": cell_m, "bounds_mm": bounds_mm}
	var box: Dictionary = {"result": null}
	var task_id := WorkerThreadPool.add_task(
		Callable(Terrain, "_build_entry").bind(heights, side, side, cell_m, offset_m, box),
		false, "terrain_mesh:" + pack_id)
	_terrain_pending[task_id] = {"pack_id": pack_id, "box": box}
	_terrain_expected += 1


func _poll_terrain() -> void:
	if _terrain_pending.is_empty():
		return
	for task_id in _terrain_pending.keys():
		if not WorkerThreadPool.is_task_completed(task_id):
			continue
		var info: Dictionary = _terrain_pending[task_id]
		_terrain_pending.erase(task_id)
		var result: Variant = info["box"].get("result")
		if typeof(result) != TYPE_DICTIONARY or result.is_empty():
			print("terrain: pack %s built nothing (empty heights)" % String(info["pack_id"]))
			continue
		var mesh := ArrayMesh.new()
		var packed: Array = []
		packed.resize(Mesh.ARRAY_MAX)
		packed[Mesh.ARRAY_VERTEX] = result["vertices"]
		packed[Mesh.ARRAY_NORMAL] = result["normals"]
		packed[Mesh.ARRAY_COLOR] = result["colors"]
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, packed)
		var instance := MeshInstance3D.new()
		instance.name = "Terrain_" + String(info["pack_id"])
		instance.mesh = mesh
		instance.material_override = Terrain.make_terrain_material()
		add_child(instance)
		_terrain_chunks += 1
		if _terrain_chunks == _terrain_expected and _terrain_expected > 0:
			print("PASS: TERRAIN chunks=%d" % _terrain_chunks)


## Centroid terrain height (m) for one pack, 0 when it has no terrain data.
func _lift_m(pack_id: String) -> float:
	var data: Dictionary = _pack_terrain.get(pack_id, {})
	if data.is_empty():
		return 0.0
	var b: Array = data["bounds_mm"]
	var width_m := (float(int(b[2])) - float(int(b[0]))) / 1000.0
	var depth_m := (float(int(b[3])) - float(int(b[1]))) / 1000.0
	var side: int = int(data["side"])
	var mm := Terrain.sample_height_mm(data["heights"], side, side, float(data["cell_m"]), width_m * 0.5, depth_m * 0.5)
	return mm / 1000.0


## Sea-level water surface (step 5.4.4): one flat plane at y=0 (DEM sea
## level) sized to the whole pack grid extent, semi-transparent blue, so
## ground below sea level reads as the Potomac / Tidal Basin / harbour.
## OSM water polygons are deliberately deferred (step text); this is the
## level plane only. Centred on the floating origin (the grid centre).
func _add_water(west: int, east: int, south: int, north: int) -> void:
	var water := MeshInstance3D.new()
	water.name = "Water"
	var plane := PlaneMesh.new()
	plane.size = Vector2(float(east - west) / 1000.0, float(north - south) / 1000.0)
	water.mesh = plane
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(0.15, 0.35, 0.60, 0.55)
	mat.roughness = 0.25
	water.material_override = mat
	add_child(water)
	print("water: sea-level plane at y=0 size %.0f x %.0f m" % [plane.size.x, plane.size.y])


func _setup_camera_and_ground() -> void:
	var camera: Camera3D = $Camera
	camera.position = Vector3(0, 750, 700)
	camera.look_at(Vector3(0, 0, -200), Vector3.UP)

	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(2400, 2000)
	# Backdrop only: terrain (5.4.3) and water (5.4.4) sit at/above y=0, so
	# park the placeholder plane below them to avoid z-fighting at sea level.
	ground.position.y = -1.0
	ground.mesh = plane
	var mat := StandardMaterial3D.new()
	# Dark, so grey ribbons and pale buildings stand out: 0.3/0.35/0.28 is the
	# same brightness as a 0.32 road, and the first looked-at render was an
	# empty plane because of it.
	mat.albedo_color = Color(0.16, 0.20, 0.16)
	mat.roughness = 0.95
	ground.material_override = mat
	add_child(ground)


## Step 4.5.1: record every frame delta so the CI frame check can read the
## worst frame out of reports/frames_sandbox.txt.
func _process(delta: float) -> void:
	_poll_terrain()
	_frame_times_ms.append(delta * 1000.0)
	var path := ProjectSettings.globalize_path("res://").path_join(FRAMES_RELATIVE).simplify_path()
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return
	file.store_line("# PilotStreamed frame times, ms (step 4.5.1, rough sandbox check)")
	file.store_line("# frames: %d" % _frame_times_ms.size())
	for ms in _frame_times_ms:
		file.store_line("%.3f" % float(ms))
	file.close()


func _fail(message: String) -> void:
	_problems.append(message)
	print("FAIL: ROADS " + message)
	_label.text = "FAIL  ROADS\n" + message
	_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
