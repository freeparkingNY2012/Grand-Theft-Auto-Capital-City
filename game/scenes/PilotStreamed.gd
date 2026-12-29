extends Node3D
## PilotStreamed scene (steps 4.4.1-4.4.2). Streams the pilot packs near the
## launch point through the Phase 4 streamer pieces: the pack index finds
## packs, keep_near decides what stays loaded, the DCP1 reader reads them,
## and road/building meshes are built off-thread and added to the scene.
##
## Launch point: pilot centre (-77.026, 38.892). Origin is set to the pilot
## bounds SW corner from config/pilot.yaml values (-77.053, 38.883) so
## local coordinates stay small.
##
## Packs directory: out/packs/pilot at the repository root. When it is
## absent (data not downloaded here), prints a clear message and shows the
## message in the Label instead of erroring.
##
## Meshes are built asynchronously; the scene prints a PASS line once both
## the Roads and Buildings nodes exist and have triangles, for tools/shot.sh.

const Dcp1Reader := preload("res://world/streaming/dcp1_reader.gd")
const PackIndex := preload("res://world/streaming/pack_index.gd")
const KeepNear := preload("res://world/streaming/keep_near.gd")
const RoadMesh := preload("res://world/roads/road_mesh.gd")
const BuildingMesh := preload("res://world/buildings/building_mesh.gd")

const ORIGIN_LON := -77.053
const ORIGIN_LAT := 38.883
const LAUNCH_LON := -77.026
const LAUNCH_LAT := 38.892
const PACKS_RELATIVE := "../out/packs/pilot"

var _keep_near = null
var _road_records: Array = []
var _building_records: Array = []
var _packs_to_load: Array = []
var _pending_meshes := 0
var _nodes_seen := 0


func _ready() -> void:
	var label: Label = $UI/Label
	_keep_near = KeepNear.new()
	var pack_dir := ProjectSettings.globalize_path("res://").path_join(PACKS_RELATIVE).simplify_path()
	var grid: Array = PackIndex.load_grid(PackIndex.default_grid_path())
	var manifest: Dictionary = PackIndex.load_manifest(PackIndex.default_manifest_path())
	var ids: Array = PackIndex.pack_ids_near(LAUNCH_LON, LAUNCH_LAT, 420.0, grid, manifest)
	# Debug fallback: when compile has not run (empty manifest) but pack
	# files exist on disk, still stream what is there.
	if ids.is_empty():
		ids = PackIndex.pack_ids_near(LAUNCH_LON, LAUNCH_LAT, 420.0, grid, {})
		ids = ids.filter(func(pid: String) -> bool: return FileAccess.file_exists(pack_dir.path_join(pid + ".dcp")))
	if ids.is_empty():
		var msg := "no pilot packs in %s\nrun compile first (step 3.4.1)" % pack_dir
		print("STREAMER: " + msg)
		label.text = msg
		label.add_theme_color_override("font_color", Color(1.0, 0.75, 0.4))
		return
	_packs_to_load = ids
	label.text = "streaming packs: " + str(ids)
	for pid_v in ids:
		var pid := String(pid_v)
		var centre := _pack_centre(pid, grid)
		var result: Dictionary = Dcp1Reader.read_pack(pack_dir.path_join(pid + ".dcp"))
		if result.is_empty():
			continue
		var recs: Dictionary = result.get("records", {})
		_road_records.append_array(recs.get("road", []))
		_building_records.append_array(recs.get("building", []))
		_keep_near.update(_local_centre(centre), {pid: _local_centre(centre)})
	if _road_records.is_empty() and _building_records.is_empty():
		label.text = "packs near launch are empty: " + str(ids)
		return
	_pending_meshes = 2
	_building_records_to_mesh()
	_road_records_to_mesh()
	# Poll for the async nodes (built on worker threads) to appear, then
	# report readiness once, for tools/shot.sh output.
	_poll_async_nodes()


func _pack_centre(pack_id: String, grid: Array) -> Vector2:
	for row in grid:
		var r: Dictionary = row
		if String(r.get("pack_id", "")) == pack_id:
			return Vector2((float(r["west"]) + float(r["east"])) * 0.5, (float(r["south"]) + float(r["north"])) * 0.5)
	return Vector2(LAUNCH_LON, LAUNCH_LAT)


func _local_centre(lonlat: Vector2) -> Vector3:
	return RoadMesh.lonlat_to_local(lonlat.x, lonlat.y, ORIGIN_LON, ORIGIN_LAT)


func _road_records_to_mesh() -> void:
	var builder = RoadMesh.new()
	builder.build_roads_async(self, _road_records, ORIGIN_LON, ORIGIN_LAT)


func _building_records_to_mesh() -> void:
	var builder = BuildingMesh.new()
	builder.build_buildings_async(self, _building_records, ORIGIN_LON, ORIGIN_LAT)


func _poll_async_nodes() -> void:
	while _nodes_seen < 2:
		await get_tree().process_frame
		_nodes_seen = 0
		for child in get_children():
			if child is MeshInstance3D:
				_nodes_seen += 1
		if _nodes_seen >= 2:
			var roads_node: MeshInstance3D = get_node_or_null("Roads")
			var buildings_node: MeshInstance3D = get_node_or_null("Buildings")
			var road_tris := 0
			var building_tris := 0
			if roads_node != null and roads_node.mesh != null:
				road_tris = roads_node.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX].size() / 3 \
					if not roads_node.mesh.surface_get_arrays(1).is_empty() else 0
			if buildings_node != null and buildings_node.mesh != null:
				building_tris = buildings_node.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX].size() / 3
			var label: Label = $UI/Label
			label.text = "roads %d buildings %d packs %s" % [_road_records.size(), _building_records.size(), str(_packs_to_load)]
			if road_tris > 0 and building_tris > 0:
				print("PASS: PilotStreamed shows roads (%d records, %d tris) and buildings (%d records, %d tris)" % [_road_records.size(), road_tris, _building_records.size(), building_tris])
			else:
				print("STREAMED: meshes built but a surface is empty (roads tris=%d buildings tris=%d)" % [road_tris, building_tris])
			return
