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

var _label: Label
var _expected := 0
var _finished := 0
var _total_roads := 0
var _total_vertices := 0
var _total_buildings := 0
var _building_packs := 0
var _frame_times_ms: Array = []
var _problems: Array = []
var _water_plane: MeshInstance3D
const WATER_RELATIVE := "../data/clean/water.geojson"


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


## Sea-level water surface (step 5.4.1): one flat plane at y=0 (sea level)
## sized to the whole pack grid extent, semi-transparent blue, so ground
## below sea level reads as the Potomac / Tidal Basin / harbour. OSM water
## polygons are deliberately deferred to 5.4.2/5.4.3 (step text); this is
## the level plane only. Centred on the floating origin (the grid centre).
func _add_water(west: int, east: int, south: int, north: int) -> void:
	var water := MeshInstance3D.new()
	_water_plane = water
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
	print("PASS: SEA LEVEL water plane y=0 size %.0f x %.0f m" % [plane.size.x, plane.size.y])


## Water polygons (step 5.4.3): draw extract_water.py features over the
## sea-level plane, replacing it where polygons exist. The file is
## data/clean/water.geojson (runner extraction of the real pilot, or the
## synthetic fixture from tools/synthetic/clean_geojson.py in CI). Absent
## or empty -> the 5.4.1 plane stands alone and no PASS: WATER is printed.
func _add_water_polygons(origin_mm: Array) -> void:
	var path := ProjectSettings.globalize_path("res://").path_join(WATER_RELATIVE).simplify_path()
	if not FileAccess.file_exists(path):
		print("water: no %s, sea-level plane only" % WATER_RELATIVE)
		return
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		print("water: cannot open %s, sea-level plane only" % path)
		return
	var parsed: Variant = JSON.parse_string(file.get_as_text())
	file.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		print("water: %s is not a JSON object, sea-level plane only" % path)
		return
	var features: Array = parsed.get("features", [])
	var arrays := WaterMesh.build_arrays(features, origin_mm)
	if arrays.is_empty():
		print("water: %d features built nothing, sea-level plane only" % features.size())
		return
	var instance := MeshInstance3D.new()
	instance.name = "WaterPolygons"
	instance.mesh = WaterMesh.make_mesh(arrays)
	instance.material_override = WaterMesh.make_material()
	add_child(instance)
	if _water_plane != null:
		_water_plane.visible = false
	print("PASS: WATER polygons=%d triangles=%d" % [features.size(), int(arrays["triangles"])])


func _setup_camera_and_ground() -> void:
	var camera: Camera3D = $Camera
	camera.position = Vector3(0, 750, 700)
	camera.look_at(Vector3(0, 0, -200), Vector3.UP)

	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(2400, 2000)
	ground.mesh = plane
	# Backdrop only: the sea-level water plane (5.4.1) sits at y=0, so park
	# this placeholder below it to avoid z-fighting at sea level.
	ground.position.y = -1.0
	var mat := StandardMaterial3D.new()
	# Dark, so grey ribbons and pale buildings stand out: 0.3/0.35/0.28 is the
	# same brightness as a 0.32 road, and the first looked-at render was an
	# empty plane because of it.
	mat.albedo_color = Color(0.16, 0.20, 0.16)
	mat.roughness = 0.95
	ground.material_override = mat
	add_child(ground)


## Step 5.4.1: a flat, semi-transparent sea-level (0 m) water plane over the
## loaded pilot packs, so the low ground (Potomac, Tidal Basin, harbour) reads
## as water. The bounds are the union of the pack bounds in EPSG:32618 mm;
## x = east, z = -north, as in road_mesh.gd. The plane sits 2 cm above 0 m so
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
