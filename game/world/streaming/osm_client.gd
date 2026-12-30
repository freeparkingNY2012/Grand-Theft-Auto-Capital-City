extends RefCounted
## D-057 step A: one OpenStreetMap tile request, parsed, cached.
##
## One tile is one Overpass request. The client keeps at most one request
## outstanding, parses the JSON reply into nodes and ways, and keeps the parsed
## tile in memory under its tile key. Disk caching is step B (tile_cache.gd).
##
## Two ways to get a reply:
##   fetch_now(key, bounds, transport)   synchronous; the transport is a Callable
##                                       that returns {"code": int, "text": String}.
##                                       Tests pass a recorded response here.
##   request_live(key, bounds, parent)   asynchronous; uses an HTTPRequest child
##                                       of parent and emits tile_ready when done.
##
## Overpass asks for a User-Agent and one request at a time. Do not call either
## path per frame: the caller (keep_near.gd, step C) decides when a tile is needed.
##
## Attribution: "© OpenStreetMap contributors" (ODbL) is shown on screen by
## attribution.gd (step E). Data from this client is OSM data.

signal tile_ready(tile_key: String, ok: bool)
## Stream-Wire (step C): the raw reply text of a successful live fetch, so the
## caller can write it to tile_cache.gd. Emitted before tile_ready.
signal reply_text(tile_key: String, text: String)

const ENDPOINT := "https://overpass-api.de/api/interpreter"
const USER_AGENT := "GTA-Capital-City/0.1 (personal project; OpenStreetMap data)"
const TIMEOUT_S := 30.0

var _tiles: Dictionary = {}  # tile_key -> parsed tile (see parse)
var _busy := false
var _http: HTTPRequest = null


## Overpass QL for one bounding box (degrees). Asks for the four kinds the
## streamed world uses: highways, buildings, waterways and water areas, landuse.
static func build_query(south: float, west: float, north: float, east: float) -> String:
	var bbox := "%f,%f,%f,%f" % [south, west, north, east]
	return ("[out:json][timeout:25];("
		+ "way[\"highway\"](%s);"
		+ "way[\"building\"](%s);"
		+ "way[\"waterway\"](%s);"
		+ "way[\"natural\"=\"water\"](%s);"
		+ "way[\"landuse\"](%s);"
		+ ");out body;>;out skel qt;") % [bbox, bbox, bbox, bbox, bbox]


## Parse an Overpass JSON reply. Returns
##   {"ok": bool, "error": String, "nodes": {id: {"lat", "lon"}}, "ways": [{"id", "tags", "node_ids"}]}
## A reply with no "elements" key, or one that is not JSON, is an error.
static func parse(text: String) -> Dictionary:
	var out := {"ok": false, "error": "", "nodes": {}, "ways": []}
	var data = JSON.parse_string(text)
	if typeof(data) != TYPE_DICTIONARY or not data.has("elements"):
		out["error"] = "reply is not Overpass JSON (no elements)"
		return out
	for el in data["elements"]:
		if typeof(el) != TYPE_DICTIONARY:
			continue
		var kind := String(el.get("type", ""))
		if kind == "node":
			out["nodes"][int(el["id"])] = {"lat": float(el.get("lat", 0.0)), "lon": float(el.get("lon", 0.0))}
		elif kind == "way":
			out["ways"].append({
				"id": int(el["id"]),
				"tags": el.get("tags", {}),
				"node_ids": el.get("nodes", []),
			})
	out["ok"] = true
	return out


## Synchronous fetch through a transport. transport.call(url, query) must return
## {"code": int, "text": String}. Cached tiles are returned without a request.
func fetch_now(tile_key: String, south: float, west: float, north: float, east: float, transport: Callable) -> Dictionary:
	if _tiles.has(tile_key):
		return _tiles[tile_key]
	if _busy:
		return {"ok": false, "error": "a request is already outstanding"}
	_busy = true
	var reply: Dictionary = transport.call(ENDPOINT, build_query(south, west, north, east))
	_busy = false
	return _store(tile_key, int(reply.get("code", 0)), String(reply.get("text", "")))


## Asynchronous fetch over HTTPRequest. Emits tile_ready(tile_key, ok) when done.
## Returns false, without sending, if a request is already outstanding.
func request_live(tile_key: String, south: float, west: float, north: float, east: float, parent: Node) -> bool:
	if _tiles.has(tile_key):
		tile_ready.emit(tile_key, true)
		return true
	if _busy:
		return false
	_busy = true
	_http = HTTPRequest.new()
	_http.timeout = TIMEOUT_S
	parent.add_child(_http)
	_http.request_completed.connect(_on_live_completed.bind(tile_key))
	var headers := PackedStringArray(["User-Agent: " + USER_AGENT, "Content-Type: text/plain"])
	var err := _http.request(ENDPOINT, headers, HTTPClient.METHOD_POST, build_query(south, west, north, east))
	if err != OK:
		_finish_live()
		_store(tile_key, 0, "")
		tile_ready.emit(tile_key, false)
	return true


## Stream-Wire (step C): drop a parsed tile from memory when the camera leaves it.
func forget(tile_key: String) -> void:
	_tiles.erase(tile_key)


func has_tile(tile_key: String) -> bool:
	return _tiles.has(tile_key)


func tile(tile_key: String) -> Dictionary:
	return _tiles.get(tile_key, {})


func is_busy() -> bool:
	return _busy


func _on_live_completed(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray, tile_key: String) -> void:
	var ok_http := result == HTTPRequest.RESULT_SUCCESS and code == 200
	var text := body.get_string_from_utf8()
	_finish_live()
	if ok_http:
		reply_text.emit(tile_key, text)
	var stored := _store(tile_key, code if ok_http else (code if code != 0 else -result), text)
	tile_ready.emit(tile_key, bool(stored.get("ok", false)))


func _finish_live() -> void:
	_busy = false
	if _http != null:
		_http.queue_free()
		_http = null


## Store a reply. Only HTTP 200 with a parseable reply is cached; anything else
## is returned as an error and is not cached, so the next call asks again.
func _store(tile_key: String, code: int, text: String) -> Dictionary:
	if code != 200:
		return {"ok": false, "error": "HTTP %d" % code, "nodes": {}, "ways": []}
	var parsed := parse(text)
	if not bool(parsed["ok"]):
		return parsed
	_tiles[tile_key] = parsed
	return parsed
