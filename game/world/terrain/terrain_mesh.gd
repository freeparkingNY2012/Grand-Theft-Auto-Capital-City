extends RefCounted
## Terrain chunk meshes (GDScript). Step 5.3.2.
##
## One ArrayMesh per DTM1 tile (docs/tech/TERRAIN.md: 33 x 33 int16 decimetre
## samples, row 0 at the south edge, zlib-compressed body). This module reads a
## .dtm tile, turns its samples into a heightfield mesh, and builds it on a
## WorkerThreadPool thread; make_mesh() wraps the arrays in an ArrayMesh on the
## main thread. It follows the game/world/terrain/heightfield.gd (5.1.6) and
## game/world/roads/road_mesh.gd patterns.
##
## Coordinate convention (the heightfield.gd one): east is +X, north is -Z,
## Y is up, all in metres. Heights are the sample value divided by 10.0
## (decimetres -> metres). Each tile is positioned from its header bounds_mm
## (UTM 18N millimetres): easting -> X, northing -> -Z.

const MAGIC: PackedByteArray = "DTM1".to_byte_array()
const VERSION: int = 1
const SCHEMA: int = 1
const NODATA: int = -32768
const COLS: int = 33
const ROWS: int = 33


## Read one DTM1 file. Returns {"header": dict, "samples": [[int, ...], ...]}
## with samples[row][col], row 0 = south, col 0 = west, heights in decimetres.
static func read_dtm1(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("terrain_mesh: cannot open " + path)
		return {}
	var data: PackedByteArray = f.get_buffer(f.get_length())
	f.close()

	if data.size() < 10 or data.slice(0, 4) != MAGIC:
		push_error("terrain_mesh: not a DTM1 file")
		return {}
	var version: int = _le16(data, 4)
	if version != VERSION:
		push_error("terrain_mesh: unsupported DTM1 version " + str(version))
		return {}
	var header_length: int = _le32(data, 6)
	var header_end: int = 10 + header_length
	if header_end > data.size():
		push_error("terrain_mesh: header runs past end of file")
		return {}
	var header: Dictionary = JSON.parse_string(data.slice(10, header_end).utf8_text())
	if header == null or header.get("schema") != SCHEMA:
		push_error("terrain_mesh: bad DTM1 header")
		return {}

	# Body: zlib-compressed int16 little-endian, 33x33 row-major south-to-north.
	var body: PackedByteArray = data.slice(header_end).inflate()
	if body.size() != COLS * ROWS * 2:
		push_error("terrain_mesh: body length " + str(body.size()) + ", expected " + str(COLS * ROWS * 2))
		return {}
	var samples: Array = []
	for r in ROWS:
		var row: Array = []
		for c in COLS:
			row.append(_le16(body, (r * COLS + c) * 2))
		samples.append(row)
	return {"header": header, "samples": samples}


static func _le16(arr: PackedByteArray, off: int) -> int:
	return (arr[off] | (arr[off + 1] << 8)) - 65536 * ((arr[off] | (arr[off + 1] << 8)) >> 15)


static func _le32(arr: PackedByteArray, off: int) -> int:
	return arr[off] | (arr[off + 1] << 8) | (arr[off + 2] << 16) | (arr[off + 3] << 24)


## Turn a 33x33 decimetre sample grid into vertex/normal/index arrays for one
## tile, positioned from its bounds_mm. Pure maths; safe to run on a worker
## thread. Returns {"vertices", "normals", "indices", "vertex_count",
## "triangle_count", "position"}.
static func build_arrays(samples: Array, header: Dictionary) -> Dictionary:
	var vertices: PackedVector3Array = PackedVector3Array()
	var normals: PackedVector3Array = PackedVector3Array()
	var indices: PackedInt32Array = PackedInt32Array()
	vertices.resize(COLS * ROWS)
	normals.resize(COLS * ROWS)

	var post_m: float = float(header.get("post_m", 16.0))
	var bounds_mm: Dictionary = header.get("bounds_mm", {})
	var west_m: float = float(bounds_mm.get("west", 0)) / 1000.0
	var east_m: float = float(bounds_mm.get("east", 0)) / 1000.0
	var south_m: float = float(bounds_mm.get("south", 0)) / 1000.0
	var north_m: float = float(bounds_mm.get("north", 0)) / 1000.0
	# Tile centre in world metres (east -> +X, north -> -Z).
	var pos := Vector3((west_m + east_m) * 0.5, 0.0, -(south_m + north_m) * 0.5)
	# Grid origin at the tile's south-west corner, local to the tile centre.
	var half_w: float = (east_m - west_m) * 0.5
	var half_n: float = (north_m - south_m) * 0.5

	for j in ROWS:
		for i in COLS:
			var dm: int = int(samples[j][i])
			var h: float = float(dm) / 10.0 if dm != NODATA else 0.0
			var x := float(i) / float(COLS - 1) * (2.0 * half_w) - half_w
			var north := float(j) / float(ROWS - 1) * (2.0 * half_n) - half_n
			vertices[j * COLS + i] = Vector3(x, h, -north)
			var i_west := maxi(i - 1, 0)
			var i_east := mini(i + 1, COLS - 1)
			var j_south := maxi(j - 1, 0)
			var j_north := mini(j + 1, ROWS - 1)
			var h_w := float(samples[j][i_west]) / 10.0
			var h_e := float(samples[j][i_east]) / 10.0
			var h_s := float(samples[j_south][i]) / 10.0
			var h_n := float(samples[j_north][i]) / 10.0
			var dh_dx := (h_e - h_w) / (float(i_east - i_west) * post_m)
			var dh_dn := (h_n - h_s) / (float(j_north - j_south) * post_m)
			normals[j * COLS + i] = Vector3(-dh_dx, 1.0, dh_dn).normalized()

	for j in ROWS - 1:
		for i in COLS - 1:
			var a := j * COLS + i
			var b := a + 1
			var c := a + COLS
			var d := c + 1
			indices.append_array(PackedInt32Array([a, b, c, b, d, c]))

	return {
		"vertices": vertices, "normals": normals, "indices": indices,
		"vertex_count": vertices.size(), "triangle_count": int(indices.size() / 3),
		"position": pos,
	}


## Queue a tile build on a WorkerThreadPool thread (the heightfield.gd box
## pattern). The worker writes its arrays into the shared box; the caller polls
## is_task_completed() and reads box["result"] only after completion.
func request_tile(path: String, box: Dictionary) -> int:
	return WorkerThreadPool.add_task(_build_tile.bind(path, box), false, "terrain_mesh")


## Worker-thread entry point: read the tile and build its arrays into the box.
## Nothing here touches the scene tree.
static func _build_tile(path: String, box: Dictionary) -> void:
	box["thread_id"] = OS.get_thread_caller_id()
	var tile := read_dtm1(path)
	if tile.is_empty():
		box["result"] = {}
		return
	box["result"] = build_arrays(tile["samples"], tile["header"])


## Wrap build_arrays() output in an ArrayMesh. Main thread only.
static func make_mesh(arrays: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(arrays.get("vertex_count", 0)) == 0:
		return mesh
	var surface_arrays: Array = []
	surface_arrays.resize(Mesh.ARRAY_MAX)
	surface_arrays[Mesh.ARRAY_VERTEX] = arrays["vertices"]
	surface_arrays[Mesh.ARRAY_NORMAL] = arrays["normals"]
	surface_arrays[Mesh.ARRAY_INDEX] = arrays["indices"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
	return mesh
