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
const Heightfield := preload("res://world/terrain/heightfield.gd")
# Roads node ($Roads in the scene) carries world/roads/road_mesh.gd.

const PACKS_RELATIVE := "../out/packs/pilot"
const TERRAIN_RELATIVE := "../out/terrain/pilot"
const FRAMES_RELATIVE := "../reports/frames_sandbox.txt"

var _label: Label
var _expected := 0
var _finished := 0
var _total_roads := 0
var _total_vertices := 0
var _total_buildings := 0
var _building_packs := 0
var _origin_mm: Array = [0, 0]
var _frame_times_ms: Array = []
var _problems: Array = []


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
	_add_water_plane((east - west) / 1000.0, (north - south) / 1000.0)

	var origin := FloatingOrigin.new()
	origin.update(centre_mm)  # origin_mm now equals centre_mm
	_origin_mm = origin.origin_mm

	var streamer := KeepNear.new()
	var changes := streamer.update(centre_mm, manifest)
	if changes["load"].is_empty():
		_fail("keep-near loaded no packs at the pilot centre")
		return

	var roads_node = $Roads
	roads_node.build_finished.connect(_on_roads_finished)
	for pack_id in changes["load"]:
		var pack: Dictionary = Reader.read_pack(packs_dir.path_join(String(pack_id) + ".dcp"))
		if pack.is_empty():
			_problems.append("pack %s did not read" % String(pack_id))
			continue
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
	_finished += 1
	_total_roads += int(stats.get("road_count", 0))
	_total_vertices += int(stats.get("vertex_count", 0))
	print("roads built: %s roads=%d vertices=%d" % [pack_id, int(stats.get("road_count", 0)), int(stats.get("vertex_count", 0))])
	if _finished < _expected:
		return
	if not _problems.is_empty() or _total_roads == 0 or _total_vertices == 0:
		_fail("finished with problems=%s roads=%d vertices=%d" % [str(_problems), _total_roads, _total_vertices])
		return
	print("PASS: ROADS packs=%d roads=%d vertices=%d" % [_expected, _total_roads, _total_vertices])
	_label.text = "PASS  ROADS\npacks built: %d\nroads: %d\nvertices: %d" % [_expected, _total_roads, _total_vertices]
	_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	_load_terrain()


func _setup_camera_and_ground() -> void:
	var camera: Camera3D = $Camera
	camera.position = Vector3(0, 750, 700)
	camera.look_at(Vector3(0, 0, -200), Vector3.UP)

	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(2400, 2000)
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


## Step 5.3.4: load the DTM1 tiles beside the camera (out/terrain/pilot/,
## compiled by tools/terrain/compile.py on the runner, step 5.3.1) and put
## one heightfield mesh per tile under the packs. Placement: build_arrays
## centres each chunk on its origin, so the instance sits at the tile
## centre (bounds_mm) minus the floating origin, north as -Z. The flat
## ground plane from _setup_camera_and_ground stays as the fallback where
## no tile covers. Road ribbons are still built flat at y=0 (no draping
## onto terrain heights yet); tile heights are absolute metres.
## No tiles at all is a NOTE, not a failure (preview captures on a clean
## checkout have the plane only); a tile that fails to read or build fails
## loudly as FAIL: TERRAIN.
func _load_terrain() -> void:
	var terrain_dir := ProjectSettings.globalize_path("res://").path_join(TERRAIN_RELATIVE).simplify_path()
	var names: Array = []
	var dir := DirAccess.open(terrain_dir)
	if dir != null:
		dir.list_dir_begin()
		var entry := dir.get_next()
		while entry != "":
			if entry.ends_with(".dtm"):
				names.append(entry)
			entry = dir.get_next()
		dir.list_dir_end()
	names.sort()
	if names.is_empty():
		print("terrain: no DTM1 tiles in %s (flat ground plane only)" % terrain_dir)
		return
	var builder = Heightfield.new()
	var tiles := 0
	var vertices_total := 0
	var triangles_total := 0
	for name in names:
		var tile: Dictionary = Heightfield.read_dtm(terrain_dir.path_join(String(name)))
		if tile.is_empty():
			_fail_terrain("tile %s did not read" % String(name))
			return
		var box: Dictionary = {"result": null}
		var task_id := builder.request_tile(tile, box)
		if task_id < 0:
			_fail_terrain("WorkerThreadPool refused tile %s" % String(name))
			return
		WorkerThreadPool.wait_for_task_completion(task_id)
		var arrays: Dictionary = box.get("result", {})
		if int(arrays.get("vertex_count", 0)) == 0:
			_fail_terrain("tile %s built no geometry" % String(name))
			return
		var header: Dictionary = tile.get("header", {})
		var bounds_mm: Dictionary = header.get("bounds_mm", {})
		var centre_x_m := (float(bounds_mm.get("west", 0)) + float(bounds_mm.get("east", 0))) * 0.5 / 1000.0
		var centre_y_m := (float(bounds_mm.get("south", 0)) + float(bounds_mm.get("north", 0))) * 0.5 / 1000.0
		var instance := MeshInstance3D.new()
		instance.name = "Terrain_" + str(header.get("tile_id", String(name).trim_suffix(".dtm")))
		instance.mesh = Heightfield.make_mesh(arrays)
		instance.material_override = Heightfield.make_material()
		instance.position = Vector3(centre_x_m - float(_origin_mm[0]) / 1000.0, 0.0,
				-(centre_y_m - float(_origin_mm[1]) / 1000.0))
		add_child(instance)
		tiles += 1
		vertices_total += int(arrays.get("vertex_count", 0))
		triangles_total += int(arrays.get("triangle_count", 0))
	print("PASS: TERRAIN tiles=%d vertices=%d triangles=%d" % [tiles, vertices_total, triangles_total])
	_label.text += "\nPASS  TERRAIN\ntiles: %d" % tiles


func _fail_terrain(message: String) -> void:
	_problems.append(message)
	print("FAIL: TERRAIN " + message)
	_label.text = "FAIL  TERRAIN\n" + message
	_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)


## Step 5.4.1: flat semi-transparent water at sea level (y=0, drawn 0.05 m
## above the flat ground plane to avoid z-fighting it), sized to the whole
## manifest extent and centred on the floating origin. Where terrain tiles
## rise above it the ground wins; where a tile dips below (or no tile
## covers), water shows. OSM water polygons are drawn in step 5.4.3
## (extraction landed in 5.4.2); this plane is the placeholder that marks
## sea level until then.
func _add_water_plane(width_m: float, height_m: float) -> void:
	var water := MeshInstance3D.new()
	water.name = "WaterPlane"
	var plane := PlaneMesh.new()
	plane.size = Vector2(width_m, height_m)
	water.mesh = plane
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.10, 0.30, 0.60, 0.75)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.4
	water.material_override = mat
	water.position = Vector3(0.0, 0.05, 0.0)
	add_child(water)
	print("water: sea-level plane %.0fx%.0f m at y=0.05 (step 5.4.1; polygons in 5.4.3)" % [width_m, height_m])
