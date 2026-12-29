extends RefCounted
## Chunked heightfield meshes from DTM1 tiles (prototype step 5.1.6;
## DTM1 reading and tile building step 5.3.2).
##
## build_arrays() turns a grid of heights (metres, rows of columns) into
## plain Packed arrays: one vertex per sample, one normal per vertex from
## the height gradient, two triangles per grid cell. It touches no scene
## state, so it can run on a WorkerThreadPool task; make_mesh() wraps the
## arrays in an ArrayMesh and must be called on the main thread (the
## road_mesh.gd pattern).
##
## Coordinates: column index is east (+X), row index is north (-Z, the Godot
## convention), spacing_m is the sample spacing in metres. Row 0 is the
## southern edge. The caller places the mesh; vertices here are chunk-local.

## heights: Array of rows, each an Array of floats (metres). Returns
## {"vertex", "normal", "index", "rows", "cols"}; empty input returns empty
## arrays so callers can say "nothing built" instead of crashing.
static func build_arrays(heights: Array, spacing_m: float) -> Dictionary:
	var packed_vertex := PackedVector3Array()
	var packed_normal := PackedVector3Array()
	var packed_index := PackedInt32Array()
	var rows := heights.size()
	var cols := 0
	if rows > 0:
		cols = (heights[0] as Array).size()
	if rows < 2 or cols < 2:
		return {"vertex": packed_vertex, "normal": packed_normal, "index": packed_index, "rows": rows, "cols": cols}
	for r in rows:
		for c in cols:
			var h := float((heights[r] as Array)[c])
			packed_vertex.append(Vector3(float(c) * spacing_m, h, -float(r) * spacing_m))
			var dh_east := _slope(heights, r, c, 0, 1, spacing_m)
			var dh_north := _slope(heights, r, c, 1, 0, spacing_m)
			# Surface y = h(east, north) placed at z = -north, so the normal
			# is (-dh/deast, 1, dh/dnorth) before normalisation.
			packed_normal.append(Vector3(-dh_east, 1.0, dh_north).normalized())
	for r in rows - 1:
		for c in cols - 1:
			var a := r * cols + c
			var b := a + 1
			var d := a + cols
			var e := d + 1
			packed_index.append_array(PackedInt32Array([a, d, b, b, d, e]))
	return {"vertex": packed_vertex, "normal": packed_normal, "index": packed_index, "rows": rows, "cols": cols}


## Central-difference slope in metres per metre along (d_row, d_col),
## clamped at the grid edges. Zero when the neighbour is out of range on a
## one-wide axis.
static func _slope(heights: Array, row: int, col: int, d_row: int, d_col: int, spacing_m: float) -> float:
	if spacing_m <= 0.0:
		return 0.0
	var rows := heights.size()
	var cols := (heights[0] as Array).size()
	var r_hi := mini(row + d_row, rows - 1)
	var r_lo := maxi(row - d_row, 0)
	var c_hi := mini(col + d_col, cols - 1)
	var c_lo := maxi(col - d_col, 0)
	var dist := float((r_hi - r_lo) + (c_hi - c_lo)) * spacing_m
	if dist <= 0.0:
		return 0.0
	var h_hi := float((heights[r_hi] as Array)[c_hi])
	var h_lo := float((heights[r_lo] as Array)[c_lo])
	return (h_hi - h_lo) / dist


## Wrap build_arrays() output in a mesh. Call on the main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex", PackedVector3Array()).size()) == 0:
		return mesh
	var packed: Array = []
	packed.resize(Mesh.ARRAY_MAX)
	packed[Mesh.ARRAY_VERTEX] = arrays["vertex"]
	packed[Mesh.ARRAY_NORMAL] = arrays["normal"]
	packed[Mesh.ARRAY_INDEX] = arrays["index"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, packed)
	return mesh


## Read one DTM1 tile (docs/tech/TERRAIN.md). Mirrors tools/terrain/dtm.py
## and the inflate idiom of dcp1_reader.gd: PackedByteArray.decompress()
## needs the decompressed size (header body_plain_length), mode 1 is
## COMPRESSION_DEFLATE, and both the raw deflate payload and the whole zlib
## stream are tried. Returns {} (after push_error) on any mismatch, else
## {header, samples_dm} with samples_dm[row][col] int decimetres, row 0 south.
static func read_dtm(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("DTM1: cannot open %s" % path)
		return {}
	var raw := file.get_buffer(file.get_length())
	file.close()
	if raw.size() < 10 or raw.slice(0, 4).get_string_from_utf8() != "DTM1":
		push_error("DTM1: %s is not a DTM1 file (bad magic)" % path)
		return {}
	var version := raw.decode_u16(4)
	var header_length := raw.decode_u32(6)
	if version != 1 or 10 + header_length > raw.size():
		push_error("DTM1: %s unsupported version %d or truncated header" % [path, version])
		return {}
	var header: Dictionary = JSON.parse_string(raw.slice(10, 10 + header_length).get_string_from_utf8())
	if header.is_empty() or str(header.get("format", "")) != "DTM1":
		push_error("DTM1: %s header did not parse" % path)
		return {}
	var body := raw.slice(10 + header_length)
	if body.size() != int(header.get("body_length", -1)):
		push_error("DTM1: %s body length disagrees with its header" % path)
		return {}
	var plain_length := int(header.get("body_plain_length", 0))
	var plain := _inflate(body.slice(2, body.size() - 4), plain_length)
	if plain.size() != plain_length:
		plain = _inflate(body, plain_length)
	if plain.size() != plain_length:
		push_error("DTM1: %s body did not inflate to %d bytes" % [path, plain_length])
		return {}
	var columns := int(header.get("columns", 0))
	var rows := int(header.get("rows", 0))
	if columns <= 0 or rows <= 0 or plain_length != columns * rows * 2:
		push_error("DTM1: %s sample count disagrees with its header" % path)
		return {}
	var samples: Array = []
	for r in rows:
		var line: Array = []
		for c in columns:
			line.append(plain.decode_s16((r * columns + c) * 2))
		samples.append(line)
	return {"header": header, "samples_dm": samples}


static func _inflate(data: PackedByteArray, size: int) -> PackedByteArray:
	if size <= 0:
		return PackedByteArray()
	return data.decompress(size, 1)


## Build chunk-local arrays from a read_dtm() result: decimetres become
## metres, nodata posts become 0.0 m (the caller decides display; water and
## hole handling arrive with the streamed scene, step 5.3.4). Returns the
## build_arrays() dictionary; x/z are chunk-local (origin at the tile's
## south-west post), placement from bounds_mm/post_m is the caller's job.
static func build_arrays_from_dtm(tile: Dictionary) -> Dictionary:
	var header: Dictionary = tile.get("header", {})
	var samples: Array = tile.get("samples_dm", [])
	var nodata := int(header.get("nodata", -32768))
	var heights: Array = []
	for line in samples:
		var row: Array = []
		for value in line:
			row.append(0.0 if int(value) == nodata else float(value) / 10.0)
		heights.append(row)
	return build_arrays(heights, float(header.get("post_m", 0.0)))


static func make_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.42, 0.48, 0.32)
	mat.roughness = 1.0
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat
