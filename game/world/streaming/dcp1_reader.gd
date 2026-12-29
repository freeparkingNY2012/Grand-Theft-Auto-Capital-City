extends RefCounted
class_name DCP1Reader
## Godot reader for DCP1 version 1 (docs/tech/DCP1.md). Mirrors tools/pack/dcp1.py.
## Step 2.5.1. NOT RUN in the sandbox: no Godot here. Open this file in the editor
## to check it parses (MANUAL check). The zlib step uses COMPRESSION_DEFLATE; if the
## body fails its sha256 check in 2.6.1, that is the first place to look.

const MISSING := -2147483648
const COORD_SCALE := 10000000.0


## Returns {"header": Dictionary, "records": Array} or {"error": String}.
static func read_pack(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return {"error": "cannot open %s (%s)" % [path, error_string(FileAccess.get_open_error())]}
	var data := f.get_buffer(f.get_length())
	f.close()
	if data.size() < 10 or data.slice(0, 4).get_string_from_ascii() != "DCP1":
		return {"error": "not a DCP1 file"}
	var version := data.decode_u16(4)
	if version != 1:
		return {"error": "unsupported DCP1 version %d" % version}
	var hlen := data.decode_u32(6)
	var header_text := data.slice(10, 10 + hlen).get_string_from_utf8()
	var header = JSON.parse_string(header_text)
	if typeof(header) != TYPE_DICTIONARY:
		return {"error": "header is not a JSON object"}
	var body := data.slice(10 + hlen).decompress(int(header["body_len"]), FileAccess.COMPRESSION_DEFLATE)
	if body.size() != int(header["body_len"]):
		return {"error": "body length does not match the header"}
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(body)
	var digest := ctx.finish().hex_encode()
	if digest != header["body_sha256"]:
		return {"error": "body sha256 mismatch"}

	var pos := 0
	var n_str := body.decode_u32(pos)
	pos += 4
	var strings: Array = []
	for i in n_str:
		var ln := body.decode_u32(pos)
		pos += 4
		strings.append(body.slice(pos, pos + ln).get_string_from_utf8())
		pos += ln

	var records: Array = []
	var n_road := body.decode_u32(pos)
	pos += 4
	var road := _read_table(body, pos, n_road, ["id", "highway", "name", "lanes", "oneway", "maxspeed", "src", "pts_n", "lon_e7", "lat_e7"])
	pos = road["pos"]
	var ptr := 0
	for i in n_road:
		var k: int = road["cols"]["pts_n"][i]
		var pts: Array = []
		for j in range(ptr, ptr + k):
			pts.append(Vector2(road["cols"]["lon_e7"][j] / COORD_SCALE, road["cols"]["lat_e7"][j] / COORD_SCALE))
		ptr += k
		var c: Dictionary = road["cols"]
		records.append({
			"type": "road", "id": c["id"][i], "highway": strings[c["highway"][i]],
			"name": strings[c["name"][i]],
			"lanes": null if c["lanes"][i] == MISSING else c["lanes"][i],
			"oneway": c["oneway"][i],
			"maxspeed": null if c["maxspeed"][i] == MISSING else c["maxspeed"][i],
			"src": strings[c["src"][i]], "pts": pts,
		})

	var n_bld := body.decode_u32(pos)
	pos += 4
	var bld := _read_table(body, pos, n_bld, ["id", "name", "height_mm", "levels", "src", "pts_n", "lon_e7", "lat_e7"])
	ptr = 0
	for i in n_bld:
		var c: Dictionary = bld["cols"]
		var k: int = c["pts_n"][i]
		var pts: Array = []
		for j in range(ptr, ptr + k):
			pts.append(Vector2(c["lon_e7"][j] / COORD_SCALE, c["lat_e7"][j] / COORD_SCALE))
		ptr += k
		records.append({
			"type": "building", "id": c["id"][i], "name": strings[c["name"][i]],
			"height_m": null if c["height_mm"][i] == MISSING else c["height_mm"][i] / 1000.0,
			"levels": null if c["levels"][i] == MISSING else c["levels"][i],
			"src": strings[c["src"][i]], "pts": pts,
		})
	return {"header": header, "records": records}


## Reads one record table. pts_n has n values; lon_e7 and lat_e7 are flattened over all points.
static func _read_table(body: PackedByteArray, pos: int, n: int, fields: Array) -> Dictionary:
	var cols := {}
	var total := 0
	for f in fields:
		var length := total if (f == "lon_e7" or f == "lat_e7") else n
		var vals: Array = []
		var acc := 0
		for i in length:
			acc += body.decode_s64(pos + 8 * i)
			vals.append(acc)
		pos += 8 * length
		cols[f] = vals
		if f == "pts_n":
			for v in vals:
				total += v
	return {"cols": cols, "pos": pos}
