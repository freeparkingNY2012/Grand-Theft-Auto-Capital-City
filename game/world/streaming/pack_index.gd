extends RefCounted
## Pack index: which packs are near a point (step 4.1.1).
##
## Reads out/packs/pilot/manifest.json, written by tools/pack/compile.py. Each
## entry carries the pack's bounds in degrees and in EPSG:32618 millimetres
## (bounds_mm = [west, south, east, north]), so "near" is a distance from the
## point to the pack rectangle: zero inside the pack, growing outwards.
##
## bounds_mm is the enclosing UTM rectangle of the cell's four corners, so packs
## next to each other overlap by a few metres at the edges (a lon/lat cell is
## slightly rotated in UTM). A point on a shared edge can therefore be "inside"
## two packs, which is what streaming wants: loading one pack too many at an edge
## is cheaper than a gap.
##
## Coordinates are int64 millimetres, not Vector2: a DC northing is about
## 4.3e9 mm, which overflows Vector2i (int32) and is not exact in Vector2.

## Read the manifest. Returns {} and pushes an error when it cannot.
static func load_manifest(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("pack_index: cannot open %s (error %d)" % [path, FileAccess.get_open_error()])
		return {}
	var text := file.get_as_text()
	file.close()
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("pack_index: %s is not a JSON object" % path)
		return {}
	if typeof(parsed.get("packs")) != TYPE_DICTIONARY:
		push_error("pack_index: %s has no packs map" % path)
		return {}
	return parsed


## Every pack in the index, sorted by id: [{"id": String, "bounds_mm": Array}]
## Entries without usable bounds are skipped.
static func packs(index: Dictionary) -> Array:
	var result: Array = []
	var table: Dictionary = index.get("packs", {})
	for pack_id in table.keys():
		var entry: Dictionary = table[pack_id]
		var bounds: Array = entry.get("bounds_mm", [])
		if bounds.size() != 4:
			continue
		result.append({"id": String(pack_id), "bounds_mm": bounds})
	result.sort_custom(func(a, b): return String(a["id"]) < String(b["id"]))
	return result


## Distance in millimetres from a point [x, y] to a pack rectangle.
## Zero when the point is inside the pack.
static func distance_to_pack_mm(bounds: Array, point: Array) -> int:
	var dx := 0
	if point[0] < bounds[0]:
		dx = int(bounds[0]) - int(point[0])
	elif point[0] > bounds[2]:
		dx = int(point[0]) - int(bounds[2])
	var dy := 0
	if point[1] < bounds[1]:
		dy = int(bounds[1]) - int(point[1])
	elif point[1] > bounds[3]:
		dy = int(point[1]) - int(bounds[3])
	if dx == 0:
		return dy
	if dy == 0:
		return dx
	return int(round(sqrt(float(dx) * float(dx) + float(dy) * float(dy))))


## The packs that contain the point.
static func ids_at(index: Dictionary, point_mm: Array) -> PackedStringArray:
	var ids := PackedStringArray()
	for info in packs(index):
		if distance_to_pack_mm(info["bounds_mm"], point_mm) == 0:
			ids.append(String(info["id"]))
	return ids


## The packs within radius_mm of the point, nearest first.
static func ids_near(index: Dictionary, point_mm: Array, radius_mm: int) -> PackedStringArray:
	var found: Array = []
	for info in packs(index):
		var distance := distance_to_pack_mm(info["bounds_mm"], point_mm)
		if distance <= radius_mm:
			found.append({"id": String(info["id"]), "d": distance})
	found.sort_custom(func(a, b):
		if a["d"] == b["d"]:
			return String(a["id"]) < String(b["id"])
		return a["d"] < b["d"])
	var ids := PackedStringArray()
	for item in found:
		ids.append(String(item["id"]))
	return ids
