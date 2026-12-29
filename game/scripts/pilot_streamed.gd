extends Node3D
## The pilot city, streamed (steps 4.4.1 and later 4.4.2).
##
## A focus point walks across the pack grid. Every frame it drives the keep-near
## streamer (step 4.2.1), which decides which packs should be loaded, and the
## floating origin (step 4.3.1), which keeps every local coordinate small.
##
## A pack that loads is read and turned into road ribbons on a WorkerThreadPool
## thread (step 4.4.1); only the finished mesh is added to the scene tree, on the
## main thread. When a pack unloads its node is freed and its meshes go with it.
##
## The last frames are a top-down orthographic frame around whatever is still
## loaded, so the capture shows the ribbons the streamer actually built.
##
## Prints one line:
##   PASS: ROADS ...
##   FAIL: ROADS ... (and quits with code 2)
## Run it through tools/shot.sh, which supplies --shot and --frames.

const PackIndex := preload("res://world/streaming/pack_index.gd")
const Streaming := preload("res://world/streaming/keep_near.gd")
const FloatingOrigin := preload("res://world/streaming/floating_origin.gd")
const Reader := preload("res://world/streaming/dcp1_reader.gd")
const RoadMesh := preload("res://world/roads/road_mesh.gd")

const PACK_DIR_RELATIVE := "../out/packs/pilot"
const WALK_HEIGHT_M := 260.0
const FINAL_HEIGHT_M := 3000.0

var _index: Dictionary = {}
var _pack_dir := ""
var _centres: Dictionary = {}      # pack id -> [x_mm, y_mm]
var _rects: Dictionary = {}        # pack id -> bounds_mm
var _expected_roads: Dictionary = {}  # pack id -> int, from the manifest
var _walk: Array = []              # waypoints as [x_mm, y_mm]
var _streamer: RefCounted
var _origin: RefCounted
var _nodes: Dictionary = {}        # pack id -> MeshInstance3D
var _tasks: Dictionary = {}        # pack id -> WorkerThreadPool task id
var _holders: Dictionary = {}      # pack id -> {mesh, ribbons, segments, triangles, metres, error}
var _built: Dictionary = {}        # pack id -> {ribbons, triangles, metres}
var _problems: Array = []
var _frames := 60
var _frame := 0
var _walk_frames := 40
var _final_at := 46
var _report_at := 52
var _reported := false
var _camera: Camera3D
var _label: Label
var _focus_mm: Array = [0, 0]
var _origin_shifts := 0
var _tasks_run := 0


func _ready() -> void:
	_camera = $Camera
	_label = $UI/Label
	_read_frames()
	_streamer = Streaming.new()
	_origin = FloatingOrigin.new()

	_pack_dir = ProjectSettings.globalize_path("res://").path_join(PACK_DIR_RELATIVE).simplify_path()
	_index = PackIndex.load_manifest(_pack_dir.path_join("manifest.json"))
	if _index.is_empty():
		_problems.append("manifest not loaded from " + _pack_dir)
		_report()
		return

	for info in PackIndex.packs(_index):
		var pack_id := String(info["id"])
		var bounds: Array = info["bounds_mm"]
		_rects[pack_id] = bounds
		_centres[pack_id] = [int((int(bounds[0]) + int(bounds[2])) / 2), int((int(bounds[1]) + int(bounds[3])) / 2)]
		var entry: Dictionary = _index["packs"][pack_id]
		var records: Dictionary = entry.get("records", {})
		_expected_roads[pack_id] = int(records.get("road", 0))

	_walk = _build_walk(_centres)
	if _walk.is_empty():
		_problems.append("the index has no packs with bounds")
		_report()
		return

	# The first origin is the first waypoint, so the walk starts at a local zero.
	_origin.update(_walk[0])
	_focus_mm = _walk[0]
	_place_walk_camera()
	_label.text = "PilotStreamed: %d packs, walking..." % _centres.size()


func _read_frames() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--frames="):
			_frames = maxi(int(arg.substr(9)), 20)
	_walk_frames = int(_frames * 0.72)
	_final_at = _frames - 14
	_report_at = _frames - 8


func _process(_delta: float) -> void:
	_frame += 1
	_poll_tasks()

	if _frame <= _walk_frames:
		_focus_mm = _walk_point(float(_frame) / float(maxi(_walk_frames, 1)))
		var shift: Array = _origin.update(_focus_mm)
		if shift != [0, 0]:
			_origin_shifts += 1
			_reposition_packs()
		_place_walk_camera()

	var changes: Dictionary = _streamer.update(_focus_mm, _index)
	for pack_id in changes["load"]:
		_queue_build(String(pack_id))
	for pack_id in changes["unload"]:
		_free_pack(String(pack_id))

	if _frame == _final_at:
		_frame_loaded_packs()
	if _frame >= _report_at and not _reported:
		_report()


## Waypoints for the walk: pack centres, row by row, alternating direction, so
## the walk covers the whole grid instead of going back and forth along one line.
func _build_walk(centres: Dictionary) -> Array:
	var ids: Array = centres.keys()
	ids.sort()
	if ids.is_empty():
		return []
	var rows: Array = []
	for pack_id in ids:
		var cy := int(centres[pack_id][1])
		var placed := false
		for i in rows.size():
			if absi(int(rows[i]) - cy) <= 200_000:
				placed = true
				break
		if not placed:
			rows.append(cy)
	rows.sort()
	var walk: Array = []
	for r in rows.size():
		var row: Array = []
		for pack_id in ids:
			var c: Array = centres[pack_id]
			if absi(int(c[1]) - int(rows[r])) <= 200_000:
				row.append([int(c[0]), int(c[1]), String(pack_id)])
		row.sort_custom(func(a, b): return int(a[0]) < int(b[0]))
		if r % 2 == 1:
			row.reverse()
		for item in row:
			walk.append({"mm": [int(item[0]), int(item[1])], "id": String(item[2])})
	# End the walk on a pack that carries roads: the capture frames what is
	# loaded at the last waypoint, and a picture of an empty cell would prove
	# nothing about ribbons.
	var with_roads: Array = []
	var without: Array = []
	for step in walk:
		if int(_expected_roads.get(String(step["id"]), 0)) > 0:
			with_roads.append(step["mm"])
		else:
			without.append(step["mm"])
	return without + with_roads


## Point along the waypoint polyline at t in [0, 1].
func _walk_point(t: float) -> Array:
	if _walk.size() == 1:
		return _walk[0]
	var total := 0.0
	for i in _walk.size() - 1:
		total += _distance(_walk[i], _walk[i + 1])
	if total <= 0.0:
		return _walk[0]
	var target := clampf(t, 0.0, 1.0) * total
	var run := 0.0
	for i in _walk.size() - 1:
		var a: Array = _walk[i]
		var b: Array = _walk[i + 1]
		var length := _distance(a, b)
		if run + length >= target or i == _walk.size() - 2:
			var f := 0.0 if length <= 0.0 else clampf((target - run) / length, 0.0, 1.0)
			return [int(lerpf(float(a[0]), float(b[0]), f)), int(lerpf(float(a[1]), float(b[1]), f))]
		run += length
	return _walk[_walk.size() - 1]


func _distance(a: Array, b: Array) -> float:
	var dx := float(int(b[0]) - int(a[0]))
	var dy := float(int(b[1]) - int(a[1]))
	return sqrt(dx * dx + dy * dy)


func _place_walk_camera() -> void:
	var local: Array = _origin.to_local_metres(_focus_mm)
	_camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	_camera.fov = 70.0
	_camera.position = Vector3(local[0], WALK_HEIGHT_M, -local[1])
	_camera.rotation_degrees = Vector3(-40.0, 0.0, 0.0)


## Grey ribbon pixels in the rendered frame below the label band.
## The unshaded albedo can come back from the driver as sRGB or linear, so the
## test is "grey-ish and mid-bright" rather than an exact colour.
func _count_road_pixels(from_fraction: float) -> int:
	var image := get_viewport().get_texture().get_image()
	if image == null:
		return 0
	var width := image.get_width()
	var height := image.get_height()
	var first_row := int(float(height) * from_fraction)
	var count := 0
	for y in range(first_row, height):
		for x in width:
			var c := image.get_pixel(x, y)
			var high := maxf(c.r, maxf(c.g, c.b))
			var low := minf(c.r, minf(c.g, c.b))
			if high - low <= 0.05 and high >= 0.4 and high <= 0.95:
				count += 1
	return count


## Top-down orthographic frame around the packs that are loaded right now.
func _frame_loaded_packs() -> void:
	if _nodes.is_empty():
		return
	var min_x := 0.0
	var min_y := 0.0
	var max_x := 0.0
	var max_y := 0.0
	var first := true
	for pack_id in _nodes.keys():
		var b: Array = _rects[pack_id]
		var west := float(int(b[0])) / 1000.0
		var south := float(int(b[1])) / 1000.0
		var east := float(int(b[2])) / 1000.0
		var north := float(int(b[3])) / 1000.0
		if first:
			min_x = west; min_y = south; max_x = east; max_y = north
			first = false
		else:
			min_x = minf(min_x, west); min_y = minf(min_y, south)
			max_x = maxf(max_x, east); max_y = maxf(max_y, north)
	var centre_mm := [int((min_x + max_x) * 500.0), int((min_y + max_y) * 500.0)]
	var local: Array = _origin.to_local_metres(centre_mm)
	var span_x := (max_x - min_x) * 1.25
	var span_y := (max_y - min_y) * 1.25
	var needed := maxf(span_y, span_x * 9.0 / 16.0)
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_camera.size = maxf(needed, 200.0)
	_camera.position = Vector3(local[0], FINAL_HEIGHT_M, -local[1])
	_camera.rotation_degrees = Vector3(-90.0, 0.0, 0.0)


func _pack_path(pack_id: String) -> String:
	return _pack_dir.path_join(pack_id + ".dcp")


func _queue_build(pack_id: String) -> void:
	if _tasks.has(pack_id) or _nodes.has(pack_id):
		return
	var holder := {"mesh": null, "ribbons": 0, "segments": 0, "triangles": 0, "metres": 0.0, "error": ""}
	var path := _pack_path(pack_id)
	var centre: Array = _centres[pack_id]
	_holders[pack_id] = holder
	_tasks[pack_id] = WorkerThreadPool.add_task(
		_build_roads.bind(path, centre, holder), false, "roads " + pack_id)
	_tasks_run += 1


## Runs on a WorkerThreadPool thread: read the pack and build its ribbon mesh.
## Touches no node and no shared state except the holder dictionary, which the
## main thread only reads after WorkerThreadPool.is_task_completed() says so.
func _build_roads(path: String, centre_mm: Array, holder: Dictionary) -> void:
	var pack := Reader.read_pack(path)
	if pack.is_empty():
		holder["error"] = "reader failed for " + path
		return
	var built: Dictionary = RoadMesh.build(pack.get("road", []), centre_mm)
	holder["mesh"] = built["mesh"]
	holder["ribbons"] = built["ribbons"]
	holder["segments"] = built["segments"]
	holder["triangles"] = built["triangles"]
	holder["metres"] = built["metres"]


func _poll_tasks() -> void:
	var finished: Array = []
	for pack_id in _tasks.keys():
		var task_id: int = int(_tasks[pack_id])
		if WorkerThreadPool.is_task_completed(task_id):
			WorkerThreadPool.wait_for_task_completion(task_id)
			finished.append(pack_id)
	for pack_id in finished:
		_tasks.erase(pack_id)
		var holder: Dictionary = _holders[pack_id]
		_holders.erase(pack_id)
		if String(holder.get("error", "")) != "":
			_problems.append(String(holder["error"]))
			continue
		var node := MeshInstance3D.new()
		node.name = "roads_" + String(pack_id)
		node.mesh = holder["mesh"]
		add_child(node)
		_nodes[String(pack_id)] = node
		_built[String(pack_id)] = {
			"ribbons": int(holder["ribbons"]),
			"triangles": int(holder["triangles"]),
			"metres": float(holder["metres"]),
		}
		_place_node(String(pack_id))


## Put a pack's node where its centre belongs relative to the current origin.
func _place_node(pack_id: String) -> void:
	if not _nodes.has(pack_id):
		return
	var local: Array = _origin.to_local_metres(_centres[pack_id])
	(_nodes[pack_id] as MeshInstance3D).position = Vector3(local[0], 0.0, -local[1])


func _reposition_packs() -> void:
	for pack_id in _nodes.keys():
		_place_node(String(pack_id))


func _free_pack(pack_id: String) -> void:
	if _nodes.has(pack_id):
		(_nodes[pack_id] as MeshInstance3D).queue_free()
		_nodes.erase(pack_id)


func _report() -> void:
	_reported = true
	var built_packs := _built.size()
	var ribbons := 0
	var triangles := 0
	var metres := 0.0
	var expected := 0
	for pack_id in _built.keys():
		ribbons += int(_built[pack_id]["ribbons"])
		triangles += int(_built[pack_id]["triangles"])
		metres += float(_built[pack_id]["metres"])
	for pack_id in _built.keys():
		expected += int(_expected_roads.get(pack_id, 0))

	if built_packs != _centres.size():
		_problems.append("%d of %d packs were built" % [built_packs, _centres.size()])
	if ribbons != expected:
		_problems.append("%d ribbons for %d road records in the manifest" % [ribbons, expected])
	if ribbons == 0 or triangles == 0:
		_problems.append("no ribbons were built")
	if metres <= 1000.0:
		_problems.append("only %.0f m of road was built" % metres)

	# Count the grey ribbon pixels in the frame that tools/shot.sh is about to
	# save. The camera does not move after the final frame is set up, so this
	# measures the picture itself, not just the data behind it. The label sits
	# in the top third, so only the lower part of the frame is counted.
	var road_pixels := _count_road_pixels(0.3)
	if road_pixels < 300:
		_problems.append("only %d grey road pixels in the lower part of the frame" % road_pixels)

	var line := "streamed %d packs in %d frames, built %d ribbons (%d road records) on %d worker tasks: %d triangles, %.0f m of road at y=%.2f m, grey %.2f unshaded; %d packs loaded at capture; %d grey road pixels measured on screen; %d origin shifts; camera %s" % [
		built_packs, _frames, ribbons, expected, _tasks_run, triangles, metres,
		RoadMesh.Y_M, RoadMesh.COLOUR.r, _nodes.size(), road_pixels, _origin_shifts,
		"orthographic size %.0f m" % _camera.size if _camera.projection == Camera3D.PROJECTION_ORTHOGONAL else "perspective",
	]
	_label.text = "PilotStreamed 4.4.1 (synthetic D-016)\n" + line

	if _problems.is_empty():
		print("PASS: ROADS " + line)
	else:
		for problem in _problems:
			print("FAIL: ROADS " + String(problem))
		var text := "FAIL\n"
		for problem in _problems:
			text += String(problem) + "\n"
		_label.text = text
		get_tree().quit(2)
