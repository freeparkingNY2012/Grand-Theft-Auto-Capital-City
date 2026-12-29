extends RefCounted
## Keep-near streaming decisions (step 4.2.1) with hysteresis.
##
## A pack loads when the camera comes within LOAD_RADIUS_M (420 m) of its
## centre and unloads only beyond UNLOAD_RADIUS_M (520 m). The 100 m gap
## stops packs flickering on and off while the camera sits near the edge
## of the load radius.
##
## Usage: one instance lives in the streamer. Each frame call
## update(camera_pos, centres) where centres maps pack_id -> world position
## (Vector3). It returns {"load": [...], "unload": [...]} pack ids whose
## state changed this call; the caller loads/unloads those packs.

const LOAD_RADIUS_M := 420.0
const UNLOAD_RADIUS_M := 520.0

var _loaded := {}


func is_loaded(pack_id: String) -> bool:
	return bool(_loaded.get(pack_id, false))


func loaded_ids() -> Array:
	var ids: Array = []
	for pack_id in _loaded:
		if bool(_loaded[pack_id]):
			ids.append(pack_id)
	return ids


func update(camera_pos: Vector3, centres: Dictionary) -> Dictionary:
	var to_load: Array = []
	var to_unload: Array = []
	for pack_id in centres:
		var centre: Vector3 = centres[pack_id]
		var dist := camera_pos.distance_to(centre)
		var id := String(pack_id)
		if is_loaded(id):
			if dist > UNLOAD_RADIUS_M:
				_loaded[id] = false
				to_unload.append(id)
		else:
			if dist <= LOAD_RADIUS_M:
				_loaded[id] = true
				to_load.append(id)
	return {"load": to_load, "unload": to_unload}


## Forget all packs (e.g. on a world reset). Next update re-decides from empty.
func reset() -> void:
	_loaded.clear()
