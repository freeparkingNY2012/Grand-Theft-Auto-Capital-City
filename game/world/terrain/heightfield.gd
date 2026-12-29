extends RefCounted
## Terrain heightfield chunk (step 5.1.6 prototype).
##
## One chunk is a regular grid of heights (metres) over a square patch of
## ground. build_arrays() turns a height grid into vertex/normal/index arrays
## and is pure maths, so it can run on a WorkerThreadPool thread; make_mesh()
## wraps the arrays in an ArrayMesh and must be called on the main thread
## (the game/world/roads/road_mesh.gd pattern).
##
## The prototype grid is synthetic — a ramp and a pit, no DEM yet (the DEM
## arrives in 5.2, the DTM1 tile build in 5.3.2). Coordinates follow the
## game convention: east is +X, north is -Z, Y is up, all in metres.
##
## Triangles are wound so the front face points up in Godot terms: clockwise
## viewed from above. This code originally used the opposite order, on the
## mistaken belief that it matched road_mesh.gd — road_mesh.gd documents the
## opposite: its winding "reads as a back face" from above (the Z axis is
## negated to put north up) and it has to disable culling to be seen at all.
## With neither reversed winding nor cull-off, terrain meshes were culled
## from every camera above them: the 5.3.3 captures were an empty dark field
## (terrain_tile.png, ci run 52633942071, decoded and opened 2026-12-29).
## Vertex normals still point up, as before.

const RAMP_BASE_M := 20.0
const RAMP_SLOPE := 0.03
const PIT_DEPTH_M := 18.0
const PIT_SIGMA_M := 30.0
const PIT_EAST_M := 24.0
const PIT_NORTH_M := 24.0


## Synthetic height grid for the 5.1.6 prototype: a ramp rising to the east
## (20 m at the west edge, 3% slope) with a round pit north-east of centre.
## Fixed constants only, so two runs give the same heights. Row j is north of
## row j-1; column i is east of i-1. Origin is the chunk centre.
static func synthetic_heights(grid: int, spacing_m: float) -> PackedFloat32Array:
	var heights := PackedFloat32Array()
	heights.resize(grid * grid)
	var half := float(grid - 1) * spacing_m * 0.5
	for j in grid:
		for i in grid:
			var x := float(i) * spacing_m - half
			var north := float(j) * spacing_m - half
			var h := RAMP_BASE_M + (x + half) * RAMP_SLOPE
			var dx := x - PIT_EAST_M
			var dn := north - PIT_NORTH_M
			h -= PIT_DEPTH_M * exp(-(dx * dx + dn * dn) / (2.0 * PIT_SIGMA_M * PIT_SIGMA_M))
			heights[j * grid + i] = h
	return heights


## Turn a square height grid into vertex/normal/index arrays. Pure maths; safe
## to run on a worker thread. Returns {"vertices", "normals", "indices",
## "vertex_count", "triangle_count"}. Normals come from the height gradient
## (one-sided at the grid edges).
static func build_arrays(heights: PackedFloat32Array, grid: int, spacing_m: float) -> Dictionary:
	return build_arrays_rectangular(heights, grid, grid, spacing_m, spacing_m)


## Rectangular counterpart used by DTM1 tiles. The pilot cells are not square
## in EPSG:32618, so using one post spacing for both axes would move the north
## and east edges away from bounds_mm. Coordinates remain tile-centred; the
## caller places the resulting mesh from the tile bounds.
static func build_arrays_rectangular(heights: PackedFloat32Array, columns: int, rows: int, post_x_m: float, post_n_m: float) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	if columns < 2 or rows < 2 or heights.size() != columns * rows or post_x_m <= 0.0 or post_n_m <= 0.0:
		return {"vertices": vertices, "normals": normals, "indices": indices,
			"vertex_count": 0, "triangle_count": 0}
	var half_x := float(columns - 1) * post_x_m * 0.5
	var half_n := float(rows - 1) * post_n_m * 0.5
	vertices.resize(columns * rows)
	normals.resize(columns * rows)
	for j in rows:
		for i in columns:
			var x := float(i) * post_x_m - half_x
			var north := float(j) * post_n_m - half_n
			var h := float(heights[j * columns + i])
			vertices[j * columns + i] = Vector3(x, h, -north)
			var i_west := maxi(i - 1, 0)
			var i_east := mini(i + 1, columns - 1)
			var j_south := maxi(j - 1, 0)
			var j_north := mini(j + 1, rows - 1)
			var dh_dx := (float(heights[j * columns + i_east]) - float(heights[j * columns + i_west])) / (float(i_east - i_west) * post_x_m)
			var dh_dn := (float(heights[j_north * columns + i]) - float(heights[j_south * columns + i])) / (float(j_north - j_south) * post_n_m)
			# north is -Z, so d/dz is -d/dnorth; the normal of y = h(x, north) is
			# (-dh/dx, 1, +dh/dnorth)
			normals[j * columns + i] = Vector3(-dh_dx, 1.0, dh_dn).normalized()
	for j in rows - 1:
		for i in columns - 1:
			var a := j * columns + i
			var b := a + 1
			var c := a + columns
			var d := c + 1
			# Clockwise viewed from above (Godot's front-face order): the
			# reverse of [a, b, c, b, d, c], which read as a back face from
			# above and was culled — see the header note.
			indices.append_array(PackedInt32Array([a, c, b, b, c, d]))
	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"vertex_count": vertices.size(),
		"triangle_count": int(indices.size() / 3),
	}


## Queue the synthetic chunk on a WorkerThreadPool thread (the
## road_mesh.request_roads pattern). The worker writes its arrays into the
## shared box; the caller polls is_task_completed() on the main thread and
## reads box["result"] only after the task reports completion. Returns the
## task id, or -1 when the pool refused.
func request_synthetic(grid: int, spacing_m: float, box: Dictionary) -> int:
	return WorkerThreadPool.add_task(
		build_synthetic.bind(grid, spacing_m, box), false, "heightfield")


## Worker-thread entry point: build the synthetic chunk's arrays into the
## shared box and record which thread did it. Nothing here touches the
## scene tree.
static func build_synthetic(grid: int, spacing_m: float, box: Dictionary) -> void:
	box["thread_id"] = OS.get_thread_caller_id()
	box["result"] = build_arrays(synthetic_heights(grid, spacing_m), grid, spacing_m)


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


## Read one DTM1 tile (docs/tech/TERRAIN.md, step 5.3.2). Mirrors
## tools/terrain/dtm.py and the inflate idiom of dcp1_reader.gd:
## PackedByteArray.decompress() needs the decompressed size (header
## body_plain_length), mode 1 is COMPRESSION_DEFLATE, and both the raw
## deflate payload and the whole zlib stream are tried. Returns {} (after
## push_error) on any mismatch, else {header, heights} with heights a flat
## PackedFloat32Array in metres, row-major south to north (row 0 south);
## nodata posts become 0.0 m (hole display is the streamed scene's job).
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
	var nodata := int(header.get("nodata", -32768))
	var heights := PackedFloat32Array()
	heights.resize(columns * rows)
	for i in columns * rows:
		var dm := plain.decode_s16(i * 2)
		heights[i] = 0.0 if dm == nodata else float(dm) / 10.0
	return {"header": header, "heights": heights}


static func _inflate(data: PackedByteArray, size: int) -> PackedByteArray:
	if size <= 0:
		return PackedByteArray()
	return data.decompress(size, 1)


## Build arrays from a read_dtm() result. Chunk-local coordinates are centred
## on the tile (the build_arrays convention); the caller places the mesh from
## bounds_mm. When bounds are present, their east/north spans determine the
## two post spacings rather than assuming a square tile.
static func build_arrays_from_dtm(tile: Dictionary) -> Dictionary:
	var header: Dictionary = tile.get("header", {})
	var heights: PackedFloat32Array = tile.get("heights", PackedFloat32Array())
	var columns := int(header.get("columns", 0))
	var rows := int(header.get("rows", 0))
	if columns < 2 or rows < 2 or heights.size() != columns * rows:
		return {"vertices": PackedVector3Array(), "normals": PackedVector3Array(),
				"indices": PackedInt32Array(), "vertex_count": 0, "triangle_count": 0}
	var bounds: Dictionary = header.get("bounds_mm", {})
	if bounds.has("west") and bounds.has("south") and bounds.has("east") and bounds.has("north"):
		var width_m := float(int(bounds["east"]) - int(bounds["west"])) / 1000.0
		var depth_m := float(int(bounds["north"]) - int(bounds["south"])) / 1000.0
		if width_m <= 0.0 or depth_m <= 0.0:
			return {"vertices": PackedVector3Array(), "normals": PackedVector3Array(),
					"indices": PackedInt32Array(), "vertex_count": 0, "triangle_count": 0}
		return build_arrays_rectangular(heights, columns, rows, width_m / float(columns - 1), depth_m / float(rows - 1))
	# Older synthetic tiles did not carry bounds; retain their square convention.
	if columns == rows:
		return build_arrays(heights, columns, float(header.get("post_m", 0.0)))
	return {"vertices": PackedVector3Array(), "normals": PackedVector3Array(),
			"indices": PackedInt32Array(), "vertex_count": 0, "triangle_count": 0}


## Sample the loaded terrain at a point in metres relative to the floating
## origin. Tiles use [west, south, east, north] in those same local metres and
## heights in south-to-north row order. Bilinear interpolation makes both road
## ribbon edges follow the ground, including across a tile edge. The returned
## dictionary distinguishes a real 0 m height from a point outside all tiles:
## {"found": bool, "height": float}. This is pure data/maths for workers.
static func sample_height(terrain: Dictionary, east_m: float, north_m: float) -> Dictionary:
	var tiles: Array = terrain.get("tiles", [])
	for tile in tiles:
		var bounds: Array = tile.get("bounds", [])
		if bounds.size() != 4:
			continue
		var west := float(bounds[0])
		var south := float(bounds[1])
		var east := float(bounds[2])
		var north := float(bounds[3])
		if east <= west or north <= south:
			continue
		if east_m < west or east_m > east or north_m < south or north_m > north:
			continue
		var columns := int(tile.get("columns", 0))
		var rows := int(tile.get("rows", 0))
		var heights: PackedFloat32Array = tile.get("heights", PackedFloat32Array())
		if columns < 2 or rows < 2 or heights.size() != columns * rows:
			continue
		var gx := clampf((east_m - west) / (east - west), 0.0, 1.0) * float(columns - 1)
		var gy := clampf((north_m - south) / (north - south), 0.0, 1.0) * float(rows - 1)
		var x0 := int(floor(gx))
		var y0 := int(floor(gy))
		var x1 := mini(x0 + 1, columns - 1)
		var y1 := mini(y0 + 1, rows - 1)
		var fx := gx - float(x0)
		var fy := gy - float(y0)
		var h00 := float(heights[y0 * columns + x0])
		var h10 := float(heights[y0 * columns + x1])
		var h01 := float(heights[y1 * columns + x0])
		var h11 := float(heights[y1 * columns + x1])
		var south_height := lerpf(h00, h10, fx)
		var north_height := lerpf(h01, h11, fx)
		return {"found": true, "height": lerpf(south_height, north_height, fy)}
	return {"found": false, "height": 0.0}
