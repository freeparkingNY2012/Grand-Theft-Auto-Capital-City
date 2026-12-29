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
const WaterMesh := preload("res://world/water/water_mesh.gd")
# Roads node ($Roads in the scene) carries world/roads/road_mesh.gd.

const PACKS_RELATIVE := "../out/packs/pilot"
const FRAMES_RELATIVE := "../reports/frames_sandbox.txt"
const WATER_RELATIVE := "../data/clean/water.geojson"  # step 5.4.2 runner output

var _label: Label
var _expected := 0
var _finished := 0
var _total_roads := 0
var _total_vertices := 0
var _total_buildings := 0
var _building_packs := 0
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

	# 5.4.1: a flat, semi-transparent water surface at 0 m (sea level), sized
	# to the loaded packs' extent, so the Potomac, Tidal Basin and harbour show
	# where the ground falls below the water. OSM water polygons are
	# deliberately deferred to 5.4.2; this is the flat plane only.
	_add_water_plane(float(east - west) / 1000.0, float(north - south) / 1000.0)

	var origin := FloatingOrigin.new()
	origin.update(centre_mm)  # origin_mm now equals centre_mm

	# 5.4.3: draw the water from the 5.4.2 polygons on top of the 5.4.1 plane.
	# The polygons replace the flat plane where they exist; the plane stays as
	# the fallback elsewhere. water.geojson is a runner output (5.4.2), so when
	# it is absent the polygons are skipped without failing the scene.
	_add_water_polygons(origin.origin_mm)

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


## 5.4.1: a flat, semi-transparent water surface at y = 0 m (sea level), sized
## to the loaded packs' extent (width_m east-west, depth_m north-south). The
## floating origin sits at the packs' centre, so centering the plane on the
## local origin covers the pack footprint. Heights in this scene are metres
## above NAVD88, so y = 0 is sea level and the plane shows where the ground
## falls below it. OSM water polygons replace the plane where they exist (5.4.3).
func _add_water_plane(width_m: float, depth_m: float) -> void:
	var water := MeshInstance3D.new()
	water.name = "WaterPlane"
	var plane := PlaneMesh.new()
	plane.size = Vector2(width_m, depth_m)
	water.mesh = plane
	water.position.y = 0.0
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.15, 0.38, 0.55, 0.55)
	mat.roughness = 0.2
	mat.metalness = 0.0
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	water.material_override = mat
	add_child(water)
	print("water plane: %.0f m x %.0f m at y=0 (sea level, 5.4.1)" % [width_m, depth_m])


## 5.4.3: load the 5.4.2 water polygons and add their mesh over the 5.4.1
## plane. The polygons are drawn at y = 0 (sea level, the height the data
## gives); where a polygon exists it replaces the flat plane. water.geojson is
## a runner output, so a missing file is skipped (with a note) rather than a
## failure - the scene still builds its roads and buildings.
func _add_water_polygons(origin_mm: Array) -> void:
	var path := ProjectSettings.globalize_path("res://").path_join(WATER_RELATIVE).simplify_path()
	if not FileAccess.file_exists(path):
		print("water: no %s this run (5.4.2 runner output); flat plane only (5.4.1)" % WATER_RELATIVE)
		return
	var instance := WaterMesh.build_mesh(path, origin_mm)
	if instance == null:
		return
	add_child(instance)
	print("PASS: WATER polygons drawn from %s (5.4.3)" % WATER_RELATIVE)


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
