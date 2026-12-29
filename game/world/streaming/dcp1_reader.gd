class_name DCP1Reader
extends RefCounted
## Reads a DCP1 pack. Spec: docs/tech/DCP1.md. Python reference: tools/pack/dcp1.py.
##
## Usage: var pack := DCP1Reader.read_pack("res://...dcp1") -> Dictionary
## Returns {} and pushes an error when the file is not a valid DCP1 pack.
## Points come back as integer centimetres in UTM 18N, the same as the Python reader.
##
## Not yet run in Godot (step 2.5.1 is MANUAL and the sandbox has no Godot).
## Godot calls used: FileAccess.get_file_as_bytes, PackedByteArray.decode_u16/
## decode_u32/decode_s64, PackedByteArray.decompress_dynamic with COMPRESSION_DEFLATE
## (zlib stream, assumed to match Python zlib.compress), HashingContext SHA-256, JSON.parse_string.

const MAGIC := "DCP1"
const VERSION := 1

## Column order per record type, as in docs/tech/DCP1.md section 2.1.2.
const FIELDS := {
	"road": [["id", "int"], ["name", "text"], ["highway", "text"], ["lanes", "int"],
		["oneway", "int"], ["maxspeed_kmh", "int"], ["src", "text"]],
	"building": [["id", "int"], ["name", "text"], ["building", "text"], ["height_cm", "int"],
		["levels", "int"], ["src", "text"]],
}
const RECORD_TYPES := ["road", "building"]


static func read_pack(path: String) -> Dictionary:
	var data := FileAccess.get_file_as_bytes(path)
	if data.size() < 10:
		push_error("DCP1: file too short: %s" % path)
		return {}
	if data.slice(0, 4).get_string_from_ascii() != MAGIC:
		push_error("DCP1: bad magic in %s" % path)
		return {}
	var version := data.decode_u16(4)
	if version != VERSION:
		push_error("DCP1: unsupported version %d" % version)
		return {}
	var hlen := data.decode_u32(6)
	var header = JSON.parse_string(data.slice(10, 10 + hlen).get_string_from_utf8())
	if typeof(header) != TYPE_DICTIONARY:
		push_error("DCP1: header is not a JSON object")
		return {}
	var body := data.slice(10 + hlen)
	if body.size() != int(header["body_bytes"]):
		push_error("DCP1: body length does not match the header")
		return {}
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(body)
	if ctx.finish().hex_encode() != str(header["body_sha256"]):
		push_error("DCP1: body sha256 does not match the header")
		return {}

	var raw := body.decompress_dynamic(-1, FileAccess.COMPRESSION_DEFLATE)
	var pos := 0
	var nstr := raw.decode_u32(pos)
	pos += 4
	var table := PackedStringArray()
	for i in nstr:
		var ln := raw.decode_u16(pos)
		pos += 2
		table.append(raw.slice(pos, pos + ln).get_string_from_utf8())
		pos += ln

	var out := {"pack_id": header["pack_id"], "bounds_utm": header["bounds_utm"], "counts": header["counts"]}
	for rtype in RECORD_TYPES:
		var n := raw.decode_u32(pos)
		pos += 4
		var cols := {}
		for f in FIELDS[rtype]:
			var r := _undelta(raw, pos, n)
			cols[f[0]] = r[0]
			pos = r[1]
		var counts_r := _undelta(raw, pos, n)
		var counts: Array = counts_r[0]
		pos = counts_r[1]
		var total := 0
		for c in counts:
			total += c
		var xs_r := _undelta(raw, pos, total)
		pos = xs_r[1]
		var ys_r := _undelta(raw, pos, total)
		pos = ys_r[1]
		var xs: Array = xs_r[0]
		var ys: Array = ys_r[0]

		var recs: Array = []
		var k := 0
		for i in n:
			var rec := {}
			for f in FIELDS[rtype]:
				var v = cols[f[0]][i]
				rec[f[0]] = table[v] if f[1] == "text" else v
			var pts: Array = []
			for j in counts[i]:
				pts.append(Vector2i(xs[k], ys[k]))
				k += 1
			rec["points"] = pts
			recs.append(rec)
		out[rtype] = recs
	return out


## Reads n delta-coded s64 values from buf at pos. Returns [values, new_pos].
static func _undelta(buf: PackedByteArray, pos: int, n: int) -> Array:
	var values: Array = []
	var prev := 0
	for i in n:
		var d := buf.decode_s64(pos)
		pos += 8
		var v := d if i == 0 else prev + d
		values.append(v)
		prev = v
	return [values, pos]
