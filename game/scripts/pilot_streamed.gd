extends Node3D
## Streamed pilot scene (steps 4.4.1/4.4.2). Loads every pack listed in
## out/packs/pilot/manifest.json through the DCP1 reader, builds road
## ribbons on a WorkerThreadPool task and buildings on the main thread,
## and prints the record totals. tools/shot.sh renders it.
##
## Record xy is UTM 18N millimetres; meshes are built in local metres
## relative to each pack's minimum point and the instances are placed at
## (origin_mm/1000 - PILOT_OFFSET) so the scene sits near the origin.

const Reader := preload("res://world/streaming/dcp1_reader.gd")
const PackIndex := preload("res://world/streaming/pack_index.gd")
const Roads := preload("res://world/roads/road_mesh.gd")
const Buildings := preload("res://world/buildings/building_mesh.gd")

const PILOT_OFFSET := Vector3(322700.0, 0.0, 4305500.0)
const MANIFEST_RELATIVE := "../out/packs/pilot/manifest.json"


func _ready() -> void:
	var base := ProjectSettings.globalize_path("res://").simplify_path()
	var packs_dir := base.path_join("../out/packs/pilot").simplify_path()
	var manifest: Dictionary = PackIndex.load_manifest(base.path_join(MANIFEST_RELATIVE).simplify_path())
	if manifest.is_empty():
		push_error("pilot_streamed: no manifest; run python3 tools/pack/compile.py --pilot")
		return
	var road_mat := StandardMaterial3D.new()
	road_mat.albedo_color = Color(0.32, 0.32, 0.32)
	var building_mat := StandardMaterial3D.new()
	building_mat.albedo_color = Color(0.80, 0.68, 0.55)
	var total_roads := 0
	var total_buildings := 0
	for info in PackIndex.packs(manifest):
		var pack_id: String = info["id"]
		var path: String = packs_dir.path_join(pack_id + ".dcp")
		var pack: Dictionary = Reader.read_pack(path)
		if pack.is_empty():
			push_error("pilot_streamed: reader returned nothing for " + path)
			continue
		var origin := _origin_mm(pack)
		var roads: Array = pack.get("road", [])
		var buildings: Array = pack.get("building", [])
		total_roads += roads.size()
		total_buildings += buildings.size()
		if roads.is_empty() and buildings.is_empty():
			continue
		# A surface with empty arrays is an error in Godot (CI run 52605282437), so a
		# record type with no records is not built at all.
		if not roads.is_empty():
			var holder: Array = [null]
			var build := func() -> void:
				holder[0] = Roads.build_roads(roads, origin)
			var road_task := WorkerThreadPool.add_task(build)
			WorkerThreadPool.wait_for_task_completion(road_task)
			var road_mesh: ArrayMesh = holder[0]
			if road_mesh != null and road_mesh.get_surface_count() > 0:
				_add_mesh(road_mesh, road_mat, origin)
		if not buildings.is_empty():
			var building_mesh: ArrayMesh = Buildings.build_buildings(buildings, origin)
			if building_mesh.get_surface_count() > 0:
				_add_mesh(building_mesh, building_mat, origin)
	print("PILOT STREAMED: roads=%d buildings=%d" % [total_roads, total_buildings])


func _origin_mm(pack: Dictionary) -> Vector2:
	var minx := INF
	var miny := INF
	for rtype in ["road", "building"]:
		for record in pack.get(rtype, []):
			for point in record.get("xy", []):
				minx = minf(minx, float(point[0]))
				miny = minf(miny, float(point[1]))
	if is_inf(minx):
		return Vector2.ZERO
	return Vector2(minx, miny)


func _add_mesh(mesh: ArrayMesh, mat: Material, origin_mm: Vector2) -> void:
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = mat
	instance.position = Vector3(origin_mm.x / 1000.0, 0.0, origin_mm.y / 1000.0) - PILOT_OFFSET
	add_child(instance)
