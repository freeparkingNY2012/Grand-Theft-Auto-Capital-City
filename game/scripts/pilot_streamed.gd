extends Node3D
## Step 4.4.1: the pilot packs around the middle of the pilot box, loaded with
## keep-near streaming (4.2.1), with their roads built as grey strips
## (game/world/roads/road_mesh.gd).
##
## Prints PASS when every pack the camera asks for has been read and its roads
## built, and the rendered frame has grey pixels in it. The grey count is a
## rough text check, not a look at the picture. tools/shot.sh renders this scene.
##
## Build the packs first (see docs/STATUS.md). The packs are synthetic (D-016)
## until the runner has produced the pilot extract.

const PackIndex := preload("res://world/streaming/pack_index.gd")
const KeepNear := preload("res://world/streaming/keep_near.gd")
const Reader := preload("res://world/streaming/dcp1_reader.gd")
const RoadMesh := preload("res://world/roads/road_mesh.gd")

const MANIFEST_RELATIVE := "../out/packs/pilot/manifest.json"
const PACK_DIR_RELATIVE := "../out/packs/pilot"
const CAMERA_HEIGHT_M := 1500.0

var _index: Dictionary = {}
var _origin_mm: Array = [0, 0]
var _keep := KeepNear.new()
var _pack_dir := ""
var _pending := 0
var _strips := 0
var _road_records := 0
var _packs_loaded := 0
var _problems: Array = []
var _finished := false


func _ready() -> void:
	var label: Label = $UI/Label
	var root := ProjectSettings.globalize_path("res://")
	_pack_dir = root.path_join(PACK_DIR_RELATIVE).simplify_path()
	_index = PackIndex.load_manifest(root.path_join(MANIFEST_RELATIVE).simplify_path())
	if _index.is_empty():
		_fail("manifest not loaded from " + root.path_join(MANIFEST_RELATIVE).simplify_path())
		return

	_add_ground()
	$Sun.rotation_degrees = Vector3(-60.0, 30.0, 0.0)

	# The origin is the middle of the whole index, so every pack is near it.
	var all := PackIndex.packs(_index)
	if all.is_empty():
		_fail("manifest has no packs")
		return
	var min_x: int = int(all[0]["bounds_mm"][0])
	var min_y: int = int(all[0]["bounds_mm"][1])
	var max_x: int = int(all[0]["bounds_mm"][2])
	var max_y: int = int(all[0]["bounds_mm"][3])
	for info in all:
		var b: Array = info["bounds_mm"]
		min_x = mini(min_x, int(b[0]))
		min_y = mini(min_y, int(b[1]))
		max_x = maxi(max_x, int(b[2]))
		max_y = maxi(max_y, int(b[3]))
	_origin_mm = [int(floor(float(min_x + max_x) / 2.0)), int(floor(float(min_y + max_y) / 2.0))]

	# Camera straight down over the origin, north up on screen (Godot -Z).
	var cam: Camera3D = $Camera
	cam.position = Vector3(0.0, CAMERA_HEIGHT_M, 0.0)
	cam.rotation_degrees = Vector3(-90.0, 0.0, 0.0)

	var step := _keep.update(_origin_mm, _index)
	var loads: PackedStringArray = step["load"]
	if loads.is_empty():
		_fail("keep-near asked for no packs at the origin")
		return
	label.text = "streaming %d packs" % loads.size()
	for pack_id in loads:
		_load_pack(String(pack_id))
	if _pending == 0:
		_check_frame()


func _load_pack(pack_id: String) -> void:
	var path := _pack_dir.path_join(pack_id + ".dcp")
	var result: Dictionary = Reader.read_pack(path)
	if result.is_empty():
		_problems.append("reader returned nothing for " + path)
		return
	var roads: Array = result.get("road", [])
	_packs_loaded += 1
	_road_records += roads.size()
	_pending += 1
	RoadMesh.build_roads_async($Roads, roads, _origin_mm, _on_roads_built.bind(pack_id))


func _on_roads_built(strips: int, pack_id: String) -> void:
	print("roads built: %s strips=%d" % [pack_id, strips])
	_strips += strips
	_pending -= 1
	if _pending == 0:
		_check_frame()


func _check_frame() -> void:
	if _finished:
		return
	_finished = true
	# Let the strips reach the screen, then count what the frame shows.
	await get_tree().process_frame
	await get_tree().process_frame
	var img := get_viewport().get_texture().get_image()
	var grey := _count_grey(img)
	var label: Label = $UI/Label
	if _strips <= 0:
		_problems.append("no road strips were built")
	if grey <= 0:
		_problems.append("the frame has no grey pixels")
	if _problems.is_empty():
		print("PASS: packs=%d road_records=%d strips=%d grey_pixels=%d" % [
			_packs_loaded, _road_records, _strips, grey])
		label.text = "PASS\npacks: %d\nroad records: %d\nstrips: %d\ngrey pixels (sampled): %d" % [
			_packs_loaded, _road_records, _strips, grey]
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		_fail_frame()


## Count sampled pixels that are neutral grey, the colour of the road material.
## The background and the ground are not neutral, so they do not count.
func _count_grey(img: Image) -> int:
	if img == null:
		return 0
	var n := 0
	for y in range(0, img.get_height(), 4):
		for x in range(0, img.get_width(), 4):
			var c := img.get_pixel(x, y)
			if absf(c.r - c.g) < 0.02 and absf(c.g - c.b) < 0.03 and c.r > 0.25 and c.r < 0.92:
				n += 1
	return n


func _add_ground() -> void:
	var mi := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(6000.0, 6000.0)
	mi.mesh = plane
	mi.position = Vector3(0.0, -0.05, 0.0)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.2, 0.27, 0.2)
	mat.roughness = 0.95
	mi.material_override = mat
	add_child(mi)


func _fail(message: String) -> void:
	_problems.append(message)
	_fail_frame()


func _fail_frame() -> void:
	var joined := ""
	for problem in _problems:
		joined += String(problem) + "\n"
	print("FAIL: " + joined.strip_edges())
	var label: Label = $UI/Label
	label.text = "FAIL\n" + joined
	label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
