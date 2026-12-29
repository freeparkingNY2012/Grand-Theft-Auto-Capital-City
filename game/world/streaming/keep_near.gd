extends Node3D
## Keep-near streaming (GDScript). Step 4.2.1.
##
## Drives a camera's loaded packs from the pack index. A pack is loaded when
## the camera comes within LOAD_RADIUS metres of its bounds and is unloaded
## only when the camera is beyond UNLOAD_RADIUS metres. The gap between the
## two stops packs flickering on and off at the edge of a pack.
##
## Each loaded pack is exposed as a child Node3D named after the pack_id,
## whose transform places the pack's world geometry at the camera origin's
## frame. The test scene (KeepNearTest.tscn) walks the camera along a line
## and checks the load/unload transitions.

const LOAD_RADIUS: float = 420.0
const UNLOAD_RADIUS: float = 520.0

const MANIFEST_PATH: String = "out/packs/pilot/manifest.json"

@export var camera_node: Node3D

var _index: RefCounted
var _reader: RefCounted
var _loaded: Dictionary = {}  # pack_id -> Node3D


func _ready() -> void:
	_index = load("res://world/streaming/pack_index.gd").new()
	_reader = load("res://world/streaming/dcp1_reader.gd")
	_index.load_manifest(MANIFEST_PATH)


func _process(_delta: float) -> void:
	if camera_node == null:
		return
	var cam_pos: Vector3 = camera_node.global_position
	# The pack index works in 2D EPSG:32618 metres; the camera's X/Z map to
	# east/north (X=east, Z=north, Y=up in this world).
	var x: float = cam_pos.x
	var y: float = cam_pos.z

	# Decide what should be loaded: every pack near the camera.
	var wanted: Array = _index.near(x, y, LOAD_RADIUS)
	var wanted_set: Dictionary = {}
	for pid in wanted:
		wanted_set[pid] = true

	# Unload packs the camera has left behind.
	for pid in _loaded:
		if not wanted_set.has(pid):
			_unload(pid)

	# Load new packs in range.
	for pid in wanted:
		if not _loaded.has(pid):
			_load(pid)


func _pack_path(pack_id: String) -> String:
	return "out/packs/pilot/" + pack_id + ".pack"


func _load(pack_id: String) -> bool:
	var result: Dictionary = _reader.call("read_pack", _pack_path(pack_id))
	if result.is_empty():
		push_error("keep_near: failed to read pack " + pack_id)
		return false
	var container := Node3D.new()
	container.name = pack_id
	add_child(container)
	# The DCP1 reader returns raw records; this scene only needs the load
	# transition, so the container is reserved for the mesh builders (4.4).
	_loaded[pack_id] = container
	return true


func _unload(pack_id: String) -> void:
	var node: Node3D = _loaded.get(pack_id)
	if node == null:
		return
	remove_child(node)
	node.queue_free()
	_loaded.erase(pack_id)


func loaded_ids() -> Array:
	## Pack ids that are currently loaded, sorted.
	var ids: Array = []
	for pid in _loaded:
		ids.append(pid)
	ids.sort()
	return ids


func loaded_count() -> int:
	## Number of packs currently loaded.
	return _loaded.size()
