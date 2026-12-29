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
# Roads node ($Roads in the scene) carries world/roads/road_mesh.gd.

const PACKS_RELATIVE := "../out/packs/pilot"

var _label: Label
var _expected := 0
var _finished := 0
var _total_roads := 0
var _total_vertices := 0
var _total_buildings := 0
var _want_buildings := true
var _problems: Array = []


func _ready() -> void:
	_label = $UI/Label
	# The output picture decides what to draw, so the two backlog Checks work
	# through tools/shot.sh unchanged: roads.png is 4.4.1 (ribbons alone),
	# buildings.png is 4.4.2 ("buildings on roads").
	_want_buildings = not _shot_path().ends_with("roads.png")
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
	roads_node.build_finished.connect(_on_roads_finished)
	for pack_id in changes["load"]:
		var pack: Dictionary = Reader.read_pack(packs_dir.path_join(String(pack_id) + ".dcp"))
		if pack.is_empty():
			_problems.append("pack %s did not read" % String(pack_id))
			continue
		var records: Array = pack.get("road", [])
		if records.is_empty():
			continue
		_expected += 1
		roads_node.request_roads(String(pack_id), records, origin.origin_mm)
		if _want_buildings:
			_add_buildings(String(pack_id), pack.get("building", []), origin.origin_mm)

	if _expected == 0:
		_fail("no loaded pack near the centre has roads (synthetic set: roads sit in %s)" % str(changes["load"]))
		return
	_label.text = "building %d pack(s) of roads..." % _expected


## Extrude one pack's buildings next to its roads (step 4.4.2). Buildings are
## small in number and cheap, so they are built here rather than on a worker;
## the arithmetic is int64-relative for the same reason road_mesh.gd does it.
func _add_buildings(pack_id: String, records: Array, origin_mm: Array) -> void:
	if records.is_empty():
		return
	if not has_node("Buildings"):
		_problems.append("the scene has no $Buildings node")
		return
	var mesh: ArrayMesh = BuildingMesh.build_buildings(records, origin_mm)
	if mesh.get_surface_count() == 0:
		_problems.append("pack %s buildings produced no surface" % pack_id)
		return
	var node := MeshInstance3D.new()
	node.name = "Buildings_" + pack_id
	node.mesh = mesh
	var mat := StandardMaterial3D.new()
	mat.albedo_color = BuildingMesh.DEFAULT_COLOR
	mat.roughness = 0.8
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	node.material_override = mat
	$Buildings.add_child(node)
	_total_buildings += records.size()


func _on_roads_finished(pack_id: String, _mesh_instance: MeshInstance3D, stats: Dictionary) -> void:
	_finished += 1
	_total_roads += int(stats.get("road_count", 0))
	_total_vertices += int(stats.get("vertex_count", 0))
	print("roads built: %s roads=%d vertices=%d" % [pack_id, int(stats.get("road_count", 0)), int(stats.get("vertex_count", 0))])
	if _finished < _expected:
		return
	if not _problems.is_empty() or _total_roads == 0 or _total_vertices == 0:
		_fail("finished with problems=%s roads=%d vertices=%d buildings=%d" % [
			str(_problems), _total_roads, _total_vertices, _total_buildings])
		return
	if _want_buildings and _total_buildings == 0:
		_fail("no building was extruded, so 4.4.2 has nothing to show")
		return
	if _want_buildings:
		print("PASS: ROADS AND BUILDINGS packs=%d roads=%d vertices=%d buildings=%d" % [
			_expected, _total_roads, _total_vertices, _total_buildings])
		_label.text = "PASS  ROADS AND BUILDINGS\npacks built: %d\nroads: %d\nvertices: %d\nbuildings: %d" % [
			_expected, _total_roads, _total_vertices, _total_buildings]
	else:
		print("PASS: ROADS packs=%d roads=%d vertices=%d" % [_expected, _total_roads, _total_vertices])
		_label.text = "PASS  ROADS\npacks built: %d\nroads: %d\nvertices: %d" % [
			_expected, _total_roads, _total_vertices]
	_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))


func _setup_camera_and_ground() -> void:
	var camera: Camera3D = $Camera
	# Closer and lower than the first cut (0, 750, 700): at that distance one
	# 8 m building was a speck, and a picture that cannot show a building cannot
	# judge step 4.4.2.
	camera.position = Vector3(0, 380, 420)
	camera.look_at(Vector3(0, 0, -140), Vector3.UP)

	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(2400, 2000)
	ground.mesh = plane
	var mat := StandardMaterial3D.new()
	# Dark, so grey ribbons and pale buildings stand out against it: the first
	# cut used 0.3/0.35/0.28, which is the same brightness as a 0.32 road.
	mat.albedo_color = Color(0.16, 0.20, 0.16)
	mat.roughness = 0.95
	ground.material_override = mat
	# 1.5 m below the ribbons: a road drawn at y = 0 on a plane at y = 0 loses
	# the depth fight and disappears, which is what the first render showed.
	ground.position = Vector3(0, -1.5, 0)
	add_child(ground)


func _shot_path() -> String:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shot="):
			return arg.substr(7)
	return ""


func _fail(message: String) -> void:
	_problems.append(message)
	print("FAIL: ROADS " + message)
	_label.text = "FAIL  ROADS\n" + message
	_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
