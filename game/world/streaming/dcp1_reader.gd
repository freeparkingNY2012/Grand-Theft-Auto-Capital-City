extends RefCounted
## DCP1 pack reader for Godot (see docs/tech/DCP1.md).
##
## Mirrors tools/pack/dcp1.py: it reads a DCP1 pack file and returns the same
## records the Python reader returns. A DCP1 file is: magic "DCP1" (4 B),
## version (1 B), header length (4 B little-endian), a JSON header, then a
## zlib-compressed columnar body. Integer columns are delta-coded; points
## columns are count-prefixed delta-coded int sequences.
##
## Static function: read_pack(path: String) -> Array[Dictionary].

const MAGIC := [0x44, 0x43, 0x50, 0x31]  # "DCP1"
const VERSION := 1
const TYPE_INT := "i"
const TYPE_FLOAT := "f"
const TYPE_STRING := "s"
const KIND_SCALAR := "scalar"
const KIND_POINTS := "points"


## Read a DCP1 pack from `path` and return an array of record dictionaries.
## Returns an empty array on any error (a pushed error explains the cause).
static func read_pack(path: String) -> Array:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("dcp1_reader: cannot open %s" % path)
		return []
	var data: PackedByteArray = file.get_buffer(file.get_length())
	file.close()

	if data.size() < 9:
		push_error("dcp1_reader: file too short (%d bytes)" % data.size())
		return []

	# Magic.
	for i in 4:
		if data[i] != MAGIC[i]:
			push_error("dcp1_reader: bad magic")
			return []

	var version: int = data[4]
	if version != VERSION:
		push_error("dcp1_reader: unsupported version %d" % version)
		return []

	# Header length (4 bytes little-endian unsigned).
	var header_len := _read_u32(data, 5)

	# JSON header.
	var header_bytes := data.slice(9, 9 + header_len)
	var header_str := _bytes_to_string(header_bytes)
	var header = JSON.parse_string(header_str)
	if typeof(header) != TYPE_DICT:
		push_error("dcp1_reader: header is not a JSON object")
		return []

	# Body: zlib-compressed remainder.
	var body_start := 9 + header_len
	var compressed := data.slice(body_start, data.size())
	var body := Zlib.decompress(compressed)

	var field_names: Array = header["field_names"]
	var field_types: Array = header["field_types"]
	var field_kinds: Array = header.get("field_kinds", [])
	var record_count: int = header["record_count"]

	var pos := 0
	var columns: Array = []
	for i in range(field_names.size()):
		var t: String = _byte_to_char(body[pos])
		pos += 1
		var kind: String = field_kinds[i] if i < field_kinds.size() else KIND_SCALAR
		var result := _decode_column(body, pos, t, kind, record_count)
		pos = result[1]
		columns.append(result[0])

	# Reassemble records: record i takes value i from every column.
	var records: Array = []
	for i in range(record_count):
		var rec := {}
		for j in range(field_names.size()):
			rec[field_names[j]] = columns[j][i]
		records.append(rec)
	return records


## Read 4 bytes as an unsigned 32-bit little-endian int.
static func _read_u32(body: PackedByteArray, pos: int) -> int:
	return (body[pos] & 0xFF) | ((body[pos + 1] & 0xFF) << 8) | ((body[pos + 2] & 0xFF) << 16) | ((body[pos + 3] & 0xFF) << 24)


## Read 4 bytes as a signed 32-bit little-endian int.
static func _read_i32(body: PackedByteArray, pos: int) -> int:
	var v := _read_u32(body, pos)
	if v >= 0x80000000:
		v -= 0x100000000
	return v


## Decode 32-bit IEEE-754 float from 4 bytes (manual, no API dependency).
static func _read_f32(body: PackedByteArray, pos: int) -> float:
	var v := _read_u32(body, pos)
	var sign := 1.0
	if (v & 0x80000000) != 0:
		sign = -1.0
	var exp := (v >> 23) & 0xFF
	var mant := v & 0x7FFFFF
	if exp == 0:
		# Subnormal or zero.
		return sign * float(mant) * 2.0 ** -149.0
	if exp == 0xFF:
		return sign * INF if mant == 0 else sign * NAN
	return sign * (1.0 + float(mant) / 8388608.0) * 2.0 ** float(exp - 127)


## Decode one column. Returns [values, new_pos] where values is an array of
## length record_count.
static func _decode_column(body: PackedByteArray, pos: int, type_tag: String, kind: String, record_count: int) -> Array:
	if type_tag == TYPE_INT:
		if kind == KIND_POINTS:
			return _decode_points(body, pos, record_count)
		return _decode_int_column(body, pos, record_count)
	if type_tag == TYPE_FLOAT:
		return _decode_float_column(body, pos, record_count)
	if type_tag == TYPE_STRING:
		return _decode_string_column(body, pos, record_count)
	push_error("dcp1_reader: unknown type tag %s" % type_tag)
	return [Array(), pos]


## Decode a plain delta-coded int column.
static func _decode_int_column(body: PackedByteArray, pos: int, record_count: int) -> Array:
	var values: Array = []
	var prev := 0
	for _ in range(record_count):
		prev = prev + _read_i32(body, pos)
		pos += 4
		values.append(prev)
	return [values, pos]


## Decode a points column: per record, a count then (x, y) pairs, all in one
## continuous delta-coded int sequence.
static func _decode_points(body: PackedByteArray, pos: int, record_count: int) -> Array:
	var values: Array = []
	var prev := 0
	for _ in range(record_count):
		prev = prev + _read_i32(body, pos)
		pos += 4
		var count := prev
		var points: Array = []
		for _ in range(count):
			prev = prev + _read_i32(body, pos)
			pos += 4
			var x := prev
			prev = prev + _read_i32(body, pos)
			pos += 4
			var y := prev
			points.append([x, y])
		values.append(points)
	return [values, pos]


## Decode a float column.
static func _decode_float_column(body: PackedByteArray, pos: int, record_count: int) -> Array:
	var values: Array = []
	for _ in range(record_count):
		values.append(_read_f32(body, pos))
		pos += 4
	return [values, pos]


## Decode a string column: 2-byte little-endian length, then UTF-8 bytes.
static func _decode_string_column(body: PackedByteArray, pos: int, record_count: int) -> Array:
	var values: Array = []
	for _ in range(record_count):
		var len := body[pos] | (body[pos + 1] << 8)
		pos += 2
		var s := _bytes_to_string(body.slice(pos, pos + len))
		pos += len
		values.append(s)
	return [values, pos]


## Convert a PackedByteArray of bytes to a UTF-8 String.
static func _bytes_to_string(bytes: PackedByteArray) -> String:
	return bytes.to_string()


## Convert a single byte to its ASCII character.
static func _byte_to_char(b: int) -> String:
	return String.chr(b)
