extends RefCounted
## Pack index (step 4.1.1). Finds pack ids near a WGS84 point.
##
## Data sources, both at the repository root (res:// is the game/ folder):
##   grid     — config/pack_grid.csv (pack_id,west,south,east,north, degrees)
##   manifest — out/packs/pilot/manifest.json written by tools/pack/compile.py,
##              mapping pack_id -> sha256 of the pack inputs. A pack counts as
##              available only when it is in the manifest.
##
## All functions are static and take plain Dictionaries/Arrays so the logic
## can be exercised by the PackIndexTest scene without a live world.

const GRID_RELATIVE := "../config/pack_grid.csv"
const MANIFEST_RELATIVE := "../out/packs/pilot/manifest.json"
const METRES_PER_DEG_LAT := 111320.0


static func load_grid(path: String) -> Array:
	var grid: Array = []
	var text := _read_text(path)
	if text.is_empty():
		return grid
	var lines := text.strip_edges().split("\n")
	for i in range(1, lines.size()):
		var parts := lines[i].strip_edges().split(",")
		if parts.size() < 5:
			continue
		grid.append({
			"pack_id": parts[0].strip_edges(),
			"west": parts[1].to_float(),
			"south": parts[2].to_float(),
			"east": parts[3].to_float(),
			"north": parts[4].to_float(),
		})
	return grid


static func load_manifest(path: String) -> Dictionary:
	var text := _read_text(path)
	if text.is_empty():
		return {}
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) == TYPE_DICTIONARY:
		return parsed
	return {}


static func default_grid_path() -> String:
	return ProjectSettings.globalize_path("res://").path_join(GRID_RELATIVE).simplify_path()


static func default_manifest_path() -> String:
	return ProjectSettings.globalize_path("res://").path_join(MANIFEST_RELATIVE).simplify_path()


## Pack ids whose cell rectangle intersects the circle of radius_m around
## (lon, lat), restricted to ids present in manifest (pass {} to disable the
## manifest filter). Rectangle/circle intersection is approximated by
## expanding the rectangle by the radius in degrees on each side.
static func pack_ids_near(lon: float, lat: float, radius_m: float, grid: Array, manifest: Dictionary) -> Array:
	var ids: Array = []
	var dlat := radius_m / METRES_PER_DEG_LAT
	var dlon := radius_m / (METRES_PER_DEG_LAT * maxf(cos(deg_to_rad(lat)), 0.01))
	for row in grid:
		var r: Dictionary = row
		var pack_id := String(r.get("pack_id", ""))
		if not manifest.is_empty() and not manifest.has(pack_id):
			continue
		if lon >= float(r["west"]) - dlon and lon <= float(r["east"]) + dlon \
				and lat >= float(r["south"]) - dlat and lat <= float(r["north"]) + dlat:
			ids.append(pack_id)
	return ids


## The single pack cell containing the point, or "" when outside the grid.
static func pack_at(lon: float, lat: float, grid: Array) -> String:
	for row in grid:
		var r: Dictionary = row
		if lon >= float(r["west"]) and lon <= float(r["east"]) \
				and lat >= float(r["south"]) and lat <= float(r["north"]):
			return String(r.get("pack_id", ""))
	return ""


static func _read_text(path: String) -> String:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("pack_index: cannot open %s" % path)
		return ""
	var text := file.get_as_text()
	file.close()
	return text
