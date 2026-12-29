class_name DCP1Reader
extends RefCounted
## Godot reader for DCP1 packs (docs/tech/DCP1.md, step 2.5.1).
## Static read_pack(path) -> Dictionary with "header" and "records" keys,
## or {"error": "..."} when the file is not a valid pack. Record shape
## matches the Python writer input (tools/pack/dcp1.py): a Dictionary per
## record with "type", the schema fields, and "nodes" (road) or "ring"
## (building) as arrays of [lon, lat] pairs.

const GEOMETRY := {
	"road": ["nodes", "node_offsets", "node_lons", "node_lats"],
	"building": ["ring", "ring_offsets", "ring_lons", "ring_lats"],
}


static func read_pack(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return {"error": "cannot open pack: " + path}
	if f.get_length() < 8:
		return {"error": "pack too short: " + path}
	var magic := f.get_buffer(4).get_string_from_ascii()
	if magic != "DCP1":
		return {"error": "bad magic: " + magic}
	var header_len := f.get_32()
	var header_bytes := f.get_buffer(header_len)
	var header: Dictionary = JSON.parse_string(header_bytes.get_string_from_utf8())
	if header.is_empty():
		return {"error": "header is not valid JSON"}
	var body_len := int(header["body_len"])
	var body := f.get_buffer(body_len)
	if body.size() != body_len:
		return {"error": "truncated body"}
	var raw_len := int(header["body_raw_len"])
	var raw := body.decompress(raw_len, FileAccess.COMPRESSION_DEFLATE)
	if raw.size() != raw_len:
		return {"error": "decompressed length mismatch: got %d want %d" % [raw.size(), raw_len]}
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(raw)
	if ctx.finish().hex_encode() != String(header["body_sha256"]):
		return {"error": "body sha256 mismatch"}
	var decoded := {}  # "rtype:name" -> Array of values
	var pos := 0
	var columns: Array = header["columns"]
	var counts: Dictionary = header["record_counts"]
	for col_v in columns:
		var col: Dictionary = col_v
		var rtype := String(col["record_type"])
		var name := String(col["name"])
		var kind := String(col["kind"])
		var geom: Array = GEOMETRY[rtype]
		var count := int(counts[rtype])
		if name == geom[1]:
			count += 1
		elif name == geom[2] or name == geom[3]:
			var offs: Array = decoded[rtype + ":" + geom[1]]
			count = int(offs[offs.size() - 1])
		var values: Array = []
		if kind == "int64-delta":
			var prev := 0
			for i in count:
				var delta := raw.decode_s64(pos)
				pos += 8
				prev = delta if i == 0 else prev + delta
				values.append(prev)
		elif kind == "float64":
			for i in count:
				values.append(raw.decode_double(pos))
				pos += 8
		elif kind == "utf8":
			for i in count:
				var n := raw.decode_u32(pos)
				pos += 4
				values.append(raw.slice(pos, pos + n).get_string_from_utf8())
				pos += n
		else:
			return {"error": "unknown column kind: " + kind}
		decoded[rtype + ":" + name] = values
	if pos != raw.size():
		return {"error": "trailing body bytes: pos %d of %d" % [pos, raw.size()]}
	var records: Array = []
	for rtype in ["road", "building"]:
		var geom2: Array = GEOMETRY[rtype]
		var offsets: Array = decoded[rtype + ":" + geom2[1]]
		var lons: Array = decoded[rtype + ":" + geom2[2]]
		var lats: Array = decoded[rtype + ":" + geom2[3]]
		for i in int(counts[rtype]):
			var rec := {"type": rtype}
			for col_v in columns:
				var col2: Dictionary = col_v
				if String(col2["record_type"]) != rtype:
					continue
				var cname := String(col2["name"])
				if cname == geom2[1] or cname == geom2[2] or cname == geom2[3]:
					continue
				rec[cname] = decoded[rtype + ":" + cname][i]
			var pts: Array = []
			for j in range(int(offsets[i]), int(offsets[i + 1])):
				pts.append([lons[j], lats[j]])
			rec[geom2[0]] = pts
			records.append(rec)
	return {"header": header, "records": records}
