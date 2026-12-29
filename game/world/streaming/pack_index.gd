class_name PackIndex
extends RefCounted
## Pack index over out/packs/pilot/manifest.json (step 4.1.1).
## Manifest entries (written by tools/pack/compile.py) carry pack bounds,
## so this can answer "which packs are at/near a lon-lat point" without
## opening every pack file. Points are (lon, lat) degrees for now; the
## floating-origin metre space arrives with the streamed city (phase 4).

var _bounds: Dictionary = {}  ## pack_id -> [west, south, east, north]


static func load_from_manifest(path: String) -> PackIndex:
	var idx := PackIndex.new()
	var text := ""
	for candidate in [path, "res://../" + path, "res://".path_join(path)]:
		if FileAccess.file_exists(candidate):
			var f := FileAccess.open(candidate, FileAccess.READ)
			if f != null:
				text = f.get_as_text()
				break
	if text == "":
		push_warning("PackIndex: manifest not found: %s" % path)
		return idx
	var parsed: Variant = JSON.parse_string(text)
	if parsed is Dictionary:
		for pack_id in parsed.keys():
			var entry: Variant = parsed[pack_id]
			if entry is Dictionary and entry.has("bounds"):
				var b: Dictionary = entry["bounds"]
				idx._bounds[pack_id] = [
					float(b.get("west", 0.0)), float(b.get("south", 0.0)),
					float(b.get("east", 0.0)), float(b.get("north", 0.0)),
				]
	return idx


func pack_ids() -> Array:
	var ids := _bounds.keys()
	ids.sort()
	return ids


func packs_at(lon: float, lat: float) -> Array:
	return packs_near(lon, lat, 0.0)


func packs_near(lon: float, lat: float, margin_deg: float) -> Array:
	var out: Array = []
	for pack_id in _bounds.keys():
		var b: Array = _bounds[pack_id]
		if lon >= float(b[0]) - margin_deg and lon <= float(b[2]) + margin_deg \
				and lat >= float(b[1]) - margin_deg and lat <= float(b[3]) + margin_deg:
			out.append(pack_id)
	out.sort()
	return out
