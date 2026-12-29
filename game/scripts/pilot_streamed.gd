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
var _bench := false
var _bench_from := 60
var _frame_times: Array = []
var _process_times: Array = []
var _last_frame_usec := 0
var _frame := 0
var _frames := 60
var _problems: Array = []


func _ready() -> void:
	_label = $UI/Label
	_read_frames()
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


## Read --frames from the command line. A long run is the frame check (step
## 4.5.1): time every frame after the warm-up and after the pixel measurement,
## then print the summary a few frames before tools/shot.sh takes the picture.
func _read_frames() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--frames="):
			_frames = maxi(int(arg.substr(9)), 20)
	_bench = _frames >= 300


func _process(_delta: float) -> void:
	_frame += 1
	if not _bench:
		return
	if _frame > _bench_from:
		var now := Time.get_ticks_usec()
		if _last_frame_usec > 0:
			_frame_times.append(float(now - _last_frame_usec) / 1000.0)
			_process_times.append(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0)
		_last_frame_usec = now
	if _frame == _frames - 8:
		_report_frame_times()


## Worst, mean and p95 frame time over the measured frames. The warm-up frames
## (shader compilation, first draws) and the pixel measurement are excluded.
func _report_frame_times() -> void:
	var measured := _frame_times.size()
	if measured == 0:
		print("FRAMES| no frames measured")
		return
	var worst := 0.0
	var worst_at := 0
	var total := 0.0
	var over_50 := 0
	for i in measured:
		var ms := float(_frame_times[i])
		total += ms
		if ms > worst:
			worst = ms
			worst_at = i
		if ms > 50.0:
			over_50 += 1
	var sorted := _frame_times.duplicate()
	sorted.sort()
	var p95 := float(sorted[mini(int(float(measured) * 0.95), measured - 1)])
	var process_worst := 0.0
	var process_total := 0.0
	for ms in _process_times:
		process_worst = maxf(process_worst, float(ms))
		process_total += float(ms)
	var process_mean := process_total / float(maxi(_process_times.size(), 1))
	print("FRAMES| %d frames measured after frame %d: worst %.1f ms at measured frame %d, mean %.1f ms, p95 %.1f ms, frames over 50 ms: %d; script+scene time per frame: worst %.1f ms, mean %.1f ms at %dx%d" % [
		measured, _bench_from, worst, worst_at, total / float(measured), p95, over_50,
		process_worst, process_mean, get_viewport().get_visible_rect().size.x, get_viewport().get_visible_rect().size.y])
	if worst < 50.0:
		print("PASS: FRAMES worst %.1f ms under 50 ms over %d measured frames" % [worst, measured])
	else:
		print("FAIL: CITY worst frame %.1f ms is over 50 ms over %d measured frames" % [worst, measured])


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
	# Give the driver time to draw a steady picture: under llvmpipe the first
	# frames after a camera move can still be blank, and tools/shot.sh grabs the
	# frame at --frames anyway.
	for i in 30:
		await get_tree().process_frame
	var seen := _measure_frame()
	# Differential measurement: the same frame again with the buildings hidden,
	# and once more with the roads hidden. The difference is what those meshes
	# paint, so a coincidence of colours elsewhere in the scene cannot pass.
	_buildings_node.visible = false
	for i in 2:
		await get_tree().process_frame
	var no_buildings := _measure_frame()
	_buildings_node.visible = true
	_roads_node.visible = false
	for i in 2:
		await get_tree().process_frame
	var no_roads := _measure_frame()
	_roads_node.visible = true
	for i in 2:
		await get_tree().process_frame
	_print_ascii_frame()
	var building_delta := int(seen["warm"]) - int(no_buildings["warm"])
	var road_delta := int(seen["road"]) - int(no_roads["road"])
	if _total_buildings == 0:
		_fail("buildings were requested but none were built")
		return
	if building_delta < 200:
		_fail("hiding the buildings changes %d warm pixels; painted %d -> %d, dark %d -> %d, strongly warm %d -> %d" % [
			building_delta, int(seen["painted"]), int(no_buildings["painted"]),
			int(seen["dark"]), int(no_buildings["dark"]),
			int(seen["strict"]), int(no_buildings["strict"])])
		return
	if road_delta < 100:
		_fail("hiding the roads changes %d grey pixels; painted %d -> %d, dark %d -> %d" % [
			road_delta, int(seen["painted"]), int(no_roads["painted"]),
			int(seen["dark"]), int(no_roads["dark"])])
		return
	if int(seen["building"]) < 200:
		_fail("only %d warm building pixels in the frame (%d strongly warm, %d road, %d non-background)" % [
			int(seen["building"]), int(seen["strict"]), int(seen["road"]), int(seen["painted"])])
		return
	if int(seen["road"]) < 100:
		_fail("only %d road pixels in the frame" % int(seen["road"]))
		return
	var line := "packs=%d buildings=%d triangles=%d tallest=%.1f m; hiding them removes %d warm pixels (frame %d, hidden %d); hiding the roads removes %d grey pixels (frame %d, hidden %d); camera %.0f m up looking at (%.0f, 0, %.0f)" % [
		_buildings_expected, _total_buildings, _total_building_triangles, _tallest_building,
		building_delta, int(seen["warm"]), int(no_buildings["warm"]),
		road_delta, int(seen["road"]), int(no_roads["road"]),
		$Camera.position.y, $Camera.position.x, $Camera.position.z]
	print("PASS: BUILDINGS " + line)
	_label.text = "PASS  ROADS + BUILDINGS\nroads: %d in %d pack(s)\nbuildings: %d in %d pack(s), tallest %.1f m\npixels painted by the meshes: %d building, %d road" % [
		_total_roads, _expected, _total_buildings, _buildings_expected, _tallest_building,
		building_delta, road_delta]
	_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))


## Point the camera at everything that was built: a three-quarter aerial view of
## the built box, close enough that a 12 m building is tens of pixels.
func _frame_built_geometry() -> void:
	var all := _built_box(_roads_node, _buildings_node)
	var buildings := _built_box(_buildings_node, null)
	var box := all
	if buildings.size != Vector3.ZERO:
		# Centre on the buildings and keep half a span of surroundings, so the
		# picture shows the buildings standing on their roads rather than a
		# three-kilometre map with four specks on it.
		var span := maxf(maxf(buildings.size.x, buildings.size.z), 400.0)
		box = buildings.grow(span * 0.5)
	if box.size == Vector3.ZERO:
		return
	var centre := box.get_center()
	var span_all := maxf(maxf(box.size.x, box.size.z), 200.0)
	var camera: Camera3D = $Camera
	camera.position = centre + Vector3(0.0, span_all * 1.25, span_all * 0.85)
	camera.look_at(centre, Vector3.UP)
	camera.fov = 60.0


## Union of the AABBs of every mesh under the given nodes.
func _built_box(first_parent: Node3D, second_parent: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for parent in [first_parent, second_parent]:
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
	return box


## A coarse text picture of the frame: one character per block, so a capture can
## be read back through the check-run annotations (the PNG itself cannot be
## downloaded in the sandbox). B building, = road, : other painted, . dark, and
## a space for sky. The label sits in the top rows and is skipped.
func _print_ascii_frame() -> void:
	var image := get_viewport().get_texture().get_image()
	if image == null:
		print("FRAME| no image")
		return
	var columns := 40
	var rows := 12
	var top := 5
	var block_w := maxi(image.get_width() / columns, 1)
	var block_h := maxi((image.get_height() - top) / rows, 1)
	for row in rows:
		var text := ""
		for column in columns:
			var building := 0
			var road := 0
			var other := 0
			for y in block_h:
				for x in block_w:
					var px := mini(column * block_w + x, image.get_width() - 1)
					var py := mini(top + row * block_h + y, image.get_height() - 1)
					var c := image.get_pixel(px, py)
					var high := maxf(c.r, maxf(c.g, c.b))
					var low := minf(c.r, minf(c.g, c.b))
					if c.r > c.g and c.g > c.b and c.r > 0.3:
						building += 1
					elif high - low <= 0.06 and high >= 0.18 and high <= 0.8:
						road += 1
					elif high > 0.12:
						other += 1
			if building >= maxi(road, other) and building > 0:
				text += "B"
			elif road >= other and road > 0:
				text += "="
			elif other > 0:
				text += ":"
			else:
				text += " "
		print("FRAME|" + text)


## Count the frame's pixels once, into the classes the PASS line reports.
## "painted" counts anything that is not the background, which tells a blank
## capture apart from a strict colour test.
func _measure_frame() -> Dictionary:
	var image := get_viewport().get_texture().get_image()
	if image == null:
		return {"building": 0, "road": 0, "warm": 0, "painted": 0}
	var width := image.get_width()
	var height := image.get_height()
	var building := 0
	var road := 0
	var warm := 0
	var painted := 0
	var dark := 0
	for y in height:
		for x in width:
			var c := image.get_pixel(x, y)
			var high := maxf(c.r, maxf(c.g, c.b))
			var low := minf(c.r, minf(c.g, c.b))
			if high > 0.12:
				painted += 1
			else:
				dark += 1
			if c.r > c.g and c.g > c.b and c.r > 0.3:
				warm += 1
			if high - low <= 0.06 and high >= 0.18 and high <= 0.8:
				road += 1
			if c.r >= 0.45 and c.r > c.b + 0.08 and c.g > c.b:
				building += 1
	return {"building": warm, "strict": building, "road": road, "warm": warm, "painted": painted, "dark": dark}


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
	print("FAIL: CITY " + message)
	_label.text = "FAIL  CITY\n" + message
	_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
