# DCP1 v1 reader for Godot 4.4 (step 2.5.1). Same job as read_pack in tools/pack/dcp1.py.
# Spec: docs/tech/DCP1.md. Not yet opened in the Godot editor (no Godot in the sandbox):
# UNVERIFIED until the step 2.5.2 test scene runs (CI or owner machine).
class_name DCP1Reader
extends RefCounted

const MAGIC := "DCP1"


# Returns {} on error (and pushes an error), otherwise a Dictionary with
# pack_id, bounds, counts, records = {"road": [dict,...], "building": [dict,...]}.
static func read_pack(path: String) -> Dictionary:
	var data := FileAccess.get_file_as_bytes(path)
	if data.size() < 10:
		push_error("DCP1: file missing or too short: " + path)
		return {}
	if data.slice(0, 4).get_string_from_ascii() != MAGIC:
		push_error("DCP1: bad magic in " + path)
		return {}
	var version := data.decode_u16(4)
	if version != 1:
		push_error("DCP1: unknown version %d" % version)
		return {}
	var hlen := data.decode_u32(6)
	var header_text := data.slice(10, 10 + hlen).get_string_from_utf8()
	var header = JSON.parse_string(header_text)
	if typeof(header) != TYPE_DICTIONARY:
		push_error("DCP1: header is not JSON")
		return {}
	var body := data.slice(10 + hlen)
	if body.size() != int(header["body_len"]):
		push_error("DCP1: body_len mismatch")
		return {}
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(body)
	if ctx.finish().hex_encode() != String(header["body_sha256"]):
		push_error("DCP1: body_sha256 mismatch")
		return {}
	var payload := body.decompress(int(header["payload_len"]), FileAccess.COMPRESSION_DEFLATE)
	if payload.size() != int(header["payload_len"]):
		push_error("DCP1: payload did not decompress to payload_len")
		return {}
	var records := {}
	var pos := 0
	for rtype in ["road", "building"]:
		var count := int(header["counts"][rtype])
		var cols := {}
		for field in header["fields"][rtype]:
			var name := String(field[0])
			var enc := String(field[1])
			var result := _decode_column(payload, pos, count, enc)
			if result.is_empty():
				return {}
			cols[name] = result["values"]
			pos = int(result["pos"])
		var rows: Array = []
		for i in range(count):
			var row := {}
			for name in cols:
				row[name] = cols[name][i]
			rows.append(row)
		records[rtype] = rows
	if pos != payload.size():
		push_error("DCP1: bytes left over after the last column")
		return {}
	return {
		"pack_id": header["pack_id"],
		"bounds": header["bounds"],
		"counts": header["counts"],
		"records": records,
	}


static func _decode_column(buf: PackedByteArray, pos: int, count: int, enc: String) -> Dictionary:
	var values: Array = []
	if enc == "i64d":
		var acc := 0
		for i in range(count):
			var d := buf.decode_s64(pos)
			pos += 8
			acc = d if i == 0 else acc + d
			values.append(acc)
	elif enc == "f64":
		for i in range(count):
			values.append(buf.decode_double(pos))
			pos += 8
	elif enc == "u8":
		for i in range(count):
			values.append(buf[pos])
			pos += 1
	elif enc == "str":
		for i in range(count):
			var n := buf.decode_u32(pos)
			pos += 4
			values.append(buf.slice(pos, pos + n).get_string_from_utf8())
			pos += n
	else:
		push_error("DCP1: unknown encoding " + enc)
		return {}
	return {"values": values, "pos": pos}
