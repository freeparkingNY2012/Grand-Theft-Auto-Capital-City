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
const WaterPlane := preload("res://world/water/water_plane.gd")  # step 5.4.1
const WaterMesh := preload("res://world/water/water_mesh.gd")  # step 5.4.3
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

	# Overall WGS84 bounds (centre for the water polygon conversion, 5.4.3).
	# Per-pack bounds_wgs84 ride in the manifest next to bounds_mm.
	var geo_west := 1.0e9
	var geo_south := 1.0e9
	var geo_east := -1.0e9
	var geo_north := -1.0e9
	var have_geo := false
	var packs_table: Dictionary = manifest.get("packs", {})
	for entry in packs_table.values():
		if typeof(entry) != TYPE_DICTIONARY:
			continue
		var gb: Dictionary = entry.get("bounds_wgs84", {})
		if gb.is_empty():
			continue
		geo_west = minf(geo_west, float(gb.get("west", 1.0e9)))
		geo_east = maxf(geo_east, float(gb.get("east", -1.0e9)))
		geo_south = minf(geo_south, float(gb.get("south", 1.0e9)))
		geo_north = maxf(geo_north, float(gb.get("north", -1.0e9)))
		have_geo = true
	var centre_lonlat := Vector2((geo_west + geo_east) * 0.5, (geo_south + geo_north) * 0.5)

	var origin := FloatingOrigin.new()
	origin.update(centre_mm)  # origin_mm now equals centre_mm

	# Step 5.4.1: sea-level water plane over the whole pilot bounds. With
	# no terrain yet (5.3.4) it lies just over the placeholder ground plane;
	# the Potomac/Tidal Basin polygons arrive in 5.4.3.
	var water_extents := WaterPlane.extent_m([west, south, east, north], origin.origin_mm)
	var water_size: Vector2 = water_extents["size_m"]
	var water_centre: Vector2 = water_extents["centre_m"]
	var water: MeshInstance3D = WaterPlane.make_water_plane([west, south, east, north], origin.origin_mm)
	if water == null:
		_problems.append("water plane bounds degenerate: %dx%d mm" % [east - west, north - south])
	else:
		add_child(water)
		print("PASS: WATER_PLANE size_m=%.1fx%.1f centre_m=(%.1f, %.1f) y=%.2f" % [
			water_size.x, water_size.y, water_centre.x, water_centre.y, WaterPlane.WATER_Y_M])

	# Step 5.4.3: water polygons over the plane where polygon data exists.
	_add_water_polygons(origin.origin_mm, centre_lonlat, have_geo)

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


## Step 5.4.3: load the water polygons and draw them over the plane.
## Real data wins: data/clean/water.geojson (written by the data-pilot
## runner, step 5.4.2) when present in the workspace; otherwise the
## labelled synthetic fixture under game/tests/fixtures, so the check
## still runs on CI's synthetic packs (D-016). No file or no drawable
## rings prints a notice only — the plane stays the water surface.
func _add_water_polygons(origin_mm: Array, centre_lonlat: Vector2, have_centre: bool) -> void:
	if not have_centre:
		print("water polygons: no bounds_wgs84 in manifest, skipped (plane only)")
		return
	var real_path := ProjectSettings.globalize_path("res://").path_join("../data/clean/water.geojson").simplify_path()
	var path := ""
	var source := ""
	if FileAccess.file_exists(real_path):
		path = real_path
		source = "data/clean/water.geojson"
	elif FileAccess.file_exists("res://tests/fixtures/water_fixture.geojson"):
		path = "res://tests/fixtures/water_fixture.geojson"
		source = "synthetic-fixture"
	else:
		print("water polygons: no geojson found, plane only")
		return
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		print("water polygons: cannot open %s, plane only" % source)
		return
	var doc: Variant = JSON.parse_string(file.get_as_text())
	file.close()
	if typeof(doc) != TYPE_DICTIONARY:
		print("water polygons: %s is not a JSON object, plane only" % source)
		return
	var rings := WaterMesh.rings_mm_from_geojson(doc, centre_lonlat, origin_mm)
	var arrays := WaterMesh.build_arrays(rings, origin_mm)
	if int(arrays.get("triangle_count", 0)) == 0:
		print("water polygons: no drawable rings from %s (rings=%d skipped=%d), plane only" % [
			source, rings.size(), int(arrays.get("skipped", 0))])
		return
	var instance := MeshInstance3D.new()
	instance.name = "WaterPolygons"
	instance.mesh = WaterMesh.make_mesh(arrays)
	instance.material_override = WaterMesh.make_material()
	add_child(instance)
	print("PASS: WATER polygons=%d triangles=%d skipped=%d source=%s" % [
		int(arrays["polygon_count"]), int(arrays["triangle_count"]),
		int(arrays["skipped"]), source])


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
