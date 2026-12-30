extends RefCounted
## Keep-near streaming with hysteresis (step 4.2.1).
##
## A pack is loaded when the camera is within LOAD_MM of it and unloaded only
## when the camera is further than DROP_MM away. The 100 m gap between the two
## radii is what stops a pack flickering on and off when the camera sits on its
## edge: once loaded, a pack survives until the camera is clearly outside.
##
## Usage:
##     var streamer := KeepNear.new()
##     var changes := streamer.update(camera_mm, index)   # every frame
##     changes["load"]    # PackedStringArray of pack ids to build
##     changes["unload"]  # PackedStringArray of pack ids to free
##
## The decision is a distance to the pack rectangle (pack_index.distance_to_pack_mm),
## so a pack next door is "near" as soon as the camera closes on its edge.

const PackIndex := preload("res://world/streaming/pack_index.gd")
const OsmClient := preload("res://world/streaming/osm_client.gd")
const TileCache := preload("res://world/streaming/tile_cache.gd")
const TileCacheEvict := preload("res://world/streaming/tile_cache_evict.gd")
const LiveWaterFeed := preload("res://world/streaming/live_water_feed.gd")

## Stream-Wire choice: the disk cache is trimmed to this after each store. A tile
## reply is tens of KB, so this holds on the order of a thousand tiles (UNVERIFIED sizing).
const CACHE_LIMIT_BYTES := 64 * 1024 * 1024

const LOAD_MM := 420_000  # 420 m
const DROP_MM := 520_000  # 520 m

var _loaded: Dictionary = {}
var _tiles_loaded: Dictionary = {}
# Stream-Wire, D-057 step C: live tile state. Status is "loading", "ready" or "failed".
# A tile that is not "ready" is drawn as the src=PROC placeholder.
var _tile_status: Dictionary = {}  # tile_id -> String
var _tile_bbox: Dictionary = {}    # tile_id -> [south, west, north, east] degrees
var _tile_src: Dictionary = {}     # tile_id -> source hash (sha256 of the query)
var _tile_cached: Dictionary = {}  # tile_id -> disk reply text, read once at start
var _queue: Array = []             # tile ids waiting for osm_client, in order
var _osm = null                    # OsmClient, set by attach_live
var _cache_dir := TileCache.ROOT
var _water_parent: Node = null     # where live water meshes go (LiveWaterFeed), or null
var _origin_m := Vector2.ZERO      # floating origin in metres (UTM 18N)


## Apply one camera position. Returns {"load", "unload", "loaded"}.
func update(camera_mm: Array, index: Dictionary) -> Dictionary:
	var loads := PackedStringArray()
	var drops := PackedStringArray()
	for info in PackIndex.packs(index):
		var pack_id := String(info["id"])
		var distance := PackIndex.distance_to_pack_mm(info["bounds_mm"], camera_mm)
		if not _loaded.has(pack_id):
			if distance <= LOAD_MM:
				_loaded[pack_id] = true
				loads.append(pack_id)
		elif distance > DROP_MM:
			_loaded.erase(pack_id)
			drops.append(pack_id)
	return {"load": loads, "unload": drops, "loaded": loaded_ids()}


## D-057 step C (tile trigger): the same 420 m load and 520 m drop rule for live
## tiles. tiles is an Array of {"id": String, "bounds_mm": [west, south, east, north]}.
## Returns {"load", "unload", "loaded"} with tile ids. Packs and tiles are tracked apart.
func update_tiles(camera_mm: Array, tiles: Array) -> Dictionary:
	var loads := PackedStringArray()
	var drops := PackedStringArray()
	for info in tiles:
		var tile_id := String(info["id"])
		var distance := PackIndex.distance_to_pack_mm(info["bounds_mm"], camera_mm)
		if not _tiles_loaded.has(tile_id):
			if distance <= LOAD_MM:
				_tiles_loaded[tile_id] = true
				loads.append(tile_id)
		elif distance > DROP_MM:
			_tiles_loaded.erase(tile_id)
			drops.append(tile_id)
	return {"load": loads, "unload": drops, "loaded": tiles_loaded_ids()}


func tiles_loaded_ids() -> PackedStringArray:
	var ids := PackedStringArray()
	for tile_id in _tiles_loaded.keys():
		ids.append(String(tile_id))
	ids.sort()
	return ids


func loaded_ids() -> PackedStringArray:
	var ids := PackedStringArray()
	for pack_id in _loaded.keys():
		ids.append(String(pack_id))
	ids.sort()
	return ids


func is_loaded(pack_id: String) -> bool:
	return _loaded.has(pack_id)


func unload_all() -> PackedStringArray:
	var ids := loaded_ids()
	_loaded.clear()
	return ids


## Stream-Wire, D-057 step C: wire osm_client and tile_cache into the streamer.
## Call once before update_live. Connects the client's signals.
func attach_live(osm, cache_dir: String = TileCache.ROOT, water_parent: Node = null, origin_m: Vector2 = Vector2.ZERO) -> void:
	_osm = osm
	_cache_dir = cache_dir
	_water_parent = water_parent
	_origin_m = origin_m
	_osm.tile_ready.connect(_on_tile_ready)
	_osm.reply_text.connect(_on_reply_text)


## One frame of live streaming. tiles is the same list as update_tiles, plus
## "bbox_deg": [south, west, north, east] for each tile. Loads a tile inside
## 420 m, drops it beyond 520 m, and starts at most one network request at a
## time. Never waits on the network: a fetch completes in a later frame.
## Returns {"load", "unload", "loaded"} as update_tiles does.
func update_live(camera_mm: Array, tiles: Array, parent: Node) -> Dictionary:
	if _osm == null:
		push_error("keep_near: update_live called before attach_live")
		return {"load": PackedStringArray(), "unload": PackedStringArray(), "loaded": tiles_loaded_ids()}
	var change := update_tiles(camera_mm, tiles)
	var by_id: Dictionary = {}
	for info in tiles:
		by_id[String(info["id"])] = info
	for tile_id in change["unload"]:
		_forget_tile(String(tile_id))
	for tile_id in change["load"]:
		_start_tile(by_id[String(tile_id)])
	_pump(parent)
	return change


## "ready" once the tile is parsed, otherwise "loading" or "failed".
func tile_status(tile_id: String) -> String:
	return String(_tile_status.get(tile_id, ""))


## True when the tile should be drawn as the src=PROC placeholder.
func tile_is_placeholder(tile_id: String) -> bool:
	return tile_status(tile_id) != "ready"


func _start_tile(info: Dictionary) -> void:
	var tile_id := String(info["id"])
	var b: Array = info["bbox_deg"]
	_tile_bbox[tile_id] = b
	_tile_src[tile_id] = TileCache.source_hash(OsmClient.build_query(b[0], b[1], b[2], b[3]))
	_tile_status[tile_id] = "loading"
	# One disk read per tile load, here; the frame path never reads the disk twice.
	var hit := TileCache.load_entry(_cache_dir, tile_id, _tile_src[tile_id])
	if bool(hit["hit"]):
		_tile_cached[tile_id] = String(hit["text"])
	_queue.append(tile_id)


func _forget_tile(tile_id: String) -> void:
	_tile_status.erase(tile_id)
	_tile_bbox.erase(tile_id)
	_tile_src.erase(tile_id)
	_tile_cached.erase(tile_id)
	_queue.erase(tile_id)
	_osm.forget(tile_id)
	if _water_parent != null:
		LiveWaterFeed.remove_tile(_water_parent, tile_id)


## Serves queued tiles. A cached reply is parsed synchronously (osm_client.fetch_now
## with the disk text), which is quick for one tile. A miss goes to the network with
## request_live, one at a time, and completes in a later frame.
func _pump(parent: Node) -> void:
	var i := 0
	while i < _queue.size():
		var tile_id := String(_queue[i])
		if tile_status(tile_id) != "loading":
			_queue.remove_at(i)
			continue
		if _tile_cached.has(tile_id):
			if _osm.is_busy():
				i += 1
				continue
			var text: String = _tile_cached[tile_id]
			_queue.remove_at(i)
			_tile_cached.erase(tile_id)
			var b: Array = _tile_bbox[tile_id]
			var got: Dictionary = _osm.fetch_now(tile_id, b[0], b[1], b[2], b[3],
				func(_url, _query): return {"code": 200, "text": text})
			if bool(got.get("ok", false)):
				_mark_ready(tile_id)
			else:
				_tile_status[tile_id] = "failed"
			continue
		if _osm.is_busy():
			i += 1
			continue
		_queue.remove_at(i)
		var nb: Array = _tile_bbox[tile_id]
		if not _osm.request_live(tile_id, nb[0], nb[1], nb[2], nb[3], parent):
			_tile_status[tile_id] = "failed"
		# request_live is now outstanding; the loop keeps serving cache hits.


func _on_reply_text(tile_key: String, text: String) -> void:
	# Only a reply that parses is written; a bad body is never cached.
	if not _tile_src.has(tile_key) or not bool(OsmClient.parse(text)["ok"]):
		return
	TileCache.store(_cache_dir, tile_key, String(_tile_src[tile_key]), text, int(Time.get_unix_time_from_system()))
	TileCacheEvict.evict_to(_cache_dir, CACHE_LIMIT_BYTES)


func _on_tile_ready(tile_key: String, ok: bool) -> void:
	if not _tile_status.has(tile_key):
		return  # dropped while the request was out; the reply is still cached above
	if ok:
		_mark_ready(tile_key)
	else:
		_tile_status[tile_key] = "failed"


## The tile is parsed: mark it ready and, when a water parent is attached, add its
## water mesh (LiveWaterFeed replaces any mesh already there for this key).
func _mark_ready(tile_id: String) -> void:
	_tile_status[tile_id] = "ready"
	if _water_parent != null:
		LiveWaterFeed.apply_tile(_water_parent, tile_id, _osm.tile(tile_id), _origin_m)
