extends RefCounted
## Pack index over out/packs/pilot/manifest.json (step 4.1.1).
##
## The manifest is written by tools/pack/compile.py:
## {"synthetic": bool, "packs": {"P_<col>_<row>": {"file": ..., "input_sha256": ...,
##   "counts": {...}, "bounds_wgs84": {"west","south","east","north"}}}}
##
## All query functions are static and take the loaded manifest Dictionary,
## so tests can call them without a scene. Distances for packs_near are in
## degrees (lon/lat), good enough for index lookups at city scale.

static func load_manifest(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("pack_index: cannot open manifest %s" % path)
		return {}
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("pack_index: manifest %s is not a JSON object" % path)
		return {}
	return parsed


static func pack_ids(manifest: Dictionary) -> Array:
	var packs: Dictionary = manifest.get("packs", {})
	var ids: Array = packs.keys()
	ids.sort()
	return ids


static func _bounds(manifest: Dictionary, pack_id: String) -> Dictionary:
	var packs: Dictionary = manifest.get("packs", {})
	var entry: Dictionary = packs.get(pack_id, {})
	return entry.get("bounds_wgs84", {})


static func packs_at(manifest: Dictionary, lon: float, lat: float) -> Array:
	## Pack ids whose bounds contain the point, sorted.
	var hits: Array = []
	for pack_id in pack_ids(manifest):
		var b := _bounds(manifest, pack_id)
		if b.is_empty():
			continue
		if lon >= float(b["west"]) and lon <= float(b["east"]) \
				and lat >= float(b["south"]) and lat <= float(b["north"]):
			hits.append(pack_id)
	return hits


static func packs_near(manifest: Dictionary, lon: float, lat: float, radius_deg: float) -> Array:
	## Pack ids whose centre is within radius_deg of the point, nearest first.
	var scored: Array = []
	for pack_id in pack_ids(manifest):
		var b := _bounds(manifest, pack_id)
		if b.is_empty():
			continue
		var cx := (float(b["west"]) + float(b["east"])) * 0.5
		var cy := (float(b["south"]) + float(b["north"])) * 0.5
		var d := Vector2(lon - cx, lat - cy).length()
		if d <= radius_deg:
			scored.append([d, pack_id])
	scored.sort_custom(func(a: Array, b: Array) -> bool: return float(a[0]) < float(b[0]))
	var ids: Array = []
	for pair in scored:
		ids.append(pair[1])
	return ids


static func pack_path(packs_dir: String, manifest: Dictionary, pack_id: String) -> String:
	var packs: Dictionary = manifest.get("packs", {})
	var entry: Dictionary = packs.get(pack_id, {})
	var fname := String(entry.get("file", pack_id + ".dcp"))
	return packs_dir.path_join(fname)
