extends Node3D
## PilotStreamed (steps 4.4.1/4.4.2): stream the packs near the pilot centre with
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
var _building_vertices := 0
var _problems: Array = []
var _measure_path := ""  # --measure-frames=<file> (step 4.5.1)


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--measure-frames="):
			_measure_path = arg.substr(17)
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
	roads_node.build_finished.connect(_on_roads_finished)
	for pack_id in changes["load"]:
		var pack: Dictionary = Reader.read_pack(packs_dir.path_join(String(pack_id) + ".dcp"))
		if pack.is_empty():
			_problems.append("pack %s did not read" % String(pack_id))
			continue
		var records: Array = pack.get("road", [])
		var building_records: Array = pack.get("building", [])
		if not building_records.is_empty():
			_build_buildings(String(pack_id), building_records, origin.origin_mm)
		if records.is_empty():
			continue
		_expected += 1
		roads_node.request_roads(String(pack_id), records, origin.origin_mm)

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
	if not _problems.is_empty() or _total_roads == 0 or _total_vertices == 0 or _total_buildings == 0:
		_fail("finished with problems=%s roads=%d vertices=%d buildings=%d" % [str(_problems), _total_roads, _total_vertices, _total_buildings])
		return
	print("PASS: ROADS packs=%d roads=%d vertices=%d" % [_expected, _total_roads, _total_vertices])
	print("PASS: BUILDINGS packs=%d buildings=%d vertices=%d" % [_expected, _total_buildings, _building_vertices])
	if not _measure_path.is_empty():
		_measure_frames()
	_label.text = "PASS  ROADS+BUILDINGS\npacks built: %d\nroads: %d\nvertices: %d\nbuildings: %d\nbuilding vertices: %d" % [_expected, _total_roads, _total_vertices, _total_buildings, _building_vertices]
	_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))


## Buildings (step 4.4.2): extrude this pack's footprints to height_mm with
## building_mesh.gd, flat shaded colour, added on the main thread. Vertices
## are metres relative to origin_mm, the same origin the roads use, so the
## instance sits at the scene origin. Culling is disabled because footprint
## winding varies by source, so wall faces can point either way.
func _build_buildings(pack_id: String, records: Array, origin_mm: Array) -> void:
	var origin_v2 := Vector2(float(origin_mm[0]), float(origin_mm[1]))
	var mesh: ArrayMesh = BuildingMesh.build_buildings(records, origin_v2)
	if mesh.get_surface_count() == 0:
		_problems.append("pack %s buildings produced no mesh" % pack_id)
		return
	var verts: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	_total_buildings += records.size()
	_building_vertices += verts.size()
	var instance := MeshInstance3D.new()
	instance.name = "Buildings_" + pack_id
	instance.mesh = mesh
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.78, 0.66, 0.52)
	mat.roughness = 1.0
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	instance.material_override = mat
	$Roads.add_child(instance)
	print("buildings built: %s buildings=%d vertices=%d" % [pack_id, records.size(), verts.size()])


## Frame check (step 4.5.1): after the PASS lines, time 300 process frames
## and write every frame time plus worst/average to _measure_path. The run
## ends with quit(0); without --measure-frames this never runs and the
## shot.sh capture path is unchanged. Rough sandbox check only; the bench
## phase 14 (docs/PERFORMANCE.md).
func _measure_frames() -> void:
	var worst := 0.0
	var total := 0.0
	var lines: Array = []
	lines.append("display=%s" % DisplayServer.get_name())
	var prev := Time.get_ticks_usec()
	for i in 300:
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		var ms := float(now - prev) / 1000.0
		prev = now
		worst = maxf(worst, ms)
		total += ms
		lines.append("frame %d %.3f ms" % [i, ms])
	var avg := total / 300.0
	lines.append("frames=300 worst_ms=%.3f avg_ms=%.3f" % [worst, avg])
	var file := FileAccess.open(_measure_path, FileAccess.WRITE)
	if file == null:
		_fail("cannot write frame file " + _measure_path)
		return
	file.store_string("\n".join(PackedStringArray(lines)) + "\n")
	file.close()
	print("FRAME CHECK frames=300 worst_ms=%.3f avg_ms=%.3f file=%s" % [worst, avg, _measure_path])
	get_tree().quit(0)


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
