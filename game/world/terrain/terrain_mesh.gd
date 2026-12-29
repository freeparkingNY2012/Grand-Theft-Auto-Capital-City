extends RefCounted
## Terrain heightfield chunk (step 5.1.2 prototype).
##
## One chunk is a regular grid of heights (metres) over a square patch of
## ground. build_arrays() turns a height grid into vertex/normal/index arrays
## and is pure maths, so it can run on a WorkerThreadPool thread; make_mesh()
## wraps the arrays in an ArrayMesh and must be called on the main thread
## (the game/world/roads/road_mesh.gd pattern).
##
## The prototype grid is synthetic — a ramp and a pit, no DEM yet (the DEM
## arrives in 5.2 and the pack integration in 5.4). Coordinates follow the
## game convention: east is +X, north is -Z, Y is up, all in metres.
##
## Triangles are wound so the front face (and the vertex normals) point up,
## the same order road_mesh.gd uses for its ribbons, so the chunk is visible
## from a camera above it with back-face culling left on.

const RAMP_BASE_M := 20.0
const RAMP_SLOPE := 0.03
const PIT_DEPTH_M := 18.0
const PIT_SIGMA_M := 30.0
const PIT_EAST_M := 24.0
const PIT_NORTH_M := 24.0


## Synthetic height grid for the 5.1.2 prototype: a ramp rising to the east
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


## Turn a height grid into vertex/normal/index arrays. Pure maths; safe to
## run on a worker thread. Returns {"vertices", "normals", "indices",
## "vertex_count", "triangle_count"}. Normals come from the height gradient
## (one-sided at the grid edges).
static func build_arrays(heights: PackedFloat32Array, grid: int, spacing_m: float) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	if grid < 2 or heights.size() != grid * grid:
		return {"vertices": vertices, "normals": normals, "indices": indices,
			"vertex_count": 0, "triangle_count": 0}
	var half := float(grid - 1) * spacing_m * 0.5
	vertices.resize(grid * grid)
	normals.resize(grid * grid)
	for j in grid:
		for i in grid:
			var x := float(i) * spacing_m - half
			var north := float(j) * spacing_m - half
			var h := float(heights[j * grid + i])
			vertices[j * grid + i] = Vector3(x, h, -north)
			var i_west := maxi(i - 1, 0)
			var i_east := mini(i + 1, grid - 1)
			var j_south := maxi(j - 1, 0)
			var j_north := mini(j + 1, grid - 1)
			var dh_dx := (float(heights[j * grid + i_east]) - float(heights[j * grid + i_west])) / (float(i_east - i_west) * spacing_m)
			var dh_dn := (float(heights[j_north * grid + i]) - float(heights[j_south * grid + i])) / (float(j_north - j_south) * spacing_m)
			# north is -Z, so d/dz is -d/dnorth; the normal of y = h(x, north) is
			# (-dh/dx, 1, +dh/dnorth)
			normals[j * grid + i] = Vector3(-dh_dx, 1.0, dh_dn).normalized()
	for j in grid - 1:
		for i in grid - 1:
			var a := j * grid + i
			var b := a + 1
			var c := a + grid
			var d := c + 1
			# (b - a) x (c - a) is east x north = up, the road_mesh.gd winding
			indices.append_array(PackedInt32Array([a, b, c, b, d, c]))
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
		build_synthetic.bind(grid, spacing_m, box), false, "terrain_mesh")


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
