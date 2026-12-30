extends Node3D
## PilotStreamed (steps 4.4.1/4.4.2/5.3.4): stream the packs near the pilot
## centre, build their roads and buildings, and put DTM1 terrain under them.
##
## Coordinates are metres relative to FloatingOrigin: east is +X, north is -Z,
## and Y is up. Terrain tiles are selected by overlap with the loaded packs;
## their bounds and heights come from the DTM headers, not from tile names.
## Production tiles come from out/terrain/pilot. The synthetic D-016 fixture
## lives separately in out/terrain/test/pilot so CI never overwrites real data.
##
## Terrain meshes are built on a WorkerThreadPool task and added on the main
## thread. Road workers receive a read-only terrain dictionary and sample both
## ribbon edges bilinearly. PASS: TERRAIN is printed only after every road
## vertex found a loaded tile, alongside the existing ROADS/BUILDINGS proofs.

const Reader := preload("res://world/streaming/dcp1_reader.gd")
const PackIndex := preload("res://world/streaming/pack_index.gd")
const KeepNear := preload("res://world/streaming/keep_near.gd")
const FloatingOrigin := preload("res://world/streaming/floating_origin.gd")
const BuildingMesh := preload("res://world/buildings/building_mesh.gd")
const Heightfield := preload("res://world/terrain/heightfield.gd")
const WaterMesh := preload("res://world/water/water_mesh.gd")
const Sidewalk := preload("res://world/roads/sidewalk.gd")
const Attribution := preload("res://world/streaming/attribution.gd")
# Roads node ($Roads in the scene) carries world/roads/road_mesh.gd.

const WATER_GEOJSON_RELATIVE := "../data/clean/water.geojson"

const PACKS_RELATIVE := "../out/packs/pilot"
const TERRAIN_RELATIVE := "../out/terrain/pilot"
const TERRAIN_TEST_RELATIVE := "../out/terrain/test/pilot"
const FRAMES_RELATIVE := "../reports/frames_sandbox.txt"
const GEOMETRY_MARGIN_MM := 20_000  # covers the widest road ribbon at record edges

var _label: Label
var _expected := 0
var _finished := 0
var _total_roads := 0
var _total_vertices := 0
var _total_buildings := 0
var _building_packs := 0
var _water_polygons := 0
var _water_built := false
var _water_plane: MeshInstance3D
var _terrain: Dictionary = {"tiles": []}
var _terrain_tiles := 0
var _terrain_vertices := 0
var _terrain_source := ""
var _total_terrain_samples := 0
var _total_terrain_misses := 0
var _frame_times_ms: Array = []
var _problems: Array = []
## Off by default. The frame probe (6.7.2) turns it on so kerbs and footways
## are part of the measured frame; the pilot picture is unchanged when it is off.
var kerbs_on := false
var _kerb_nodes := 0
## Emitted once PASS: ROADS is printed (every pack built and checked).
signal streamed_ready


func _ready() -> void:
	_label = $UI/Label
	Attribution.add_to(self)
	_setup_camera()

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
	var bounds_by_id: Dictionary = {}
	for info in PackIndex.packs(manifest):
		bounds_by_id[String(info["id"])] = info["bounds_mm"]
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
	_add_water_plane(west, east, south, north, origin.origin_mm)
	_build_water_polygons(origin.origin_mm)

	var streamer := KeepNear.new()
	var changes := streamer.update(centre_mm, manifest)
	if changes["load"].is_empty():
		_fail("keep-near loaded no packs at the pilot centre")
		return

	# Read each selected pack once. Terrain selection includes the actual road
	# and building records: a centre-line can extend beyond its pack rectangle.
	var loaded_packs: Array = []
	for pack_id in changes["load"]:
		var pack: Dictionary = Reader.read_pack(packs_dir.path_join(String(pack_id) + ".dcp"))
		if pack.is_empty():
			_problems.append("pack %s did not read" % String(pack_id))
			continue
		loaded_packs.append({
			"id": String(pack_id),
			"pack": pack,
			"bounds_mm": bounds_by_id.get(String(pack_id), []),
		})
	if not _load_terrain(loaded_packs, origin.origin_mm):
		return

	var roads_node = $Roads
	roads_node.build_finished.connect(_on_roads_finished)
	for entry in loaded_packs:
		var pack_id := String(entry["id"])
		var pack: Dictionary = entry["pack"]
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
		if roads_node.request_roads(String(pack_id), records, origin.origin_mm, _terrain) < 0:
			_fail("WorkerThreadPool refused roads for " + String(pack_id))
			return
		if kerbs_on:
			var kerb_node := Sidewalk.build_mesh_sync(records, origin.origin_mm, _terrain)
			kerb_node.name = "Kerbs_" + String(pack_id)
			add_child(kerb_node)
			_kerb_nodes += 1

	if _total_buildings > 0:
		print("PASS: BUILDINGS packs=%d buildings=%d" % [_building_packs, _total_buildings])
	else:
		_problems.append("no loaded pack near the centre has buildings")

	if _water_built:
		print("PASS: WATER polygons=%d" % _water_polygons)
	else:
		push_warning("water: no water polygons built (geojson absent or empty); plane shown")

	if _expected == 0:
		_fail("no loaded pack near the centre has roads (synthetic set: roads sit in %s)" % str(changes["load"]))
		return
	_label.text = "building %d pack(s) of roads over %d terrain tile(s)..." % [_expected, _terrain_tiles]


func _on_roads_finished(pack_id: String, _mesh_instance: MeshInstance3D, stats: Dictionary) -> void:
	_finished += 1
	_total_roads += int(stats.get("road_count", 0))
	_total_vertices += int(stats.get("vertex_count", 0))
	_total_terrain_samples += int(stats.get("terrain_samples", 0))
	_total_terrain_misses += int(stats.get("terrain_misses", 0))
	print("roads built: %s roads=%d vertices=%d terrain_samples=%d terrain_misses=%d" % [pack_id, int(stats.get("road_count", 0)), int(stats.get("vertex_count", 0)), int(stats.get("terrain_samples", 0)), int(stats.get("terrain_misses", 0))])
	if _finished < _expected:
		return
	if not _problems.is_empty() or _total_roads == 0 or _total_vertices == 0:
		_fail("finished with problems=%s roads=%d vertices=%d" % [str(_problems), _total_roads, _total_vertices])
		return
	if _terrain_tiles == 0 or _total_terrain_samples == 0:
		_fail_terrain("no road vertices sampled the loaded terrain")
		return
	if _total_terrain_misses != 0:
		_fail_terrain("%d road vertices were outside the loaded terrain" % _total_terrain_misses)
		return
	print("PASS: TERRAIN tiles=%d vertices=%d road_samples=%d source=%s" % [_terrain_tiles, _terrain_vertices, _total_terrain_samples, _terrain_source])
	print("PASS: ROADS packs=%d roads=%d vertices=%d" % [_expected, _total_roads, _total_vertices])
	if kerbs_on:
		print("KERBS packs=%d" % _kerb_nodes)
	streamed_ready.emit()
	_label.text = "PASS  ROADS + TERRAIN\npacks built: %d\nroads: %d\nvertices: %d\nterrain tiles: %d\nroad samples: %d" % [_expected, _total_roads, _total_vertices, _terrain_tiles, _total_terrain_samples]
	_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))


## Load only DTM tiles overlapping the selected packs or their actual road and
## building geometry. Real tiles win when present; otherwise use the explicitly
## synthetic CI fixture.
func _load_terrain(loaded_packs: Array, origin_mm: Array) -> bool:
	var terrain_dir := _terrain_directory()
	if terrain_dir.is_empty():
		_fail_terrain("no DTM1 tiles in out/terrain/pilot or out/terrain/test/pilot")
		return false
	var wanted_bounds: Array = []
	for entry in loaded_packs:
		var pack: Dictionary = entry.get("pack", {})
		var pack_bounds: Array = entry.get("bounds_mm", [])
		var geometry_bounds := _geometry_bounds(pack, pack_bounds)
		if geometry_bounds.size() == 4:
			wanted_bounds.append(geometry_bounds)
	if wanted_bounds.is_empty():
		_fail_terrain("no readable pack geometry for terrain selection")
		return false

	var dir := DirAccess.open(terrain_dir)
	if dir == null:
		_fail_terrain("cannot open terrain directory " + terrain_dir)
		return false
	var selected: Array = []
	dir.list_dir_begin()
	var file_name := dir.get_next()
	while file_name != "":
		if file_name.ends_with(".dtm"):
			var tile: Dictionary = Heightfield.read_dtm(terrain_dir.path_join(file_name))
			if tile.is_empty():
				dir.list_dir_end()
				_fail_terrain("could not read DTM1 tile " + file_name)
				return false
			var header: Dictionary = tile.get("header", {})
			var bounds: Dictionary = header.get("bounds_mm", {})
			if _overlaps_any(bounds, wanted_bounds):
				selected.append(tile)
		file_name = dir.get_next()
	dir.list_dir_end()
	if selected.is_empty():
		_fail_terrain("no terrain tiles overlap the loaded packs in " + terrain_dir)
		return false

	var box: Dictionary = {"result": null}
	var task_id := WorkerThreadPool.add_task(
		_terrain_worker.bind(selected, origin_mm.duplicate(), box), false, "pilot-terrain")
	if task_id < 0:
		_fail_terrain("WorkerThreadPool refused the terrain task")
		return false
	# The scene shot waits 60 frames; build the small tile set before the first
	# capture so the picture cannot race a partially loaded ground.
	WorkerThreadPool.wait_for_task_completion(task_id)
	var raw_result: Variant = box.get("result")
	if typeof(raw_result) != TYPE_DICTIONARY:
		_fail_terrain("terrain worker returned no result")
		return false
	var result: Dictionary = raw_result
	var items: Array = result.get("items", [])
	if items.size() != selected.size():
		_fail_terrain("terrain worker built %d of %d tiles" % [items.size(), selected.size()])
		return false

	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.42, 0.5, 0.34)
	material.roughness = 0.95
	for item in items:
		var arrays: Dictionary = item.get("arrays", {})
		if int(arrays.get("vertex_count", 0)) <= 0:
			_fail_terrain("terrain tile %s built no vertices" % String(item.get("tile_id", "?")))
			return false
		var mesh := Heightfield.make_mesh(arrays)
		if mesh.get_surface_count() != 1:
			_fail_terrain("terrain tile %s has %d mesh surfaces" % [String(item.get("tile_id", "?")), mesh.get_surface_count()])
			return false
		var instance := MeshInstance3D.new()
		instance.name = "Terrain_" + String(item.get("tile_id", "?"))
		instance.mesh = mesh
		instance.material_override = material
		var centre: Array = item.get("centre", [0.0, 0.0])
		instance.position = Vector3(float(centre[0]), 0.0, -float(centre[1]))
		$Terrain.add_child(instance)
		_terrain["tiles"].append({
			"bounds": item.get("bounds", []),
			"columns": int(item.get("columns", 0)),
			"rows": int(item.get("rows", 0)),
			"heights": item.get("heights", PackedFloat32Array()),
		})
		_terrain_tiles += 1
		_terrain_vertices += int(arrays.get("vertex_count", 0))
	_terrain_source = terrain_dir
	print("TERRAIN: source=%s tiles=%d vertices=%d" % [_terrain_source, _terrain_tiles, _terrain_vertices])
	return true


## Pure worker entry point. Bounds are converted to floating-origin-local
## metres using integer subtraction before any float conversion.
static func _terrain_worker(tiles: Array, origin_mm: Array, box: Dictionary) -> void:
	var items: Array = []
	for tile in tiles:
		var header: Dictionary = tile.get("header", {})
		var bounds: Dictionary = header.get("bounds_mm", {})
		if not bounds.has("west") or not bounds.has("south") or not bounds.has("east") or not bounds.has("north"):
			continue
		var west := int(bounds["west"])
		var south := int(bounds["south"])
		var east := int(bounds["east"])
		var north := int(bounds["north"])
		if east <= west or north <= south:
			continue
		var relative := [
			float(west - int(origin_mm[0])) / 1000.0,
			float(south - int(origin_mm[1])) / 1000.0,
			float(east - int(origin_mm[0])) / 1000.0,
			float(north - int(origin_mm[1])) / 1000.0,
		]
		var centre := [(relative[0] + relative[2]) * 0.5, (relative[1] + relative[3]) * 0.5]
		items.append({
			"tile_id": String(header.get("tile_id", "?")),
			"arrays": Heightfield.build_arrays_from_dtm(tile),
			"bounds": relative,
			"centre": centre,
			"columns": int(header.get("columns", 0)),
			"rows": int(header.get("rows", 0)),
			"heights": tile.get("heights", PackedFloat32Array()),
		})
	box["result"] = {"items": items}


func _terrain_directory() -> String:
	var root := ProjectSettings.globalize_path("res://")
	var real_dir := root.path_join(TERRAIN_RELATIVE).simplify_path()
	if _directory_has_dtm(real_dir):
		return real_dir
	var test_dir := root.path_join(TERRAIN_TEST_RELATIVE).simplify_path()
	if _directory_has_dtm(test_dir):
		return test_dir
	return ""


func _directory_has_dtm(path: String) -> bool:
	var dir := DirAccess.open(path)
	if dir == null:
		return false
	dir.list_dir_begin()
	var file_name := dir.get_next()
	while file_name != "":
		if file_name.ends_with(".dtm"):
			dir.list_dir_end()
			return true
		file_name = dir.get_next()
	dir.list_dir_end()
	return false


## Enclose a pack and all of its record coordinates. The margin covers half of
## the widest road ribbon; using the enclosing rectangle also covers segments
## whose intermediate points cross tiles that contain neither endpoint.
func _geometry_bounds(pack: Dictionary, pack_bounds: Array) -> Array:
	if pack_bounds.size() != 4:
		return []
	var result := pack_bounds.duplicate()
	for kind in ["road", "building"]:
		var records: Array = pack.get(kind, [])
		for record in records:
			var xy: Array = record.get("xy", [])
			for pair in xy:
				if pair.size() < 2:
					continue
				var x := int(pair[0])
				var y := int(pair[1])
				result[0] = mini(int(result[0]), x - GEOMETRY_MARGIN_MM)
				result[1] = mini(int(result[1]), y - GEOMETRY_MARGIN_MM)
				result[2] = maxi(int(result[2]), x + GEOMETRY_MARGIN_MM)
				result[3] = maxi(int(result[3]), y + GEOMETRY_MARGIN_MM)
	return result


func _overlaps_any(bounds: Dictionary, pack_bounds: Array) -> bool:
	if not bounds.has("west") or not bounds.has("south") or not bounds.has("east") or not bounds.has("north"):
		return false
	var west := int(bounds["west"])
	var south := int(bounds["south"])
	var east := int(bounds["east"])
	var north := int(bounds["north"])
	for pack_bound in pack_bounds:
		var b: Array = pack_bound
		if west <= int(b[2]) and east >= int(b[0]) and south <= int(b[3]) and north >= int(b[1]):
			return true
	return false


func _setup_camera() -> void:
	var camera: Camera3D = $Camera
	camera.position = Vector3(0, 750, 700)
	camera.look_at(Vector3(0, 0, -200), Vector3.UP)


## Step 5.4.1: a flat, semi-transparent sea-level (0 m) water plane over the
## loaded pilot packs, so the low ground (Potomac, Tidal Basin, harbour) reads
## as water. The bounds are the union of the pack bounds in EPSG:32618 mm;
## x = east, z = -north, as in road_mesh.gd. The plane sits at the intended
## water height (WaterMesh.WATER_HEIGHT_M, 0 m): the old 2 cm offset put the
## fallback plane above the polygon tops and drew over them. When polygons
## are built the plane is hidden (see _build_water_polygons), so the two
## surfaces never sit coplanar. OSM water polygons are step 5.4.2.
func _add_water_plane(west: int, east: int, south: int, north: int, origin_mm: Array) -> void:
	var size_x := float(east - west) / 1000.0
	var size_z := float(north - south) / 1000.0
	var centre_x := (float((west + east) / 2) - float(origin_mm[0])) / 1000.0
	var centre_z := -((float((south + north) / 2) - float(origin_mm[1])) / 1000.0)
	var water := MeshInstance3D.new()
	water.name = "SeaLevelWater"
	var plane := PlaneMesh.new()
	plane.size = Vector2(size_x, size_z)
	water.mesh = plane
	water.position = Vector3(centre_x, WaterMesh.WATER_HEIGHT_M, centre_z)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.10, 0.30, 0.55, 0.55)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.2
	water.material_override = mat
	add_child(water)
	_water_plane = water


## Step 5.4.3: draw the water from OSM polygons (data/clean/water.geojson,
## step 5.4.2) on top of the sea-level plane. The polygon mesh replaces the
## plane where polygons exist. The geojson is runner-produced and may be absent
## in a sandbox, so a missing file is skipped (the plane still shows). On a
## runner with the geojson present, the polygon mesh is built and PASS: WATER
## is printed.
func _build_water_polygons(origin_mm: Array) -> void:
	var path := ProjectSettings.globalize_path("res://").path_join(WATER_GEOJSON_RELATIVE).simplify_path()
	if not FileAccess.file_exists(path):
		push_warning("water_mesh: " + path + " absent; sea-level plane shown, polygons deferred")
		return
	# load_water takes the origin in METRES (to_utm18n returns metres). Passing
	# origin_mm here put every ring billions of metres away (5.4.3 bug).
	var origin := Vector2(float(origin_mm[0]) / 1000.0, float(origin_mm[1]) / 1000.0)
	var rings := WaterMesh.load_water(path, origin)
	if rings.is_empty():
		push_warning("water_mesh: no water polygons in " + path)
		return
	for ring in rings:
		for p in ring:
			if absf(p.x) > 200000.0 or absf(p.z) > 200000.0:
				push_warning("water_mesh: a ring lies more than 200 km from the origin; check the origin units")
				break
	var arrays := WaterMesh.build_arrays(rings)
	if int(arrays.get("vertex_count", 0)) == 0:
		push_warning("water_mesh: water polygons produced no geometry")
		return
	var instance := MeshInstance3D.new()
	instance.name = "WaterPolygons"
	instance.mesh = WaterMesh.make_mesh(arrays)
	instance.material_override = _make_water_material()
	add_child(instance)
	_water_polygons = rings.size()
	_water_built = true
	# The polygons replace the fallback plane (this function's contract above):
	# hide it so it cannot draw over the polygon tops or z-fight them at the
	# same height. Trade-off, stated for review: low ground with no polygon
	# then shows terrain instead of plane-blue until/unless polygons cover it.
	if _water_plane != null:
		_water_plane.visible = false


## A semi-transparent water material matching the plane (5.4.1).
func _make_water_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.10, 0.30, 0.55, 0.7)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.2
	return mat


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


func _fail_terrain(message: String) -> void:
	_problems.append(message)
	print("FAIL: TERRAIN " + message)
	_label.text = "FAIL  TERRAIN\n" + message
	_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
	get_tree().quit(2)
