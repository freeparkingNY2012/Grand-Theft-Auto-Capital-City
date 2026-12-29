# Pack index for Godot 4.4 (step 4.1.1). Reads out/packs/pilot/manifest.json and returns the
# pack ids whose bounds lie within a radius of a point (metres, EPSG:32618), nearest first.
# Same rule as tools/pack/pack_index.py. UNVERIFIED: not run in Godot (no Godot in the sandbox).
class_name PackIndex
extends RefCounted

var packs: Array = []  # each: {"pack_id": String, "bounds": Dictionary}


func load_manifest(path: String) -> bool:
	var text := FileAccess.get_file_as_string(path)
	if text == "":
		push_error("PackIndex: no manifest at " + path)
		return false
	var doc = JSON.parse_string(text)
	if typeof(doc) != TYPE_DICTIONARY or not doc.has("packs"):
		push_error("PackIndex: manifest has no packs list")
		return false
	packs.clear()
	for entry in doc["packs"]:
		packs.append({"pack_id": String(entry["pack_id"]), "bounds": entry["bounds"]})
	return true


static func distance_to_box(x: float, y: float, b: Dictionary) -> float:
	var dx: float = maxf(maxf(float(b["west"]) - x, 0.0), x - float(b["east"]))
	var dy: float = maxf(maxf(float(b["south"]) - y, 0.0), y - float(b["north"]))
	return sqrt(dx * dx + dy * dy)


func near(x: float, y: float, radius: float) -> Array:
	var hits: Array = []
	for p in packs:
		hits.append([distance_to_box(x, y, p["bounds"]), p["pack_id"]])
	hits.sort_custom(func(a, b): return a[0] < b[0])
	var out: Array = []
	for h in hits:
		if h[0] <= radius:
			out.append(h[1])
	return out
