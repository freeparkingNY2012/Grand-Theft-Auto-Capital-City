extends RefCounted
## DCP1 pack reader. Mirrors tools/pack/dcp1.py and follows docs/tech/DCP1.md.
##
## One static function, read_pack(path), returns:
##   { "header": <Dictionary>, "road": [record, ...], "building": [record, ...] }
## A record is a Dictionary: osm_id, xy (Array of [x_mm, y_mm] int pairs), and
## the named fields. ints are 64-bit GDScript ints, so UTM northing in
## millimetres (about 4.3e9) is safe; Vector2i is not, because it is 32-bit.
##
## The body is a zlib stream (RFC 1950: 2-byte header, deflate data, 4-byte
## adler32). Godot 4.4 has no Compression class in GDScript, so this uses
## PackedByteArray.decompress(), which needs the decompressed size; that is
## header key body_plain_length. Mode 1 is COMPRESSION_DEFLATE. Both the raw
## deflate payload (zlib header and trailer stripped) and the whole zlib stream
## are tried, because engines differ on which one mode 1 expects.

const MAGIC := "DCP1"
const VERSION := 1
## schema 2 appends twelve road columns (docs/tech/DCP2.md, D-054). This reader
## reads both record schemas; the container version stays 1.
const SCHEMA := 2
const SCHEMAS_READABLE := [1, 2]

const SRC_ENUM := ["OSM", "TIGER", "COUNTY", "DEM", "AERIAL", "PROC", "UNKNOWN"]
const SRC_ENUM_V1 := ["OSM", "TIGER", "COUNTY", "DEM", "AERIAL", "PROC"]

# Fixed field order per record type. Must match FIELDS in tools/pack/dcp1.py.
const FIELDS := {
	"road": [
		["osm_id", "i"], ["n_points", "i"], ["x_mm", "id"], ["y_mm", "id"],
		["highway", "str"], ["name", "str"], ["lanes", "i"], ["oneway", "i"],
		["maxspeed_kmh", "i"], ["src_highway", "e"], ["src_name", "e"],
		["src_lanes", "e"], ["src_oneway", "e"], ["src_maxspeed", "e"],
		# schema 2, appended (docs/tech/DCP2.md).
		["width_mm", "i"], ["bridge", "i"], ["tunnel", "i"], ["layer", "i"],
		["surface", "str"], ["sidewalk", "i"], ["src_width", "e"],
		["src_bridge", "e"], ["src_tunnel", "e"], ["src_layer", "e"],
		["src_surface", "e"], ["src_sidewalk", "e"],
	],
	"building": [
		["osm_id", "i"], ["n_points", "i"], ["x_mm", "id"], ["y_mm", "id"],
		["height_mm", "i"], ["levels", "i"], ["name", "str"],
		["src_height", "e"], ["src_levels", "e"], ["src_name", "e"],
	],
}

const RECORD_ORDER := ["road", "building"]

## Columns the road record had in schema 1, and the "nobody said" values for the
## twelve schema 2 columns, used when the file being read is schema 1.
const ROAD_V1_FIELDS := 14
const NEW_ROAD_DEFAULTS := {
	"width_mm": 0,
	"bridge": 0,
	"tunnel": 0,
	"layer": 0,
	"surface": "",
	"sidewalk": 0,
	"src_width": "UNKNOWN",
	"src_bridge": "UNKNOWN",
	"src_tunnel": "UNKNOWN",
	"src_layer": "UNKNOWN",
	"src_surface": "UNKNOWN",
	"src_sidewalk": "UNKNOWN",
}


## Read one pack from an absolute or res:// path. Returns {} and pushes an
## error when the file is missing or does not follow the spec.
static func read_pack(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("DCP1: cannot open %s (error %d)" % [path, FileAccess.get_open_error()])
		return {}
	var raw := file.get_buffer(file.get_length())
	file.close()

	if raw.size() < 10 or raw.slice(0, 4).get_string_from_ascii() != MAGIC:
		push_error("DCP1: %s is not a DCP1 file (bad magic)" % path)
		return {}
	var version: int = raw.decode_u16(4)
	var header_length: int = raw.decode_u32(6)
	if version != VERSION:
		push_error("DCP1: %s has version %d, this reader is %d" % [path, version, VERSION])
		return {}
	var header_end := 10 + header_length
	if header_end > raw.size():
		push_error("DCP1: %s header runs past the end of the file" % path)
		return {}
	var header_text := raw.slice(10, header_end).get_string_from_utf8()
	var parsed: Variant = JSON.parse_string(header_text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("DCP1: %s header is not a JSON object" % path)
		return {}
	var header: Dictionary = parsed
	var schema := int(header.get("schema", -1))
	if not SCHEMAS_READABLE.has(schema):
		push_error("DCP1: %s schema %s is not one this reader knows %s" % [path, str(schema), str(SCHEMAS_READABLE)])
		return {}

	var body := raw.slice(header_end, raw.size())
	if int(header.get("body_length", -1)) != body.size():
		push_error("DCP1: %s body_length does not match the file" % path)
		return {}
	var computed := _sha256(body)
	if String(header.get("body_sha256", "")) != computed:
		push_error("DCP1: %s body sha256 %s does not match the header" % [path, computed])
		return {}
	if body.size() < 6:
		push_error("DCP1: %s body is too short to be a zlib stream" % path)
		return {}

	var plain_length := int(header.get("body_plain_length", -1))
	if plain_length < 0:
		push_error("DCP1: %s header has no body_plain_length" % path)
		return {}
	# An empty body is legal (spec section 1): decompress(size=0) errors
	# in the engine, so skip inflation when body_plain_length is 0.
	var plain := PackedByteArray()
	if plain_length > 0:
		var payload := body.slice(2, body.size() - 4)
		plain = _inflate(payload, plain_length)
		if plain.size() != plain_length:
			plain = _inflate(body, plain_length)
	if plain.size() != plain_length:
		push_error("DCP1: %s body did not inflate to %d bytes" % [path, plain_length])
		return {}

	var cursor := [plain, 0]
	var out := {"header": header}
	var order: Array = header.get("record_order", [])
	var counts: Dictionary = header.get("record_counts", {})
	for rtype in order:
		if not FIELDS.has(rtype):
			push_error("DCP1: %s has unknown record type %s" % [path, str(rtype)])
			return {}
		var count := int(counts.get(rtype, 0))
		var columns := {}
		var fields: Array = FIELDS[rtype]
		if schema == 1 and rtype == "road":
			fields = FIELDS[rtype].slice(0, ROAD_V1_FIELDS)
		for field in fields:
			var field_name: String = field[0]
			var kind: String = field[1]
			var total := count
			if field_name in ["x_mm", "y_mm"]:
				if not columns.has("n_points"):
					push_error("DCP1: %s decodes points before n_points" % path)
					return {}
				var sum_points := 0
				for n in columns["n_points"]:
					sum_points += int(n)
				total = sum_points
			columns[field_name] = _decode_column(kind, cursor, total)
		var rows := _assemble(fields, columns, count)
		if schema == 1 and rtype == "road":
			for row in rows:
				for name in NEW_ROAD_DEFAULTS:
					row[name] = NEW_ROAD_DEFAULTS[name]
		out[rtype] = rows

	if int(cursor[1]) != plain.size():
		push_error("DCP1: %s has %d unread body bytes" % [path, plain.size() - int(cursor[1])])
		return {}
	return out


## Turn decoded columns into one Dictionary per record.
static func _assemble(fields: Array, columns: Dictionary, count: int) -> Array:
	var rows: Array = []
	var point_cursor := 0
	for i in count:
		var n := int(columns["n_points"][i])
		var row := {}
		for field in fields:
			var field_name: String = field[0]
			if field_name == "n_points":
				continue
			if field_name == "x_mm":
				var xy: Array = []
				for j in n:
					xy.append([int(columns["x_mm"][point_cursor + j]), int(columns["y_mm"][point_cursor + j])])
				row["xy"] = xy
			elif field_name == "y_mm":
				continue
			else:
				row[field_name] = columns[field_name][i]
		point_cursor += n
		rows.append(row)
	return rows


static func _decode_column(kind: String, cursor: Array, count: int) -> Array:
	var values: Array = []
	match kind:
		"i":
			for i in count:
				values.append(_unzigzag(_uvarint(cursor)))
		"id":
			var prev := 0
			for i in count:
				prev += _unzigzag(_uvarint(cursor))
				values.append(prev)
		"e":
			for i in count:
				var index := _uvarint(cursor)
				values.append(SRC_ENUM[index] if index < SRC_ENUM.size() else "UNKNOWN")
		"str":
			var unique := _uvarint(cursor)
			var dictionary: Array = []
			for i in unique:
				dictionary.append(_string(cursor))
			for i in count:
				var index := _uvarint(cursor)
				values.append(dictionary[index] if index < dictionary.size() else "")
		_:
			push_error("DCP1: unknown column kind %s" % kind)
	return values


static func _uvarint(cursor: Array) -> int:
	var buf: PackedByteArray = cursor[0]
	var pos: int = cursor[1]
	var value := 0
	var shift := 0
	while true:
		if pos >= buf.size():
			push_error("DCP1: truncated varint")
			cursor[1] = pos
			return value
		var byte: int = buf[pos]
		pos += 1
		value |= (byte & 0x7F) << shift
		if (byte & 0x80) == 0:
			break
		shift += 7
		if shift > 70:
			push_error("DCP1: varint too long")
			cursor[1] = pos
			return value
	cursor[1] = pos
	return value


static func _unzigzag(value: int) -> int:
	return (value >> 1) ^ -(value & 1)


static func _string(cursor: Array) -> String:
	var length := _uvarint(cursor)
	var buf: PackedByteArray = cursor[0]
	var pos: int = cursor[1]
	if pos + length > buf.size():
		push_error("DCP1: truncated string")
		cursor[1] = buf.size()
		return ""
	cursor[1] = pos + length
	return buf.slice(pos, pos + length).get_string_from_utf8()


## Inflate raw deflate (mode 1 = COMPRESSION_DEFLATE) to exactly `size` bytes.
static func _inflate(data: PackedByteArray, size: int) -> PackedByteArray:
	# A pack with no records has a zero-length body; PackedByteArray.decompress()
	# refuses a buffer size of zero, so an empty body is a valid empty result.
	if size == 0:
		return PackedByteArray()
	return data.decompress(size, 1)


static func _sha256(data: PackedByteArray) -> String:
	var context := HashingContext.new()
	context.start(HashingContext.HASH_SHA256)
	context.update(data)
	return context.finish().hex_encode()
