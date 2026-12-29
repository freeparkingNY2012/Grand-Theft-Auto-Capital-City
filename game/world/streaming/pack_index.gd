extends RefCounted
## Pack index (GDScript). Reads out/packs/pilot/manifest.json.
##
## The manifest is written by tools/pack/compile.py and maps each pack_id to
## { "input_sha256", "pack_sha256", "bounds" }. bounds is
## { "pack_id", "west", "south", "east", "north" } in EPSG:32618 metres.
##
## near(x, y, radius) returns the sorted list of pack_ids whose bounds are
## within `radius` metres of the point (x, y). A pack counts as "near" when
## the point is within radius of the pack's bounding rectangle (expanded by
## radius), so packs straddling the camera are returned too.

const MANIFEST_PATH: String = "out/packs/pilot/manifest.json"

var _packs: Dictionary = {}  # pack_id -> bounds dict


func _init(path: String = MANIFEST_PATH) -> void:
	load_manifest(path)


func load_manifest(path: String = MANIFEST_PATH) -> void:
	## Parse the manifest into an internal { pack_id -> bounds } map.
	_packs.clear()
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("pack_index: cannot open manifest " + path)
		return
	var text: String = f.get_as_text()
	f.close()
	var data = JSON.parse_string(text)
	if data == null or not typeof(data) == TYPE_DICTIONARY:
		push_error("pack_index: bad manifest JSON")
		return
	for pack_id in data:
		var entry: Dictionary = data[pack_id]
		var bounds: Dictionary = entry.get("bounds", {})
		if bounds.is_empty():
			push_error("pack_index: pack " + str(pack_id) + " has no bounds")
			continue
		_packs[pack_id] = bounds


func near(x: float, y: float, radius: float = 520.0) -> Array:
	## Return pack_ids whose bounds are within `radius` metres of (x, y).
	var result: Array = []
	for pack_id in _packs:
		var b: Dictionary = _packs[pack_id]
		if _is_near(b, x, y, radius):
			result.append(pack_id)
	result.sort()
	return result


func _is_near(b: Dictionary, x: float, y: float, radius: float) -> bool:
	## True when (x, y) is within radius of the pack's bounding rectangle.
	var west: float = float(b.get("west", 0.0))
	var east: float = float(b.get("east", 0.0))
	var south: float = float(b.get("south", 0.0))
	var north: float = float(b.get("north", 0.0))
	# Expand the rectangle by radius and test for overlap with the point.
	return x >= west - radius and x <= east + radius \
		and y >= south - radius and y <= north + radius


func pack_ids() -> Array:
	## All known pack_ids, sorted.
	var ids: Array = []
	for pid in _packs:
		ids.append(pid)
	ids.sort()
	return ids


func bounds_of(pack_id: String) -> Dictionary:
	## The bounds dict for a pack_id, or an empty Dictionary if unknown.
	return _packs.get(pack_id, {})
