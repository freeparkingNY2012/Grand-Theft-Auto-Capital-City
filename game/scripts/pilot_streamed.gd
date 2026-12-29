extends Node3D
## PilotStreamed (steps 4.4.1 and 4.4.2): stream the packs near the pilot
## centre with keep-near (4.2.1), build each pack's roads as grey ribbons
## (road_mesh.gd) and its buildings as extruded prisms (building_mesh.gd) on
## worker threads, and add the meshes to the scene on the main thread as they
## finish. When everything has finished the camera frames what was built and the
## scene counts the road and building pixels in the frame that tools/shot.sh is
## about to save, so the PASS line describes the picture, not only the data.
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
var _roads_node: Node3D
var _buildings_node: Node3D
var _expected := 0
var _finished := 0
var _total_roads := 0
var _total_vertices := 0
var _buildings_expected := 0
var _buildings_finished := 0
var _total_buildings := 0
var _total_building_triangles := 0
var _tallest_building := 0.0
var _finishing := false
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

	_roads_node = $Roads
	_roads_node.build_finished.connect(_on_roads_finished)
	_buildings_node = $Buildings
	_buildings_node.build_finished.connect(_on_buildings_finished)
	for pack_id in changes["load"]:
		var pack: Dictionary = Reader.read_pack(packs_dir.path_join(String(pack_id) + ".dcp"))
		if pack.is_empty():
			_problems.append("pack %s did not read" % String(pack_id))
			continue
		print("pack %s: roads=%d buildings=%d" % [
			String(pack_id), (pack.get("road", []) as Array).size(),
			(pack.get("building", []) as Array).size()])
		var records: Array = pack.get("road", [])
		if not records.is_empty():
			_expected += 1
			_roads_node.request_roads(String(pack_id), records, origin.origin_mm)
		var footprints: Array = pack.get("building", [])
		if not footprints.is_empty():
			_buildings_expected += 1
			_buildings_node.request_buildings(String(pack_id), footprints, origin.origin_mm)

	if _expected == 0:
		_fail("no loaded pack near the centre has roads (synthetic set: roads sit in %s)" % str(changes["load"]))
		return
	if _buildings_expected == 0:
		_fail("no loaded pack near the centre has buildings (synthetic set: a building sits in P_1_0)")
		return
	_label.text = "building %d pack(s) of roads, %d of buildings..." % [_expected, _buildings_expected]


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
	_maybe_finish()


func _on_buildings_finished(pack_id: String, _mesh_instance: MeshInstance3D, stats: Dictionary) -> void:
	_buildings_finished += 1
	_total_buildings += int(stats.get("building_count", 0))
	_total_building_triangles += int(stats.get("triangles", 0))
	_tallest_building = maxf(_tallest_building, float(stats.get("max_height_m", 0.0)))
	print("buildings built: %s buildings=%d triangles=%d tallest=%.1f m" % [
		pack_id, int(stats.get("building_count", 0)), int(stats.get("triangles", 0)),
		float(stats.get("max_height_m", 0.0))])
	_maybe_finish()


## Run once both builders have finished: frame what was built, let a frame
## render, then measure the frame and print the PASS lines.
func _maybe_finish() -> void:
	if _finishing or _finished < _expected or _buildings_finished < _buildings_expected:
		return
	_finishing = true
	_frame_built_geometry()
	for i in 3:
		await get_tree().process_frame
	var road_pixels := _count_pixels(_road_pixel)
	var building_pixels := _count_pixels(_building_pixel)
	if _total_buildings == 0:
		_fail("buildings were requested but none were built")
		return
	if building_pixels < 200:
		_fail("only %d building pixels in the frame" % building_pixels)
		return
	if road_pixels < 100:
		_fail("only %d road pixels in the frame" % road_pixels)
		return
	var line := "packs=%d buildings=%d triangles=%d tallest=%.1f m, %d building pixels and %d road pixels on screen, camera at (%.0f, %.0f, %.0f) looking down %.0f m" % [
		_buildings_expected, _total_buildings, _total_building_triangles, _tallest_building,
		building_pixels, road_pixels,
		$Camera.position.x, $Camera.position.y, $Camera.position.z, $Camera.position.y]
	print("PASS: BUILDINGS " + line)
	_label.text = "PASS  ROADS + BUILDINGS\nroads: %d in %d pack(s)\nbuildings: %d in %d pack(s), tallest %.1f m\npixels: %d building, %d road" % [
		_total_roads, _expected, _total_buildings, _buildings_expected, _tallest_building,
		building_pixels, road_pixels]
	_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))


## Point the camera at everything that was built: a three-quarter aerial view of
## the built box, close enough that a 12 m building is tens of pixels.
func _frame_built_geometry() -> void:
	var box := AABB()
	var first := true
	for parent in [_roads_node, _buildings_node]:
		if parent == null:
			continue
		for child in parent.get_children():
			if not (child is MeshInstance3D) or child.mesh == null:
				continue
			var local: AABB = child.mesh.get_aabb()
			local.position += child.position
			if first:
				box = local
				first = false
			else:
				box = box.merge(local)
	if first:
		return
	var centre := box.get_center()
	var span := maxf(maxf(box.size.x, box.size.z), 120.0)
	var camera: Camera3D = $Camera
	camera.position = centre + Vector3(0.0, span * 1.15, span * 0.8)
	camera.look_at(centre, Vector3.UP)
	camera.fov = 60.0


## Count pixels matching a test callable over the whole frame.
func _count_pixels(test: Callable) -> int:
	var image := get_viewport().get_texture().get_image()
	if image == null:
		return 0
	var width := image.get_width()
	var height := image.get_height()
	var count := 0
	for y in height:
		for x in width:
			if test.call(image.get_pixel(x, y)):
				count += 1
	return count


## A road pixel: near-neutral grey, mid brightness. The ground is olive (green
## above red), the sky is blue, the label is white, so none of them pass.
static func _road_pixel(c: Color) -> bool:
	var high := maxf(c.r, maxf(c.g, c.b))
	var low := minf(c.r, minf(c.g, c.b))
	return high - low <= 0.06 and high >= 0.18 and high <= 0.8


## A building pixel: warm and clearly brighter in red than in blue. Building
## colours are around (0.7, 0.6, 0.5); the olive ground is around (0.3, 0.35,
## 0.28), which fails the red-over-blue test.
static func _building_pixel(c: Color) -> bool:
	return c.r >= 0.45 and c.r > c.b + 0.08 and c.g > c.b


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
