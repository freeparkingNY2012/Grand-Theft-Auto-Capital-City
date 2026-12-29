extends RefCounted
## DCP1 pack reader (GDScript). Mirrors tools/pack/dcp1.py read_pack.
##
## Reads a DCP1 binary pack: 4-byte magic "DCP1", 4-byte big-endian version,
## a UTF-8 JSON header terminated by a newline, then a zlib-compressed body.
## The body is columnar: for each record type (sorted by name) a
## length-prefixed type name, then one column per field. Integers are
## delta-coded signed 64-bit big-endian, floats are IEEE-754 doubles
## big-endian, strings are length-prefixed UTF-8, booleans are one byte.
##
## Returns a Dictionary: { "header": Dictionary, "records": Dictionary }.
## records maps type_name -> Array of field Dictionary per row.

const MAGIC: PackedByteArray = "DCP1".to_byte_array()
const VERSION: int = 1

## Field names and kinds per record type. Kind: 0=int(delta), 1=float, 2=str, 3=bool.
const KIND_INT: int = 0
const KIND_FLOAT: int = 1
const KIND_STR: int = 2
const KIND_BOOL: int = 3

const ROAD_FIELDS: Array = ["id", "x1", "y1", "x2", "y2", "width", "lanes", "oneway", "maxspeed", "name", "src"]
const ROAD_KINDS: Array = [KIND_INT, KIND_FLOAT, KIND_FLOAT, KIND_FLOAT, KIND_FLOAT, KIND_FLOAT, KIND_INT, KIND_BOOL, KIND_FLOAT, KIND_STR, KIND_STR]
const BUILDING_FIELDS: Array = ["id", "ring", "height", "levels", "name", "src"]
const BUILDING_KINDS: Array = [KIND_INT, KIND_STR, KIND_FLOAT, KIND_INT, KIND_STR, KIND_STR]


static func field_spec(type_name: String) -> Array:
	## Returns [field_names, kinds] for a record type, or [] if unknown.
	if type_name == "road":
		return [ROAD_FIELDS, ROAD_KINDS]
	if type_name == "building":
		return [BUILDING_FIELDS, BUILDING_KINDS]
	return []


static func read_pack(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("dcp1_reader: cannot open " + path)
		return {}
	var data: PackedByteArray = f.get_buffer(f.get_length())
	f.close()

	if data.size() < 8:
		push_error("dcp1_reader: file too short")
		return {}

	# Magic.
	if data.slice(0, 4) != MAGIC:
		push_error("dcp1_reader: bad magic")
		return {}

	# Version (big-endian uint32).
	var version: int = _be32(data, 4)
	if version != VERSION:
		push_error("dcp1_reader: unsupported version " + str(version))
		return {}

	# JSON header: from byte 8 to the first newline.
	var nl: int = -1
	var i: int = 8
	while i < data.size():
		if data[i] == 0x0A:
			nl = i
			break
		i += 1
	if nl == -1:
		push_error("dcp1_reader: no header newline")
		return {}
	var header: Dictionary = JSON.parse_string(data.slice(8, nl).utf8_text())
	if header == null:
		push_error("dcp1_reader: bad header JSON")
		return {}

	# Body: zlib-compressed. Godot's PackedByteArray.inflate decompresses it.
	var body_bytes: PackedByteArray = data.slice(nl + 1)
	var body: PackedByteArray = body_bytes.inflate()
	if body.size() == 0 and body_bytes.size() != 0:
		push_error("dcp1_reader: body inflate failed")
		return {}

	# body_len is verified. (sha256 is not checked here: GDScript has no
	# built-in sha256; the Python reader verifies it. See docs/tech/DCP1.md.)
	if body.size() != int(header.get("body_len", 0)):
		push_error("dcp1_reader: body length mismatch")
		return {}

	var records: Dictionary = _decode_body(body, header)
	return { "header": header, "records": records }


static func _be32(arr: PackedByteArray, off: int) -> int:
	return ((arr[off] << 24) | (arr[off + 1] << 16) | (arr[off + 2] << 8) | arr[off + 3]) & 0xFFFFFFFF


static func _be64_signed(arr: PackedByteArray, off: int) -> int:
	var v: int = ((arr[off] & 0xFF) << 56) | ((arr[off + 1] & 0xFF) << 48) \
		| ((arr[off + 2] & 0xFF) << 40) | ((arr[off + 3] & 0xFF) << 32) \
		| ((arr[off + 4] & 0xFF) << 24) | ((arr[off + 5] & 0xFF) << 16) \
		| ((arr[off + 6] & 0xFF) << 8) | (arr[off + 7] & 0xFF)
	if v >= (1 << 63):
		v -= (1 << 64)
	return v


static func _bytes_to_float(arr: PackedByteArray, off: int) -> float:
	## Big-endian IEEE-754 double from 8 bytes.
	var bits: int = ((arr[off] & 0xFF) << 56) | ((arr[off + 1] & 0xFF) << 48) \
		| ((arr[off + 2] & 0xFF) << 40) | ((arr[off + 3] & 0xFF) << 32) \
		| ((arr[off + 4] & 0xFF) << 24) | ((arr[off + 5] & 0xFF) << 16) \
		| ((arr[off + 6] & 0xFF) << 8) | (arr[off + 7] & 0xFF)
	var sign: int = (bits >> 63) & 1
	var exp: int = (bits >> 52) & 0x7FF
	var mant: int = bits & 0x0FFFFFFFFFFFFF
	var result: float = 0.0
	if exp == 0:
		if mant == 0:
			result = 0.0
		else:
			# Subnormal.
			result = float(mant) * pow(2.0, -1074.0)
	elif exp == 0x7FF:
		result = float(mant) * pow(2.0, 1023.0)  # Infinity / NaN approximation.
	else:
		result = (1.0 + float(mant) / float(1 << 52)) * pow(2.0, float(exp) - 1023.0)
	return -result if sign == 1 else result


static func _read_len_str(arr: PackedByteArray, pos: int) -> Array:
	## Returns [string, new_pos] for a length-prefixed UTF-8 string.
	var n: int = _be32(arr, pos)
	var text: String = arr.slice(pos + 4, pos + 4 + n).utf8_text()
	return [text, pos + 4 + n]


static func _decode_column(kind: int, arr: PackedByteArray, pos: int, count: int) -> Array:
	## Returns [values_array, new_pos].
	var values: Array = []
	var p: int = pos
	if kind == KIND_INT:
		var prev: int = 0
		for _i in count:
			var delta: int = _be64_signed(arr, p)
			p += 8
			prev = prev + delta
			values.append(prev)
	elif kind == KIND_FLOAT:
		for _i in count:
			values.append(_bytes_to_float(arr, p))
			p += 8
	elif kind == KIND_STR:
		for _i in count:
			var r: Array = _read_len_str(arr, p)
			values.append(r[0])
			p = r[1]
	elif kind == KIND_BOOL:
		for _i in count:
			values.append(arr[p] != 0)
			p += 1
	else:
		push_error("dcp1_reader: unknown field kind " + str(kind))
	return [values, p]


static func _decode_body(body: PackedByteArray, header: Dictionary) -> Dictionary:
	var records: Dictionary = {}
	var pos: int = 0
	var types: Array = header.get("records", {}).keys()
	types.sort()
	for type_name in types:
		var count: int = int(header["records"][type_name])
		if count == 0:
			continue
		var spec: Array = field_spec(type_name)
		if spec.is_empty():
			push_error("dcp1_reader: unknown record type " + type_name)
			return {}
		var names: Array = spec[0]
		var kinds: Array = spec[1]

		var r: Array = _read_len_str(body, pos)
		if r[0] != type_name:
			push_error("dcp1_reader: type name mismatch")
			return {}
		pos = r[1]

		var columns: Dictionary = {}
		for j in names.size():
			var cr: Array = _decode_column(kinds[j], body, pos, count)
			columns[names[j]] = cr[0]
			pos = cr[1]

		var rows: Array = []
		for row_i in count:
			var row: Dictionary = {}
			for j in names.size():
				row[names[j]] = columns[names[j]][row_i]
			rows.append(row)
		records[type_name] = rows
	return records
