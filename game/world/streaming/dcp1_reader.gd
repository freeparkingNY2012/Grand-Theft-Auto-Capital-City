class_name Dcp1Reader
extends RefCounted

const MAGIC := "DCP1"
const VERSION := 1


static func _read_int64_col(sp: StreamPeerBuffer, count: int) -> Array[int]:
	var vals: Array[int] = []
	vals.resize(count)
	var prev: int = 0
	for i in range(count):
		prev += sp.get_64()
		vals[i] = prev
	return vals


static func _read_int32_col(sp: StreamPeerBuffer, count: int) -> Array[int]:
	var vals: Array[int] = []
	vals.resize(count)
	var prev: int = 0
	for i in range(count):
		prev += sp.get_32()
		vals[i] = prev
	return vals


static func _read_float_col(sp: StreamPeerBuffer, count: int) -> Array[float]:
	var vals: Array[float] = []
	vals.resize(count)
	for i in range(count):
		vals[i] = sp.get_float()
	return vals


static func _read_str_col(sp: StreamPeerBuffer, count: int) -> Array[String]:
	var vals: Array[String] = []
	vals.resize(count)
	for i in range(count):
		var slen: int = sp.get_u16()
		var raw: PackedByteArray = sp.get_data(slen)[1]
		vals[i] = raw.get_string_from_utf8()
	return vals


static func _read_geom_col(sp: StreamPeerBuffer, count: int) -> Array:
	var vals: Array = []
	vals.resize(count)
	for i in range(count):
		var npts: int = sp.get_u32()
		var pts: Array = []
		pts.resize(npts)
		for j in range(npts):
			var x: float = sp.get_float()
			var y: float = sp.get_float()
			pts[j] = Vector2(x, y)
		vals[i] = pts
	return vals


static func read_pack(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("Dcp1Reader: cannot open %s" % path)
		return {}
	var raw: PackedByteArray = f.get_buffer(f.get_length())
	f.close()

	if raw.size() < 12 or raw.slice(0, 4).get_string_from_ascii() != MAGIC:
		push_error("Dcp1Reader: invalid magic in %s" % path)
		return {}

	var hdr_sp := StreamPeerBuffer.new()
	hdr_sp.data_array = raw.slice(4, 12)
	hdr_sp.big_endian = false
	var version: int = hdr_sp.get_u32()
	var header_len: int = hdr_sp.get_u32()
	if version != VERSION:
		push_error("Dcp1Reader: unsupported version %d" % version)
		return {}

	var header_end: int = 12 + header_len
	var header_str: String = raw.slice(12, header_end).get_string_from_utf8()
	var header_var = JSON.parse_string(header_str)
	if typeof(header_var) != TYPE_DICTIONARY:
		push_error("Dcp1Reader: invalid JSON header")
		return {}
	var header: Dictionary = header_var

	var compressed: PackedByteArray = raw.slice(header_end, raw.size())
	var body: PackedByteArray = compressed.decompress_dynamic(-1, FileAccess.COMPRESSION_DEFLATE)

	var hc := HashingContext.new()
	hc.start(HashingContext.HASH_SHA256)
	hc.update(body)
	var actual_sha: String = hc.finish().hex_encode()
	if actual_sha != str(header.get("body_sha256", "")):
		push_error("Dcp1Reader: body sha256 mismatch")
		return {}

	var counts: Dictionary = header.get("counts", {})
	var n_roads: int = int(counts.get("roads", 0))
	var n_buildings: int = int(counts.get("buildings", 0))

	var sp := StreamPeerBuffer.new()
	sp.data_array = body
	sp.big_endian = false

	var r_ids := _read_int64_col(sp, n_roads)
	var r_hwy := _read_str_col(sp, n_roads)
	var r_name := _read_str_col(sp, n_roads)
	var r_lanes := _read_int32_col(sp, n_roads)
	var r_oneway := _read_int32_col(sp, n_roads)
	var r_maxspeed := _read_float_col(sp, n_roads)
	var r_points := _read_geom_col(sp, n_roads)
	var r_src := _read_str_col(sp, n_roads)

	var roads: Array = []
	roads.resize(n_roads)
	for i in range(n_roads):
		roads[i] = {
			"id": r_ids[i],
			"highway": r_hwy[i],
			"name": r_name[i],
			"lanes": r_lanes[i],
			"oneway": r_oneway[i],
			"maxspeed": r_maxspeed[i],
			"points": r_points[i],
			"src": r_src[i],
		}

	var b_ids := _read_int64_col(sp, n_buildings)
	var b_type := _read_str_col(sp, n_buildings)
	var b_name := _read_str_col(sp, n_buildings)
	var b_height := _read_float_col(sp, n_buildings)
	var b_levels := _read_int32_col(sp, n_buildings)
	var b_footprint := _read_geom_col(sp, n_buildings)
	var b_src := _read_str_col(sp, n_buildings)

	var buildings: Array = []
	buildings.resize(n_buildings)
	for i in range(n_buildings):
		buildings[i] = {
			"id": b_ids[i],
			"building": b_type[i],
			"name": b_name[i],
			"height": b_height[i],
			"levels": b_levels[i],
			"footprint": b_footprint[i],
			"src": b_src[i],
		}

	return {
		"header": header,
		"roads": roads,
		"buildings": buildings,
	}
