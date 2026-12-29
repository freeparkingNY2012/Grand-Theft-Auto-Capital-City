extends Node3D
## Buildings node for PilotStreamed (step 4.4.2): extrudes each pack's
## building footprints to their heights as flat-colour prisms
## (building_mesh.gd). Mirrors world/roads/road_mesh.gd threading: the
## geometry maths runs on a WorkerThreadPool task, the ArrayMesh is made
## and the MeshInstance3D added to the tree here on the main thread when
## the task completes. Usage:
##
##     buildings.build_finished.connect(_on_buildings_done)
##     buildings.request_buildings("P_1_1", pack["building"], origin_mm)
##
## signal build_finished(pack_id, mesh_instance, stats)

signal build_finished(pack_id: String, mesh_instance: MeshInstance3D, stats: Dictionary)

const BuildingMesh := preload("res://world/buildings/building_mesh.gd")

var _pending: Dictionary = {}  # task_id -> {"pack_id", "box"}


## Queue one pack's buildings for extruding on a worker thread. Returns the
## WorkerThreadPool task id, or -1 when there is nothing to build.
func request_buildings(pack_id: String, records: Array, origin_mm: Array) -> int:
	if records.is_empty():
		return -1
	var box: Dictionary = {"result": null}
	var task_id := WorkerThreadPool.add_task(
		_build_entry.bind(records, origin_mm.duplicate(), box), false, "building_mesh:" + pack_id)
	_pending[task_id] = {"pack_id": pack_id, "box": box}
	return task_id


## Worker-thread entry point. Pure maths plus one write into the shared box;
## nothing here touches the scene tree.
static func _build_entry(records: Array, origin_mm: Array, box: Dictionary) -> void:
	var origin := Vector2(float(origin_mm[0]), float(origin_mm[1]))
	box["result"] = BuildingMesh.build_building_arrays(records, origin)


func _process(_delta: float) -> void:
	if _pending.is_empty():
		return
	for task_id in _pending.keys():
		if not WorkerThreadPool.is_task_completed(task_id):
			continue
		var info: Dictionary = _pending[task_id]
		var pack_id := String(info["pack_id"])
		_pending.erase(task_id)
		var arrays: Dictionary = info["box"]["result"]
		var mesh_instance := MeshInstance3D.new()
		mesh_instance.name = "Buildings_" + pack_id
		mesh_instance.mesh = BuildingMesh.make_mesh(arrays)
		var material := StandardMaterial3D.new()
		material.albedo_color = BuildingMesh.DEFAULT_COLOR
		material.roughness = 0.9
		mesh_instance.material_override = material
		add_child(mesh_instance)
		build_finished.emit(pack_id, mesh_instance, arrays)
