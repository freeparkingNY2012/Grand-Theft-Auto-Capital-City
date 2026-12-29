extends RefCounted
## DCP1 pack reader — the Godot side of docs/tech/DCP1.md.
##
## The same format that tools/pack/dcp1.py writes: magic `DCP1`, a 2-byte version,
## a 4-byte header length, a JSON header, then a zlib body of little-endian 64-bit
## columns where the first value is absolute and every later value is the delta
## from the one before it. Column order is the header's `fields` order, then the
## geometry block: part prefix, vertex prefix, x, y.
##
##     var pack := Dcp1Reader.read_pack("res://out/packs/test/P_0_0.dcp1")
##     if not pack["ok"]:
##         push_error(pack["error"])
##     else:
##         for road in pack["records"]["road"]:
##             print(road["osm_id"], road["geom"].size())
##
## Nothing here guesses: every check the document lists is done, and a pack that
## fails one comes back with `ok = false` and a sentence saying which.

const MAGIC := "DCP1"
const VERSION := 1
const RECORD_TYPES := ["building", "road"]
const FIELDS := {
	"building": ["osm_id", "levels", "levels_src", "height_mm", "height_mm_src",
		"name", "name_src"],
	"road": ["osm_id", "class", "lanes", "lanes_src", "oneway", "maxspeed_kph",
		"maxspeed_src", "name", "name_src"],
}

const SRC := {"PROC": 0, "OSM": 1, "TIGER": 2, "COUNTY": 3, "DEM": 4, "AERIAL": 5}
const ROAD_CLASS := {
	"unknown": 0, "motorway": 1, "trunk": 2, "primary": 3, "secondary": 4,
	"tertiary": 5, "residential": 6, "service": 7, "footway": 8, "other": 9,
}


static func _fail(message: String) -> Dictionary:
	return {"ok": false, "error": message, "header": {}, "records": {}}


## Read one pack. Returns {ok, error, header, records}; records maps a record type
## to an Array of Dictionaries whose `geom` is an Array of [x_mm, y_mm] vertices
## for a road, and an Array of rings for a building.
static func read_pack(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return _fail("no pack at %s" % path)
	var bytes := FileAccess.get_file_as_bytes(path)
	if bytes.size() < 10:
		return _fail("%s: %d bytes is too short to be a pack" % [path, bytes.size()])
	if bytes.slice(0, 4).get_string_from_ascii() != MAGIC:
		return _fail("%s: not a pack (magic is not %s)" % [path, MAGIC])

	var version := bytes.decode_u16(4)
	if version != VERSION:
		return _fail("%s: DCP1 version %d is not supported (this reader knows %d)"
			% [path, version, VERSION])

	var header_len := bytes.decode_u32(6)
	if bytes.size() < 10 + header_len:
		return _fail("%s: header says %d bytes, %d present"
			% [path, header_len, bytes.size() - 10])
	var header_text := bytes.slice(10, 10 + header_len).get_string_from_utf8()
	var parsed = JSON.parse_string(header_text)
	if typeof(parsed) != TYPE_DICTIONARY:
		return _fail("%s: header is not a JSON object" % path)
	var header: Dictionary = parsed

	var body_bytes: int = int(header.get("body_bytes", 0))
	var compressed := bytes.slice(10 + header_len)
	if body_bytes <= 0:
		return _fail("%s: header has no body_bytes" % path)
	var body := compressed.decompress(body_bytes, FileAccess.COMPRESSION_DEFLATE)
	if body.size() != body_bytes:
		return _fail("%s: body is %d bytes, header says %d" % [path, body.size(), body_bytes])

	var sha := _sha256_hex(body)
	if sha != String(header.get("body_sha256", "")):
		return _fail("%s: body does not match its hash" % path)

	var strings: Array = header.get("strings", [""])
	var counts: Dictionary = header.get("counts", {})
	var fields_by_type: Dictionary = header.get("fields", {})
	var geometry: Dictionary = header.get("geometry", {})
	var order: Array = header.get("record_types", RECORD_TYPES)

	var records := {}
	var offset := 0
	for kind in order:
		var n: int = int(counts.get(kind, 0))
		var fields: Array = fields_by_type.get(kind, FIELDS.get(kind, []))
		var columns := {}
		for field in fields:
			var column := _decode_column(body, offset, n)
			if not column["ok"]:
				return _fail("%s: %s.%s: %s" % [path, kind, field, column["error"]])
			columns[field] = column["values"]
			offset = column["offset"]

		var geom_info: Dictionary = geometry.get(kind, {})
		var part_count := int(geom_info.get("parts", 0))
		var vertex_count := int(geom_info.get("vertices", 0))
		var part_prefix := _decode_column(body, offset, n + 1)
		if not part_prefix["ok"]:
			return _fail("%s: %s part prefix: %s" % [path, kind, part_prefix["error"]])
		offset = part_prefix["offset"]
		var vertex_prefix := _decode_column(body, offset, part_count + 1)
		if not vertex_prefix["ok"]:
			return _fail("%s: %s vertex prefix: %s" % [path, kind, vertex_prefix["error"]])
		offset = vertex_prefix["offset"]
		var xs := _decode_column(body, offset, vertex_count)
		if not xs["ok"]:
			return _fail("%s: %s x: %s" % [path, kind, xs["error"]])
		offset = xs["offset"]
		var ys := _decode_column(body, offset, vertex_count)
		if not ys["ok"]:
			return _fail("%s: %s y: %s" % [path, kind, ys["error"]])
		offset = ys["offset"]

		var list := []
		for i in n:
			var record := {}
			for field in fields:
				var value: int = columns[field][i]
				if String(field) == "name":
					record[field] = strings[value] if value >= 0 and value < strings.size() else ""
				else:
					record[field] = value
			var parts := _parts_of_record(i, part_prefix["values"],
				vertex_prefix["values"], xs["values"], ys["values"])
			record["geom"] = parts[0] if String(kind) == "road" and parts.size() == 1 else parts
			list.append(record)
		records[kind] = list

	if offset != body.size():
		return _fail("%s: %d bytes left over at the end of the body; header and body disagree"
			% [path, body.size() - offset])

	return {"ok": true, "error": "", "header": header, "records": records}


## One column: `count` little-endian 64-bit values, the first absolute and the rest
## deltas from the value before. Returns {ok, error, values, offset}.
static func _decode_column(body: PackedByteArray, offset: int, count: int) -> Dictionary:
	var needed := 8 * count
	if offset + needed > body.size():
		var left := body.size() - offset
		return {"ok": false, "error": "body is short: wants %d bytes, %d left" % [needed, left],
			"values": [], "offset": offset}
	var values := []
	values.resize(count)
	var previous := 0
	for i in count:
		var stored := body.decode_s64(offset + 8 * i)
		previous = stored if i == 0 else previous + stored
		values[i] = previous
	return {"ok": true, "error": "", "values": values, "offset": offset + needed}


## Rebuild one record's geometry from the prefixes and the vertex columns.
static func _parts_of_record(index: int, part_prefix: Array, vertex_prefix: Array,
		xs: Array, ys: Array) -> Array:
	var first_part: int = part_prefix[index]
	var last_part: int = part_prefix[index + 1]
	var parts := []
	for part in range(first_part, last_part):
		var first_vertex: int = vertex_prefix[part]
		var last_vertex: int = vertex_prefix[part + 1]
		var ring := []
		for v in range(first_vertex, last_vertex):
			ring.append([xs[v], ys[v]])
		parts.append(ring)
	return parts


## SHA-256 of the uncompressed body, without decoding the records. The parity
## script compares this with the same function on the Python side, because two
## zlib builds may compress the same body to different bytes.
static func body_sha256(path: String) -> String:
	if not FileAccess.file_exists(path):
		return ""
	var bytes := FileAccess.get_file_as_bytes(path)
	if bytes.size() < 10 or bytes.slice(0, 4).get_string_from_ascii() != MAGIC:
		return ""
	var header_len := bytes.decode_u32(6)
	var header_text := bytes.slice(10, 10 + header_len).get_string_from_utf8()
	var parsed = JSON.parse_string(header_text)
	if typeof(parsed) != TYPE_DICTIONARY:
		return ""
	var body_bytes: int = int(parsed.get("body_bytes", 0))
	if body_bytes <= 0:
		return ""
	var body := bytes.slice(10 + header_len).decompress(body_bytes, FileAccess.COMPRESSION_DEFLATE)
	if body.size() != body_bytes:
		return ""
	return _sha256_hex(body)


static func _sha256_hex(data: PackedByteArray) -> String:
	var context := HashingContext.new()
	context.start(HashingContext.HASH_SHA256)
	context.update(data)
	return context.finish().hex_encode()
