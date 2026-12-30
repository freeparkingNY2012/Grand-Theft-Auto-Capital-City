extends Node

## OSM live data client (LIVE_STREAMING.md step A).
##
## Asks Overpass for roads, buildings, water and landuse around one tile,
## parses the response, and returns records with the same src provenance the
## packs use: OSM, PROC, UNKNOWN. Coordinates are EPSG:32618 (UTM 18N)
## millimetres, matching the DCP1 record shape used by dcp1_reader.gd.
##
## One request per tile, one outstanding request per client, never per frame.
## The client owns one HTTPRequest child node. Call fetch() to start a request;
## results arrive through on_ready / on_error callbacks.

const SRC_OSM := "OSM"
const SRC_PROC := "PROC"
const SRC_UNKNOWN := "UNKNOWN"

const SRC_ENUM := ["OSM", "TIGER", "COUNTY", "DEM", "AERIAL", "PROC", "UNKNOWN"]

## Overpass API endpoint. The sandbox can reach overpass.kumi.systems.
var endpoint := "https://overpass.kumi.systems/api/interpreter"

## One Overpass QL query per tile. south, west, north, east in degrees WGS84.
## Repeated for each way/relation type because Overpass QL needs the bbox
## on every selector. out body returns tags and member refs; > recurses to
## member nodes; out skel qt returns node coordinates.
var query_template := """[out:json][timeout:25];
(
  way["highway"](%f,%f,%f,%f);
  way["building"](%f,%f,%f,%f);
  relation["building"](%f,%f,%f,%f);
  way["natural"="water"](%f,%f,%f,%f);
  way["waterway"](%f,%f,%f,%f);
  relation["natural"="water"](%f,%f,%f,%f);
  relation["waterway"](%f,%f,%f,%f);
  way["landuse"](%f,%f,%f,%f);
);
out body;
>;
out skel qt;
"""

var _request: HTTPRequest
var _busy := false
var _tile_id := ""
var _pending_bounds: Array = []

## Called with (records: Dictionary, tile_id: String) when a fetch completes.
var on_ready: Callable
## Called with (error: String, tile_id: String) when a fetch fails.
var on_error: Callable

## Last raw response body (for caching / inspection).
var last_response: String = ""
## SHA-256 hex of the last response body.
var last_response_hash: String = ""
## ISO-8601 time of the last fetch attempt.
var last_fetch_time: String = ""

## WGS84 / UTM 18N constants (tools/fuse/utm.py, water_mesh.gd).
const A_M := 6378137.0
const F_M := 1.0 / 298.257223563
const E2 := 2.0 * F_M - F_M * F_M
const EP2 := E2 / (1.0 - E2)
const K0 := 0.9996
const LON0 := -75.0 * PI / 180.0
const FALSE_EASTING := 500000.0
const FALSE_NORTHING := 0.0
const _E4 := E2 * E2
const _E6 := _E4 * E2
const _M0 := A_M * (1.0 - E2 / 4.0 - 3.0 * _E4 / 64.0 - 5.0 * _E6 / 256.0)
const _M2 := A_M * (3.0 * E2 / 8.0 + 3.0 * _E4 / 32.0 + 45.0 * _E6 / 1024.0)
const _M4 := A_M * (15.0 * _E4 / 256.0 + 45.0 * _E6 / 1024.0)
const _M6 := A_M * (35.0 * _E6 / 3072.0)

func _ready() -> void:
	_request = HTTPRequest.new()
	add_child(_request)
	_request.request_completed.connect(_on_request_completed)

## Start one request for one tile. Returns false if a request is already
## in flight (one outstanding request per client). bounds = [west, south,
## east, north] in degrees WGS84.
func fetch(tile_id: String, bounds: Array) -> bool:
	if _busy:
		return false
	_busy = true
	_tile_id = tile_id
	_pending_bounds = bounds
	var query := String.format(query_template, [
		bounds[1], bounds[0], bounds[3], bounds[2],
		bounds[1], bounds[0], bounds[3], bounds[2],
		bounds[1], bounds[0], bounds[3], bounds[2],
		bounds[1], bounds[0], bounds[3], bounds[2],
		bounds[1], bounds[0], bounds[3], bounds[2],
		bounds[1], bounds[0], bounds[3], bounds[2],
		bounds[1], bounds[0], bounds[3], bounds[2],
		bounds[1], bounds[0], bounds[3], bounds[2],
	])
	var headers := ["Content-Type: application/json"]
	var body := query.encode_to_utf8()
	_request.request(endpoint, headers, HTTPClient.METHOD_POST, body)
	last_fetch_time = _iso_now()
	return true

## True while a request is outstanding.
func is_busy() -> bool:
	return _busy

## The tile id of the current/in-flight request, or "" when idle.
func tile_id() -> String:
	return _tile_id

## Parse an Overpass JSON response into records with src provenance.
## Returns {roads: [...], buildings: [...], water: [...], landuse: [...]}
## Each record carries osm_id, xy (int64 mm EPSG:32618), named fields and
## src_* tags. Static: safe to call from a test without network.
static func parse_response(json_text: String) -> Dictionary:
	var parsed: Variant = JSON.parse_string(json_text)
	if parsed == null or typeof(parsed) != TYPE_DICTIONARY:
		push_error("osm_client: response is not a JSON object")
		return {}
	var data: Dictionary = parsed
	var elements: Array = data.get("elements", [])
	if typeof(elements) != TYPE_ARRAY:
		return {}

	# Index nodes by id for coordinate lookup.
	var nodes: Dictionary = {}
	var ways: Array = []
	for el in elements:
		if typeof(el) != TYPE_DICTIONARY:
			continue
		var etype: String = String(el.get("type", ""))
		if etype == "node":
			var eid: int = int(el.get("id", -1))
			var lat: float = float(el.get("lat", 0))
			var lon: float = float(el.get("lon", 0))
			nodes[eid] = [lat, lon]
		elif etype == "way":
			ways.append(el)

	var roads: Array = []
	var buildings: Array = []
	var water: Array = []
	var landuse: Array = []

	for el in ways:
		var record := _way_to_record(el, nodes)
		if record == null:
			continue
		var rtype: String = String(record.get("rtype", ""))
		var rec: Dictionary = record.duplicate()
		rec.erase("rtype")
		if rtype == "road":
			roads.append(rec)
		elif rtype == "building":
			buildings.append(rec)
		elif rtype == "water":
			water.append(rec)
		elif rtype == "landuse":
			landuse.append(rec)

	return {
		"roads": roads,
		"buildings": buildings,
		"water": water,
		"landuse": landuse,
	}

## Classify one way element and build a record with an rtype key.
## Returns null when the way has too few valid node references.
func _way_to_record(el: Dictionary, nodes: Dictionary) -> Dictionary:
	var tags: Dictionary = el.get("tags", {})
	if typeof(tags) != TYPE_DICTIONARY:
		tags = {}
	var eid: int = int(el.get("id", -1))
	var nodes_refs: Array = el.get("nodes", [])
	if typeof(nodes_refs) != TYPE_ARRAY:
		nodes_refs = []

	var xy: Array = []
	var valid: bool = true
	for nid in nodes_refs:
		var node: Array = nodes.get(int(nid), [])
		if node.size() < 2:
			valid = false
			break
		var e_n := to_utm18n(float(node[1]), float(node[0]))  # lon, lat -> easting, northing (metres)
		xy.append([int(e_n.x * 1000.0), int(e_n.y * 1000.0)])

	if not valid or xy.size() < 2:
		return null

	var highway: Variant = tags.get("highway", null)
	var building: Variant = tags.get("building", null)
	var natural: Variant = tags.get("natural", "")
	var waterway: Variant = tags.get("waterway", "")
	var landuse_tag: Variant = tags.get("landuse", "")

	if highway != null:
		return _road_record(eid, tags, xy)
	if building != null:
		return _building_record(eid, tags, xy)
	if natural == "water" or waterway != "" or natural == "riverbank" or natural == "reservoir":
		return _water_record(eid, tags, xy)
	if landuse_tag != "":
		return _landuse_record(eid, tags, xy)
	return null

func _road_record(osm_id: int, tags: Dictionary, xy: Array) -> Dictionary:
	var highway := _str(tags.get("highway", ""))
	var name := _str(tags.get("name", ""))
	var lanes := _opt_int(tags.get("lanes", null), 0)
	var oneway := _oneway_int(tags.get("oneway", null))
	var maxspeed := _maxspeed_int(tags.get("maxspeed", null))
	var width := _opt_int(tags.get("width", null), 0)
	var bridge := _bool_int(tags.get("bridge", null))
	var tunnel := _bool_int(tags.get("tunnel", null))
	var layer := _opt_int(tags.get("layer", null), 0)
	var surface := _str(tags.get("surface", ""))
	var sidewalk := _bool_int(tags.get("sidewalk", null))

	return {
		"rtype": "road",
		"osm_id": osm_id,
		"xy": xy,
		"highway": highway,
		"name": name,
		"lanes": lanes,
		"oneway": oneway,
		"maxspeed_kmh": maxspeed,
		"src_highway": SRC_OSM,
		"src_name": SRC_OSM if name != "" else SRC_UNKNOWN,
		"src_lanes": SRC_OSM if tags.has("lanes") else SRC_PROC,
		"src_oneway": SRC_OSM if tags.has("oneway") else SRC_PROC,
		"src_maxspeed": SRC_OSM if tags.has("maxspeed") else SRC_PROC,
		"width_mm": width,
		"bridge": bridge,
		"tunnel": tunnel,
		"layer": layer,
		"surface": surface,
		"sidewalk": sidewalk,
		"src_width": SRC_OSM if tags.has("width") else SRC_PROC,
		"src_bridge": SRC_OSM if tags.has("bridge") else SRC_PROC,
		"src_tunnel": SRC_OSM if tags.has("tunnel") else SRC_PROC,
		"src_layer": SRC_OSM if tags.has("layer") else SRC_PROC,
		"src_surface": SRC_OSM if tags.has("surface") else SRC_PROC,
		"src_sidewalk": SRC_OSM if tags.has("sidewalk") else SRC_PROC,
	}

func _building_record(osm_id: int, tags: Dictionary, xy: Array) -> Dictionary:
	var levels := _opt_int(tags.get("building:levels", null), 0)
	var height_mm := levels * 3200  # 3.2 m per level in millimetres
	var name := _str(tags.get("name", ""))
	var height_tag := tags.get("height", null)

	return {
		"rtype": "building",
		"osm_id": osm_id,
		"xy": xy,
		"height_mm": height_mm,
		"levels": levels,
		"name": name,
		"src_height": SRC_OSM if height_tag != null else (SRC_PROC if levels > 0 else SRC_UNKNOWN),
		"src_levels": SRC_OSM if tags.has("building:levels") else SRC_PROC,
		"src_name": SRC_OSM if name != "" else SRC_UNKNOWN,
	}

func _water_record(osm_id: int, tags: Dictionary, xy: Array) -> Dictionary:
	var natural := _str(tags.get("natural", ""))
	var waterway := _str(tags.get("waterway", ""))
	return {
		"rtype": "water",
		"osm_id": osm_id,
		"xy": xy,
		"natural": natural,
		"waterway": waterway,
		"src_type": SRC_OSM,
	}

func _landuse_record(osm_id: int, tags: Dictionary, xy: Array) -> Dictionary:
	var landuse := _str(tags.get("landuse", ""))
	return {
		"rtype": "landuse",
		"osm_id": osm_id,
		"xy": xy,
		"landuse": landuse,
		"src_landuse": SRC_OSM,
	}

func _str(v: Variant) -> String:
	if v == null:
		return ""
	return String(v)

func _opt_int(v: Variant, default: int) -> int:
	if v == null:
		return default
	return int(String(v))

func _oneway_int(v: Variant) -> int:
	if v == null:
		return 0
	var s := String(v).to_lower()
	if s == "yes" or s == "true" or s == "1":
		return 1
	if s == "no" or s == "false" or s == "0" or s == "-1" or s == "reverse":
		return 0
	return 0

func _maxspeed_int(v: Variant) -> int:
	if v == null:
		return 0
	var s := String(v)
	var num := ""
	for ch in s:
		if ch >= '0' and ch <= '9':
			num += ch
	if num == "":
		return 0
	return int(num)

func _bool_int(v: Variant) -> int:
	if v == null:
		return 0
	var s := String(v).to_lower()
	if s == "yes" or s == "true" or s == "1":
		return 1
	return 0

## WGS84 lon/lat (degrees) -> UTM 18N (easting, northing) metres.
## Same maths as tools/fuse/utm.py and water_mesh.gd.
static func to_utm18n(lon: float, lat: float) -> Vector2:
	var phi := deg_to_rad(lat)
	var lam := deg_to_rad(lon)
	var sin_phi := sin(phi)
	var cos_phi := cos(phi)
	var tan_phi := tan(phi)
	var n := A_M / sqrt(1.0 - E2 * sin_phi * sin_phi)
	var t := tan_phi * tan_phi
	var c := EP2 * cos_phi * cos_phi
	var a := cos_phi * (lam - LON0)
	var a2 := a * a
	var a3 := a2 * a
	var a4 := a2 * a2
	var a5 := a4 * a
	var a6 := a3 * a3
	var easting := FALSE_EASTING + K0 * n * (
		a
		+ (1.0 - t + c) * a3 / 6.0
		+ (5.0 - 18.0 * t + t * t + 72.0 * c - 58.0 * EP2) * a5 / 120.0
	)
	var northing := K0 * (
		_meridional_arc(phi)
		+ n * tan_phi * (
			a2 / 2.0
			+ (5.0 - t + 9.0 * c + 4.0 * c * c) * a4 / 24.0
			+ (61.0 - 58.0 * t + t * t + 600.0 * c - 330.0 * EP2) * a6 / 720.0
		)
	)
	return Vector2(easting, northing)

static func _meridional_arc(phi: float) -> float:
	return _M0 * phi - _M2 * sin(2.0 * phi) + _M4 * sin(4.0 * phi) - _M6 * sin(6.0 * phi)

## HTTPRequest completion callback.
func _on_request_completed(result: int, response_code: int, headers: PackedStringArray, body: PackedByteArray) -> void:
	_busy = false
	var tile_id := _tile_id
	_tile_id = ""

	if result != HTTPClient.REQUEST_RESULT_SUCCESS:
		if on_error != null:
			on_error.call("HTTP request failed: %d" % result, tile_id)
		return

	if response_code < 200 or response_code >= 300:
		if on_error != null:
			on_error.call("HTTP %d from %s" % [response_code, endpoint], tile_id)
		return

	var text := body.get_string_from_utf8()
	last_response = text
	_sha256(text)

	var records := parse_response(text)
	if on_ready != null:
		on_ready.call(records, tile_id)

func _iso_now() -> String:
	var time := Time.get_datetime_dict_from_system()
	return "%04d-%02d-%02dT%02d:%02d:%02d" % [
		time.year, time.month, time.day,
		time.hour, time.minute, time.second
	]

func _sha256(data: String) -> void:
	var context := HashingContext.new()
	context.start(HashingContext.HASH_SHA256)
	context.update(data.to_utf8())
	last_response_hash = context.finish().hex_encode()
