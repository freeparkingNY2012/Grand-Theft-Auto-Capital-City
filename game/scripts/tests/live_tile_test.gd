extends Node3D
## Stream-Wire, D-057 step C: osm_client and tile_cache wired into keep_near.
##
## Two tiles. "pilot_tile" has a recorded reply on disk (seeded from the
## hand-written fixture, UNVERIFIED against the live service), so it must load
## from the cache. "net_tile" has none and needs the network; the sandbox cannot
## reach Overpass, so it must show the src=PROC placeholder and not block.
## The camera then walks 700 m away (both drop) and back (pilot reloads from cache).
## Pass criteria are checked in _check; the drawn view shows the placeholder and
## the loaded tile.

const KeepNear := preload("res://world/streaming/keep_near.gd")
const OsmClient := preload("res://world/streaming/osm_client.gd")
const TileCache := preload("res://world/streaming/tile_cache.gd")
const WaterMesh := preload("res://world/water/water_mesh.gd")
const Attribution := preload("res://world/streaming/attribution.gd")

## Water tile: a SYNTHETIC reply (hand-written here, not from OSM) with one closed
## natural=water way, so the water feed has something to build.
const WATER := "water_tile"
const WATER_BBOX := [38.8900, -77.0420, 38.8960, -77.0340]
const ORIGIN_LON := -77.0375
const ORIGIN_LAT := 38.8935

const FIXTURE_RELATIVE := "../tests/fixtures/overpass/pilot_tile_sample.json"
const CACHE_DIR := "user://live_tile_test/"
const PILOT := "pilot_tile"
const NET := "net_tile"
# south, west, north, east (degrees)
const PILOT_BBOX := [38.8920, -77.0400, 38.8950, -77.0350]
const NET_BBOX := [38.9000, -77.0400, 38.9030, -77.0350]
# mm: pilot spans x 0..400 m; net starts 600 m east of the pilot's east edge
const PILOT_MM := [0, 0, 400_000, 400_000]
const NET_MM := [600_000, 0, 1_000_000, 400_000]
const NEAR := [200_000, 200_000]     # inside pilot, 400 m from the net tile
const AWAY := [-700_000, 200_000]    # 700 m west of pilot: both past 520 m
const NET_TIMEOUT_S := 60.0

var _water_parent: Node3D
var _water_on_load := false
var _water_gone_on_drop := false

var _keep: KeepNear
var _osm: OsmClient
var _label: Label
var _view: Control
var _problems: Array = []
var _lines: Array = []
var _phase := 0
var _phase_frames := 0
var _elapsed := 0.0
var _max_update_ms := 0.0
var _net_state_seen := ""
var _pilot_loaded_from_cache := false
var _net_placeholder_when_loading := false
var _dropped_pilot := false
var _reloaded_pilot := false


func _ready() -> void:
	Attribution.add_to(self)  # OSM data is on screen: the credit must show (ODbL)
	_label = $UI/Label
	_view = $UI/View
	_view.draw.connect(_draw_view)
	var fixture := _read_fixture()
	if fixture == "":
		_problems.append("fixture not found")
		_finish()
		return
	# seed the disk cache with the recorded reply for the pilot tile (same query, same bbox)
	var src := TileCache.source_hash(OsmClient.build_query(PILOT_BBOX[0], PILOT_BBOX[1], PILOT_BBOX[2], PILOT_BBOX[3]))
	var err := TileCache.store(CACHE_DIR, PILOT, src, fixture, int(Time.get_unix_time_from_system()))
	if err != OK:
		_problems.append("could not seed the cache: %d" % err)
	var water_src := TileCache.source_hash(OsmClient.build_query(WATER_BBOX[0], WATER_BBOX[1], WATER_BBOX[2], WATER_BBOX[3]))
	TileCache.store(CACHE_DIR, WATER, water_src, _water_reply(), int(Time.get_unix_time_from_system()))
	_water_parent = Node3D.new()
	_water_parent.name = "Water"
	add_child(_water_parent)
	_osm = OsmClient.new()
	_keep = KeepNear.new()
	var origin := WaterMesh.to_utm18n(ORIGIN_LON, ORIGIN_LAT)
	_keep.attach_live(_osm, CACHE_DIR, _water_parent, origin)
	_update(NEAR)
	if _keep.tile_status(PILOT) == "ready":
		_pilot_loaded_from_cache = true
	else:
		_problems.append("pilot tile not ready at once from the cache (status: '%s')" % _keep.tile_status(PILOT))
	_net_state_seen = _keep.tile_status(NET)
	_net_placeholder_when_loading = _keep.tile_is_placeholder(NET)
	if _net_state_seen != "loading":
		_problems.append("net tile not loading after the first frame (status: '%s')" % _net_state_seen)
	_lines.append("pilot: %s from the disk cache; net: %s (placeholder)" % [_keep.tile_status(PILOT), _net_state_seen])


func _process(delta: float) -> void:
	_elapsed += delta
	_view.queue_redraw()
	match _phase:
		0:  # wait for the net tile to settle (ready or failed), then walk away
			_update(NEAR)
			if (_keep.tile_status(NET) != "loading" and _keep.tile_status(WATER) == "ready") or _elapsed > NET_TIMEOUT_S:
				if _keep.tile_status(NET) == "loading":
					_problems.append("net tile still loading after %.0f s; a fetch must end" % NET_TIMEOUT_S)
				_lines.append("net after fetch: %s" % _keep.tile_status(NET))
				_water_on_load = _water_parent.get_node_or_null("LiveWater_" + WATER) != null
				if not _water_on_load:
					_problems.append("water mesh not added for the water tile when it became ready")
				_phase = 1
		1:  # walk away: pilot drops (and its status is forgotten)
			var change := _update(AWAY)
			if change["unload"].has(PILOT):
				_dropped_pilot = true
				if _keep.tile_status(PILOT) != "":
					_problems.append("pilot status kept after unload")
				_water_gone_on_drop = _water_parent.get_node_or_null("LiveWater_" + WATER) == null
				if not _water_gone_on_drop:
					_problems.append("water mesh not removed when the water tile dropped")
				_lines.append("away 700 m: pilot unloaded, water mesh removed=%s, net status='%s'" % [str(_water_gone_on_drop), _keep.tile_status(NET)])
				_phase = 2
				_phase_frames = 0
			elif _phase_frames > 30:
				_problems.append("pilot not dropped at 700 m; the drop radius is 520 m")
				_phase = 3
		2:  # back near: pilot reloads from the cache
			_update(NEAR)
			if _keep.tile_status(PILOT) == "ready":
				_reloaded_pilot = true
				_phase = 3
			elif _phase_frames > 120:
				_problems.append("pilot did not reload from the cache after returning")
				_phase = 3
		3:
			_finish()
	_phase_frames += 1


func _update(camera: Array) -> Dictionary:
	var t0 := Time.get_ticks_usec()
	var change := _keep.update_live(camera, [
		{"id": PILOT, "bounds_mm": PILOT_MM, "bbox_deg": PILOT_BBOX},
		{"id": NET, "bounds_mm": NET_MM, "bbox_deg": NET_BBOX},
		{"id": WATER, "bounds_mm": PILOT_MM, "bbox_deg": WATER_BBOX},
	], self)
	_max_update_ms = maxf(_max_update_ms, (Time.get_ticks_usec() - t0) / 1000.0)
	return change


func _finish() -> void:
	set_process(false)
	if not _pilot_loaded_from_cache:
		_problems.append("pilot tile did not come from the cache")
	if _dropped_pilot and not _reloaded_pilot:
		_problems.append("pilot tile not ready after returning")
	if not _net_placeholder_when_loading and _net_state_seen == "loading":
		_problems.append("net tile was not a placeholder while loading")
	var final_net := _keep.tile_status(NET)
	_lines.append("net final: %s; max update_live %.2f ms (frame never waits on the network)" % [final_net, _max_update_ms])
	if _keep.tile_is_placeholder(NET):
		_lines.append("net is drawn as src=PROC")
	_report()


func _report() -> void:
	var text := ""
	for line in _lines:
		text += String(line) + "\n"
	if _problems.is_empty():
		print("PASS: LIVE TILES %s" % "; ".join(PackedStringArray(_lines)))
		_label.text = "PASS  LIVE TILES\n" + text
		_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		print("FAIL: LIVE TILES %s" % "; ".join(PackedStringArray(_problems)))
		_label.text = "FAIL  LIVE TILES\n" + "\n".join(PackedStringArray(_problems)) + "\n" + text
		_label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))


## A synthetic closed natural=water way around the water tile's box (see WATER_BBOX).
func _water_reply() -> String:
	var nodes := [[101, 38.8905, -77.0410], [102, 38.8905, -77.0350], [103, 38.8955, -77.0350], [104, 38.8955, -77.0410]]
	var elements: Array = []
	for n in nodes:
		elements.append({"type": "node", "id": n[0], "lat": n[1], "lon": n[2]})
	elements.append({"type": "way", "id": 201, "tags": {"natural": "water"}, "nodes": [101, 102, 103, 104, 101]})
	return JSON.stringify({"elements": elements})


func _read_fixture() -> String:
	var path := ProjectSettings.globalize_path("res://").path_join(FIXTURE_RELATIVE).simplify_path()
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return ""
	var text := f.get_as_text()
	f.close()
	return text


## Drawn view: the loaded tile's highway and building outlines in its box, and
## the net tile as a grey src=PROC placeholder box while it is not ready.
func _draw_view() -> void:
	var rect := Rect2(Vector2.ZERO, _view.size)
	_view.draw_rect(rect, Color(0.08, 0.09, 0.11))
	var font := ThemeDB.fallback_font
	var pilot_box := Rect2(40, 40, rect.size.x * 0.42, rect.size.y - 80)
	var net_box := Rect2(rect.size.x * 0.56, 40, rect.size.x * 0.42, rect.size.y - 80)
	_view.draw_rect(pilot_box, Color(0.14, 0.16, 0.19), false, 2.0)
	_view.draw_string(font, pilot_box.position + Vector2(8, -10), "pilot_tile  status=%s" % _keep.tile_status(PILOT), HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(0.8, 0.85, 0.9))
	if _keep.tile_is_placeholder(PILOT):
		_draw_placeholder(pilot_box, font)
	else:
		_draw_tile(PILOT, PILOT_BBOX, pilot_box)
	_view.draw_rect(net_box, Color(0.14, 0.16, 0.19), false, 2.0)
	_view.draw_string(font, net_box.position + Vector2(8, -10), "net_tile  status=%s" % _keep.tile_status(NET), HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(0.8, 0.85, 0.9))
	if _keep.tile_is_placeholder(NET):
		_draw_placeholder(net_box, font)
	else:
		_draw_tile(NET, NET_BBOX, net_box)


func _draw_placeholder(box: Rect2, font: Font) -> void:
	_view.draw_rect(box.grow(-6), Color(0.32, 0.32, 0.34, 0.6))
	_view.draw_string(font, box.get_center() + Vector2(-80, 10), "src=PROC", HORIZONTAL_ALIGNMENT_LEFT, -1, 36, Color(1, 1, 1))


func _draw_tile(tile_id: String, bbox: Array, box: Rect2) -> void:
	var tile := _osm.tile(tile_id)
	var nodes: Dictionary = tile.get("nodes", {})
	for way in tile.get("ways", []):
		var pts := PackedVector2Array()
		for nid in way["node_ids"]:
			var n = nodes.get(int(nid))
			if n == null:
				continue
			var u := (float(n["lon"]) - float(bbox[1])) / (float(bbox[3]) - float(bbox[1]))
			var v := 1.0 - (float(n["lat"]) - float(bbox[0])) / (float(bbox[2]) - float(bbox[0]))
			pts.append(box.position + Vector2(u, v) * box.size)
		if pts.size() >= 2:
			var col := Color(0.95, 0.8, 0.3) if way["tags"].has("highway") else Color(0.45, 0.6, 0.85)
			_view.draw_polyline(pts, col, 3.0)
