extends RefCounted
## DCP1 pack reader. Mirrors tools/pack/dcp1.py and follows docs/tech/DCP1.md.
##
## One static function, read_pack(path: String) -> Dictionary. On success it
## returns the same shape as the Python reader:
##   {"version": 1, "schema_version": 1, "pack_id": String,
##    "bounds": Dictionary or null, "record_counts": Dictionary,
##    "body_sha256": String, "records": {type_name: [record, ...]}}
## A record is a Dictionary; fields absent in the pack are absent here too.
## On any error it pushes an error and returns an empty Dictionary.
##
## Layout: magic "DCP1", u32le header length, JSON header, then the body
## (columnar payload, zlib-compressed). Godot's decompress() needs the output
## size up front, which is header key body_plain_length; mode 1 is
## COMPRESSION_DEFLATE. Both the raw deflate payload (2-byte zlib header and
## 4-byte adler trailer stripped) and the whole zlib stream are tried,
## because engines differ on which one mode 1 expects.

const MAGIC := "DCP1"
const FORMAT_VERSION := 1
const KIND_INT := 0
const KIND_FLOAT := 1
const KIND_STR := 2


static func read_pack(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("DCP1: cannot open %s (error %d)" % [path, FileAccess.get_open_error()])
		return {}
	var raw := file.get_buffer(file.get_length())
	file.close()

	if raw.size() < 8 or raw.slice(0, 4).get_string_from_ascii() != MAGIC:
		push_error("DCP1: %s is not a DCP1 file (bad magic)" % path)
		return {}
	var header_length: int = raw.decode_u32(4)
	var header_end := 8 + header_length
	if header_end > raw.size():
		push_error("DCP1: %s header runs past the end of the file" % path)
		return {}
	var parsed: Variant = JSON.parse_string(raw.slice(8, header_end).get_string_from_utf8())
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("DCP1: %s header is not a JSON object" % path)
		return {}
	var header: Dictionary = parsed
	if int(header.get("version", -1)) != FORMAT_VERSION:
		push_error("DCP1: %s has version %s, this reader is %d" % [path, str(header.get("version")), FORMAT_VERSION])
		return {}

	var body := raw.slice(header_end, raw.size())
	var computed := _sha256_hex(body)
	if String(header.get("body_sha256", "")) != computed:
		push_error("DCP1: %s body sha256 %s does not match the header" % [path, computed])
		return {}
	var plain_length := int(header.get("body_plain_length", -1))
	if plain_length < 0 or body.size() < 6:
		push_error("DCP1: %s header has no usable body_plain_length" % path)
		return {}
	var plain := _inflate(body.slice(2, body.size() - 4), plain_length)
	if plain.size() != plain_length:
		plain = _inflate(body, plain_length)
	if plain.size() != plain_length:
		push_error("DCP1: %s body did not inflate to %d bytes" % [path, plain_length])
		return {}

	var cursor := [plain, 0]
	var records := {}
	while int(cursor[1]) < plain.size():
		var type_name := _read_string_with_u8_length(cursor)
		var count: int = plain.decode_u32(int(cursor[1]))
		cursor[1] = int(cursor[1]) + 4
		var field_count: int = plain.decode_u16(int(cursor[1]))
		cursor[1] = int(cursor[1]) + 2
		var fields: Array = []
		for _i in field_count:
			fields.append(_read_string_with_u8_length(cursor))
		var rows: Array = []
		for _i in count:
			rows.append({})
		for field_name in fields:
			_decode_column(cursor, count, str(field_name), rows)
		records[type_name] = rows
	if int(cursor[1]) != plain.size():
		push_error("DCP1: %s has %d unread body bytes" % [path, plain.size() - int(cursor[1])])
		return {}

	return {
		"version": header.get("version"),
		"schema_version": header.get("schema_version"),
		"pack_id": header.get("pack_id"),
		"bounds": header.get("bounds"),
		"record_counts": header.get("record_counts"),
		"body_sha256": header.get("body_sha256"),
		"records": records,
	}


static func _decode_column(cursor: Array, count: int, field_name: String, rows: Array) -> void:
	var buf: PackedByteArray = cursor[0]
	var pos: int = cursor[1]
	var bitmap_len := (count + 7) / 8
	if pos + bitmap_len + 1 > buf.size():
		push_error("DCP1: truncated column %s" % field_name)
		cursor[1] = buf.size()
		return
	var present: Array = []
	for i in count:
		if (buf[pos + i / 8] >> (i % 8)) & 1 == 1:
			present.append(i)
	pos += bitmap_len
	var kind: int = buf[pos]
	pos += 1
	cursor[1] = pos
	match kind:
		KIND_INT:
			var prev := 0
			for idx in present:
				prev += _unzigzag(_uvarint(cursor))
				rows[int(idx)][field_name] = prev
		KIND_FLOAT:
			for idx in present:
				var p: int = cursor[1]
				rows[int(idx)][field_name] = buf.decode_double(p)
				cursor[1] = p + 8
		KIND_STR:
			for idx in present:
				rows[int(idx)][field_name] = _read_string_with_u16_length(cursor)
		_:
			push_error("DCP1: unknown column kind %d for %s" % [kind, field_name])


static func _read_string_with_u8_length(cursor: Array) -> String:
	var buf: PackedByteArray = cursor[0]
	var pos: int = cursor[1]
	if pos >= buf.size():
		cursor[1] = buf.size()
		return ""
	var length: int = buf[pos]
	pos += 1
	if pos + length > buf.size():
		push_error("DCP1: truncated length-prefixed string")
		cursor[1] = buf.size()
		return ""
	cursor[1] = pos + length
	return buf.slice(pos, pos + length).get_string_from_utf8()


static func _read_string_with_u16_length(cursor: Array) -> String:
	var buf: PackedByteArray = cursor[0]
	var pos: int = cursor[1]
	if pos + 2 > buf.size():
		push_error("DCP1: truncated string column")
		cursor[1] = buf.size()
		return ""
	var length: int = buf.decode_u16(pos)
	pos += 2
	if pos + length > buf.size():
		push_error("DCP1: truncated string value")
		cursor[1] = buf.size()
		return ""
	cursor[1] = pos + length
	return buf.slice(pos, pos + length).get_string_from_utf8()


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


## Inflate raw deflate (mode 1 = COMPRESSION_DEFLATE) to exactly `size` bytes.
static func _inflate(data: PackedByteArray, size: int) -> PackedByteArray:
	if size <= 0:
		return PackedByteArray()
	return data.decompress(size, 1)


static func _sha256_hex(data: PackedByteArray) -> String:
	var context := HashingContext.new()
	context.start(HashingContext.HASH_SHA256)
	context.update(data)
	return context.finish().hex_encode()
