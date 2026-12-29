## Dcp1Reader - reads DCP1 pack files (see docs/tech/DCP1.md).
##
## UNVERIFIED: there is no Godot binary in the build sandbox (docs/DECISIONS.md
## D-017). This file was written to mirror tools/pack/dcp1.py exactly, but it has
## NOT been opened in the Godot editor and has NOT been run. CI on main
## (tools/shot.sh / tools/parity.sh) is the only place this is confirmed.
## Known fragility: PackedByteArray.decompress(..., COMPRESSION_ZLIB) and the
## HashingContext SHA-256 call are the two API points most likely to need
## adjustment against the actual Godot version; the DCP1 body is a Python zlib
## stream (RFC 1950). If CI shows the zlib stream cannot be read, the Python
## writer and this file switch to gzip (wording-only change to the spec, logged
## as a D-number).
class_name Dcp1Reader
extends RefCounted

const VERSION := 1
const SCHEMA_VERSION := 1

const ROAD_FIELDS := [
	["id", "i32"],
	["src", "str"],
	["highway", "str"],
	["name", "str"],
	["lanes", "i32"],
	["oneway", "str"],
	["maxspeed", "i32"],
	["geom", "geom"],
]
const BUILDING_FIELDS := [
	["id", "i32"],
	["src", "str"],
	["building", "str"],
	["name", "str"],
	["height", "i32"],
	["levels", "i32"],
	["geom", "geom"],
]
const TYPE_FIELDS := {"roads": ROAD_FIELDS, "buildings": BUILDING_FIELDS}
const TYPE_ORDER := ["roads", "buildings"]


static func _fail(message: String) -> Dictionary:
	push_error("Dcp1Reader: " + message)
	return {}


static func _read_u32(b: PackedByteArray, pos: int) -> int:
	return b.decode_u32(pos)


static func _zigzag_decode(zz: int) -> int:
	return (zz >> 1) ^ -(zz & 1)


static func _read_varint(b: PackedByteArray, pos: int) -> Array:
	# Returns [value, new_pos]; [null, new_pos] on truncation.
	var result := 0
	var shift := 0
	while true:
		var byte := b.decode_u8(pos)
		pos += 1
		result |= (byte & 0x7f) << shift
		if (byte & 0x80) == 0:
			return [_zigzag_decode(result), pos]
		shift += 7
		if shift > 70:
			return [null, pos]


static func _sha256_hex(b: PackedByteArray) -> String:
	var ctx := HashingContext.new()
	if ctx.start(HashingContext.HASH_SHA256) != OK:
		return ""
	ctx.update(b)
	return ctx.finish().hex_encode()


static func _read_column(view: PackedByteArray, pos: int, kind: String, count: int) -> Array:
	# Returns [values, new_pos], or [] on truncated data.
	match kind:
		"i32":
			var values := []
			var prev := 0
			for i in range(count):
				var result := _read_varint(view, pos)
				if result[0] == null:
					return []
				prev += result[0]
				pos = result[1]
				values.append(prev)
			return [values, pos]
		"str":
			var values := []
			for i in range(count):
				if pos + 4 > view.size():
					return []
				var length := _read_u32(view, pos)
				pos += 4
				if pos + length > view.size():
					return []
				values.append(view.slice(pos, pos + length).get_string_from_utf8())
				pos += length
			return [values, pos]
		"geom":
			var values := []
			for i in range(count):
				if pos + 4 > view.size():
					return []
				var nverts := _read_u32(view, pos)
				pos += 4
				var vertices := []
				var prev_lon := 0
				var prev_lat := 0
				for j in range(nverts):
					var r_lon := _read_varint(view, pos)
					if r_lon[0] == null:
						return []
					var r_lat := _read_varint(view, r_lon[1])
					if r_lat[0] == null:
						return []
					prev_lon += r_lon[0]
					prev_lat += r_lat[0]
					pos = r_lat[1]
					vertices.append(Vector2(prev_lon / 10000000.0, prev_lat / 10000000.0))
				values.append(vertices)
			return [values, pos]
		_:
			return []


static func read_pack(path: String) -> Dictionary:
	var bytes := FileAccess.get_file_as_bytes(path)
	if bytes.size() < 9:
		return _fail("file too small for DCP1 header: " + path)
	if bytes[0] != 68 or bytes[1] != 67 or bytes[2] != 80 or bytes[3] != 49:
		return _fail("bad magic (expected DCP1)")
	if bytes[4] != VERSION:
		return _fail("unsupported version %d" % bytes[4])

	var header_len := _read_u32(bytes, 5)
	var header_end := 9 + header_len
	if bytes.size() < header_end:
		return _fail("header truncated")

	var header_text := bytes.slice(9, header_end).get_string_from_utf8()
	var json := JSON.new()
	var err := json.parse(header_text)
	if err != OK or not (json.data is Dictionary):
		return _fail("header is not a valid JSON object")
	var header: Dictionary = json.data
	if int(header.get("schema_version", -1)) != SCHEMA_VERSION:
		return _fail("unsupported schema_version")

	var body := bytes.slice(header_end, bytes.size())
	var digest := _sha256_hex(body)
	if digest.is_empty():
		return _fail("HashingContext SHA-256 failed")
	if str(header.get("body_sha256", "")) != digest:
		return _fail("body sha256 mismatch (corrupt pack?)")

	var raw := body.decompress(1 << 20, COMPRESSION_ZLIB)
	if raw.is_empty():
		return _fail("body is not a zlib stream this Godot can read (see header note)")

	var view := raw
	var pos := 0
	var records := {}
	var counts: Dictionary = header.get("counts", {})
	var failed := false
	var fail_message := ""
	for type_name in TYPE_ORDER:
		var count := int(counts.get(type_name, 0))
		if pos + 4 > view.size():
			failed = true
			fail_message = "%s count truncated" % type_name
			break
		var body_count := _read_u32(view, pos)
		if body_count != count:
			failed = true
			fail_message = "%s count mismatch (header %d, body %d)" % [type_name, count, body_count]
			break
		pos += 4
		var columns := {}
		for field_pair in TYPE_FIELDS[type_name]:
			var field: String = field_pair[0]
			var kind: String = field_pair[1]
			var decoded := _read_column(view, pos, kind, count)
			if decoded.is_empty():
				failed = true
				fail_message = "%s.%s truncated" % [type_name, field]
				break
			columns[field] = decoded[0]
			pos = decoded[1]
		if failed:
			break
		var rows := []
		for i in range(count):
			var row: Dictionary = {}
			for field_pair in TYPE_FIELDS[type_name]:
				var field: String = field_pair[0]
				row[field] = columns[field][i]
			rows.append(row)
		records[type_name] = rows
	if failed:
		return _fail(fail_message)
	if pos != view.size():
		return _fail("trailing bytes after body")
	records["header"] = header
	return records
