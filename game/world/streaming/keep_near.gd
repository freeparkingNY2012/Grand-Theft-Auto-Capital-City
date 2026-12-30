extends RefCounted
## Keep-near streaming with hysteresis (step 4.2.1).
##
## A pack is loaded when the camera is within LOAD_MM of it and unloaded only
## when the camera is further than DROP_MM away. The 100 m gap between the two
## radii is what stops a pack flickering on and off when the camera sits on its
## edge: once loaded, a pack survives until the camera is clearly outside.
##
## Usage:
##     var streamer := KeepNear.new()
##     var changes := streamer.update(camera_mm, index)   # every frame
##     changes["load"]    # PackedStringArray of pack ids to build
##     changes["unload"]  # PackedStringArray of pack ids to free
##
## The decision is a distance to the pack rectangle (pack_index.distance_to_pack_mm),
## so a pack next door is "near" as soon as the camera closes on its edge.

const PackIndex := preload("res://world/streaming/pack_index.gd")

const LOAD_MM := 420_000  # 420 m
const DROP_MM := 520_000  # 520 m

var _loaded: Dictionary = {}
var _tiles_loaded: Dictionary = {}


## Apply one camera position. Returns {"load", "unload", "loaded"}.
func update(camera_mm: Array, index: Dictionary) -> Dictionary:
	var loads := PackedStringArray()
	var drops := PackedStringArray()
	for info in PackIndex.packs(index):
		var pack_id := String(info["id"])
		var distance := PackIndex.distance_to_pack_mm(info["bounds_mm"], camera_mm)
		if not _loaded.has(pack_id):
			if distance <= LOAD_MM:
				_loaded[pack_id] = true
				loads.append(pack_id)
		elif distance > DROP_MM:
			_loaded.erase(pack_id)
			drops.append(pack_id)
	return {"load": loads, "unload": drops, "loaded": loaded_ids()}


## D-057 step C (tile trigger): the same 420 m load and 520 m drop rule for live
## tiles. tiles is an Array of {"id": String, "bounds_mm": [west, south, east, north]}.
## Returns {"load", "unload", "loaded"} with tile ids. Packs and tiles are tracked apart.
func update_tiles(camera_mm: Array, tiles: Array) -> Dictionary:
	var loads := PackedStringArray()
	var drops := PackedStringArray()
	for info in tiles:
		var tile_id := String(info["id"])
		var distance := PackIndex.distance_to_pack_mm(info["bounds_mm"], camera_mm)
		if not _tiles_loaded.has(tile_id):
			if distance <= LOAD_MM:
				_tiles_loaded[tile_id] = true
				loads.append(tile_id)
		elif distance > DROP_MM:
			_tiles_loaded.erase(tile_id)
			drops.append(tile_id)
	return {"load": loads, "unload": drops, "loaded": tiles_loaded_ids()}


func tiles_loaded_ids() -> PackedStringArray:
	var ids := PackedStringArray()
	for tile_id in _tiles_loaded.keys():
		ids.append(String(tile_id))
	ids.sort()
	return ids


func loaded_ids() -> PackedStringArray:
	var ids := PackedStringArray()
	for pack_id in _loaded.keys():
		ids.append(String(pack_id))
	ids.sort()
	return ids


func is_loaded(pack_id: String) -> bool:
	return _loaded.has(pack_id)


func unload_all() -> PackedStringArray:
	var ids := loaded_ids()
	_loaded.clear()
	return ids
