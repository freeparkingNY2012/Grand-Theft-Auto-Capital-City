extends Node3D
## PilotStreamed (steps 4.4.1/4.4.2): the streamed pilot city, viewed from
## above. Keep-near decides which packs load around a camera fixed at the
## pilot centre; each pack's road ribbons and building extrusions are built
## on a WorkerThreadPool thread (pure Packed arrays) and added to the scene
## on the main thread when the task completes.
##
## Rendered by tools/shot.sh. Prints one PASS line per kind as packs finish:
##   PASS: ROADS ...   PASS: BUILDINGS ...
## Also records every frame's delta to reports/frames_sandbox.txt (step
## 4.5.1 reads it).
##
## Build the packs first: python3 tools/pack/compile.py --pilot
## Data is the labelled synthetic set (D-016) until the runner pilot packs
## replace it; the manifest says so and this scene prints it.

const PackIndex := preload("res://world/streaming/pack_index.gd")
const KeepNear := preload("res://world/streaming/keep_near.gd")
const Reader := preload("res://world/streaming/dcp1_reader.gd")
const FloatingOrigin := preload("res://world/streaming/floating_origin.gd")
const RoadMesh := preload("res://world/roads/road_mesh.gd")
const BuildingMesh := preload("res://world/buildings/building_mesh.gd")

const MANIFEST_RELATIVE := "../out/packs/pilot/manifest.json"
const PACK_RELATIVE_DIR := "../out/packs/pilot"
const FRAMES_RELATIVE := "../reports/frames_sandbox.txt"
const CAMERA_HEIGHT_M := 2600.0

var _root := ""
var _origin_mm: Array = [0, 0]
var _pending := {}
var _queued := 0
var _roads_built := 0
var _buildings_built := 0
var _packs_built := 0
var _reported := false
var _frame_times_ms: Array = []
var _label: Label


func _ready() -> void:
	_root = ProjectSettings.globalize_path("res://")
	var label: Label = $UI/Label
	_label = label
	var problems: Array = []
	var lines: Array = []

	var manifest_path := _root.path_join(MANIFEST_RELATIVE).simplify_path()
	var index := PackIndex.load_manifest(manifest_path)
	if index.is_empty():
		problems.append("manifest not loaded from " + manifest_path)
		_report(label, problems, lines)
		return
	lines.append("synthetic packs (D-016): %s" % str(bool(index.get("synthetic", false))))

	# floating origin at the centre of the pack grid, camera there too
	var all := PackIndex.packs(index)
	var min_x := int(all[0]["bounds_mm"][0])
	var min_y := int(all[0]["bounds_mm"][1])
	var max_x := int(all[0]["bounds_mm"][2])
	var max_y := int(all[0]["bounds_mm"][3])
	for info in all:
		var b: Array = info["bounds_mm"]
		min_x = min(min_x, int(b[0]))
		min_y = min(min_y, int(b[1]))
		max_x = max(max_x, int(b[2]))
		max_y = max(max_y, int(b[3]))
	var centre := [(min_x + max_x) / 2, (min_y + max_y) / 2]
	var fo := FloatingOrigin.new()
	fo.origin_mm = centre
	_origin_mm = centre

	var camera: Camera3D = $Camera
	camera.look_at_from_position(Vector3(0.0, CAMERA_HEIGHT_M, 0.0), Vector3.ZERO, Vector3(0, 0, -1))

	var streamer := KeepNear.new()
	var changes := streamer.update(centre, index)
	var loads: PackedStringArray = changes["load"]
	lines.append("keep-near at centre loads: %s" % str(loads))
	if loads.is_empty():
		problems.append("keep-near loaded no packs at the grid centre")
		_report(label, problems, lines)
		return
	for pack_id in loads:
		_queue_pack(String(pack_id))
	# not the final report: meshes are added from _process as tasks complete
	var queued_text := ""
	for line in lines:
		queued_text += String(line) + "\n"
	label.text = "LOADING...\n" + queued_text


func _queue_pack(pack_id: String) -> void:
	var path := _root.path_join(PACK_RELATIVE_DIR).path_join(pack_id + ".dcp").simplify_path()
	# Godot 4.4 WorkerThreadPool has no get_task_result(): the callable writes
	# its result into this holder dictionary (shared by reference) and the
	# main thread reads it once is_task_completed() is true.
	var holder := {"result": {}}
	var task := WorkerThreadPool.add_task(_build_pack.bind(pack_id, path, holder))
	_pending[task] = holder
	_queued += 1


## Runs on a WorkerThreadPool thread: read the pack, build pure arrays, and
## store the outcome in the holder dictionary passed by _queue_pack.
func _build_pack(pack_id: String, path: String, holder: Dictionary) -> void:
	var result := Reader.read_pack(path)
	if result.is_empty():
		holder["result"] = {"pack_id": pack_id, "roads": 0, "buildings": 0, "error": "read failed: " + path}
		return
	var road_arrays := RoadMesh.build_arrays(result.get("road", []), _origin_mm)
	var building_arrays := BuildingMesh.build_arrays(result.get("building", []), _origin_mm)
	holder["result"] = {
		"pack_id": pack_id,
		"road_arrays": road_arrays,
		"building_arrays": building_arrays,
		"roads": int(road_arrays.get("records", 0)),
		"buildings": int(building_arrays.get("records", 0)),
	}


func _process(delta: float) -> void:
	_frame_times_ms.append(delta * 1000.0)
	_write_frame_times()
	if _reported or _pending.is_empty():
		return
	var done_tasks: Array = []
	for task in _pending.keys():
		if WorkerThreadPool.is_task_completed(int(task)):
			done_tasks.append(task)
	for task in done_tasks:
		var holder: Dictionary = _pending[task]
		var built: Dictionary = holder.get("result", {})
		_pending.erase(task)
		if built.is_empty():
			push_error("PilotStreamed: worker finished with no result")
			continue
		_add_built(built)
	if _pending.is_empty() and _queued > 0:
		_report(_label, [], ["packs built: %d of %d" % [_packs_built, _queued]])


## Main thread: wrap the worker's arrays in meshes and add them to the scene.
func _add_built(built: Dictionary) -> void:
	var host: Node3D = $Built
	var pack_id := String(built.get("pack_id", "?"))
	if built.has("error"):
		push_error("PilotStreamed: %s" % str(built["error"]))
		return
	_packs_built += 1
	_roads_built += int(built.get("roads", 0))
	_buildings_built += int(built.get("buildings", 0))
	if built.has("road_arrays"):
		var roads := MeshInstance3D.new()
		roads.name = "Roads_" + pack_id
		roads.mesh = RoadMesh.make_mesh(built["road_arrays"])
		roads.material_override = RoadMesh.make_material()
		host.add_child(roads)
	if built.has("building_arrays"):
		var buildings := MeshInstance3D.new()
		buildings.name = "Buildings_" + pack_id
		buildings.mesh = BuildingMesh.make_mesh(built["building_arrays"])
		buildings.material_override = BuildingMesh.make_material()
		host.add_child(buildings)


func _report(label: Label, problems: Array, lines: Array) -> void:
	if _reported:
		return
	_reported = true
	var text := ""
	for line in lines:
		text += String(line) + "\n"
	if problems.is_empty() and _roads_built > 0:
		print("PASS: ROADS %d road records built in %d packs" % [_roads_built, _packs_built])
		print("PASS: BUILDINGS %d building records built in %d packs" % [_buildings_built, _packs_built])
		label.text = "PASS  PILOT STREAMED\n" + text + "roads: %d\nbuildings: %d\n" % [_roads_built, _buildings_built]
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var all_problems := problems.duplicate()
		if _roads_built == 0:
			all_problems.append("no road records were built")
		var joined := ""
		for problem in all_problems:
			joined += String(problem) + "\n"
		print("FAIL: PILOT STREAMED " + joined.strip_edges())
		label.text = "FAIL  PILOT STREAMED\n" + joined + text
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)


func _write_frame_times() -> void:
	var path := _root.path_join(FRAMES_RELATIVE).simplify_path()
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return
	file.store_line("# PilotStreamed frame times, ms (step 4.5.1, rough sandbox check)")
	file.store_line("# frames: %d" % _frame_times_ms.size())
	for ms in _frame_times_ms:
		file.store_line("%.3f" % float(ms))
	file.close()
