class_name PackIndex
extends RefCounted
## Pack index over out/packs/pilot/manifest.json (step 4.1.1).
## load_manifest(path) reads entries with pack_id + bounds
## ({west, south, east, north} in WGS84 degrees, as written by
## tools/pack/compile.py). packs_near(lon, lat) returns the ids of packs
## whose bounds contain the point.
##
## NOTE: bounds here are the lon/lat cell rectangles from
## config/pack_grid.csv (the grid is defined directly in lon/lat), so a
## plain rectangle contains-check is exact for these cells.

var _packs: Array = []  # Array of {"pack_id": String, "bounds": Dictionary}


func load_manifest(path: String) -> bool:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return false
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	if not (parsed is Dictionary):
		return false
	_packs.clear()
	for entry_v in parsed.get("packs", []):
		var entry: Dictionary = entry_v
		_packs.append({"pack_id": String(entry["pack_id"]), "bounds": entry["bounds"]})
	return not _packs.is_empty()


func pack_ids() -> Array:
	var ids: Array = []
	for p_v in _packs:
		ids.append(String(p_v["pack_id"]))
	return ids


func packs_near(lon: float, lat: float) -> Array:
	var ids: Array = []
	for p_v in _packs:
		var b: Dictionary = p_v["bounds"]
		if lon >= float(b["west"]) and lon <= float(b["east"]) \
				and lat >= float(b["south"]) and lat <= float(b["north"]):
			ids.append(String(p_v["pack_id"]))
	return ids
