extends Node3D
## PilotStreamed (step 4.4.1, extended for 4.4.2): stream the packs near the pilot centre
## with keep-near (4.2.1), build each pack's roads as grey ribbons on worker
## threads (road_mesh.gd) and each pack's buildings as flat prisms
## (building_mesh.gd), and add the meshes to the scene on the main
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
# Roads node ($Roads in the scene) carries world/roads/road_mesh.gd.

const PACKS_RELATIVE := "../out/packs/pilot"

var _label: Label
var _expected := 0
var _finished := 0
var _total_roads := 0
var _total_vertices := 0
var _expected_buildings := 0
var _finished_buildings := 0
var _total_buildings := 0
var _total_building_vertices := 0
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

	var origin := FloatingOrigin.new()
	origin.update(centre_mm)  # origin_mm now equals centre_mm

	var streamer := KeepNear.new()
	var changes := streamer.update(centre_mm, manifest)
	if changes["load"].is_empty():
		_fail("keep-near loaded no packs at the pilot centre")
		return

	var roads_node = $Roads
	var buildings_node = $Buildings
	roads_node.build_finished.connect(_on_roads_finished)
	buildings_node.build_finished.connect(_on_buildings_finished)
	for pack_id in changes["load"]:
		var pack: Dictionary = Reader.read_pack(packs_dir.path_join(String(pack_id) + ".dcp"))
		if pack.is_empty():
			_problems.append("pack %s did not read" % String(pack_id))
			continue
		var road_records: Array = pack.get("road", [])
		if not road_records.is_empty():
			_expected += 1
			roads_node.request_roads(String(pack_id), road_records, origin.origin_mm)
		var building_records: Array = pack.get("building", [])
		if not building_records.is_empty():
			_expected_buildings += 1
			buildings_node.request_buildings(String(pack_id), building_records, origin.origin_mm)

	if _expected == 0:
		_fail("no loaded pack near the centre has roads (synthetic set: roads sit in %s)" % str(changes["load"]))
		return
	if _expected_buildings == 0:
		_fail("no loaded pack near the centre has buildings (synthetic set: buildings sit in P_0_0/P_1_0/P_2_1; loaded %s)" % str(changes["load"]))
		return
	_label.text = "building %d pack(s) of roads and %d of buildings..." % [_expected, _expected_buildings]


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


func _on_buildings_finished(pack_id: String, _mesh_instance: MeshInstance3D, stats: Dictionary) -> void:
	_finished_buildings += 1
	_total_buildings += int(stats.get("building_count", 0))
	_total_building_vertices += int(stats.get("vertex_count", 0))
	print("buildings built: %s buildings=%d vertices=%d" % [pack_id, int(stats.get("building_count", 0)), int(stats.get("vertex_count", 0))])
	if _finished_buildings < _expected_buildings:
		return
	if not _problems.is_empty() or _total_buildings == 0 or _total_building_vertices == 0:
		_fail("buildings finished with problems=%s buildings=%d vertices=%d" % [str(_problems), _total_buildings, _total_building_vertices])
		return
	print("PASS: BUILDINGS packs=%d buildings=%d vertices=%d" % [_expected_buildings, _total_buildings, _total_building_vertices])
	_label.text += "\n\nPASS  BUILDINGS\npacks: %d\nbuildings: %d\nvertices: %d" % [_expected_buildings, _total_buildings, _total_building_vertices]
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
	mat.albedo_color = Color(0.3, 0.35, 0.28)
	mat.roughness = 0.95
	ground.material_override = mat
	add_child(ground)


func _fail(message: String) -> void:
	_problems.append(message)
	print("FAIL: ROADS " + message)
	_label.text = "FAIL  ROADS\n" + message
	_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
