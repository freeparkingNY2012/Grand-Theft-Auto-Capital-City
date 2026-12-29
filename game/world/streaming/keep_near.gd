class_name KeepNear
extends RefCounted
## Keep-near streaming decisions with hysteresis (step 4.2.1).
## Load a pack when the camera is within LOAD_RADIUS metres of its centre;
## unload it only when beyond UNLOAD_RADIUS. The 100 m gap between the two
## radii stops packs flickering on and off at the edge.

const LOAD_RADIUS := 420.0
const UNLOAD_RADIUS := 520.0

var _loaded: Dictionary = {}  ## pack_id -> true


func is_loaded(pack_id: String) -> bool:
	return _loaded.has(pack_id)


## centres: pack_id -> Vector3 world centre. Returns
## {"load": [...], "unload": [...]} for this camera position.
func update(camera_pos: Vector3, centres: Dictionary) -> Dictionary:
	var to_load: Array = []
	var to_unload: Array = []
	for pack_id in centres.keys():
		var centre = centres[pack_id]
		var d: float = camera_pos.distance_to(centre)
		if _loaded.has(pack_id):
			if d > UNLOAD_RADIUS:
				_loaded.erase(pack_id)
				to_unload.append(pack_id)
		elif d <= LOAD_RADIUS:
			_loaded[pack_id] = true
			to_load.append(pack_id)
	return {"load": to_load, "unload": to_unload}
