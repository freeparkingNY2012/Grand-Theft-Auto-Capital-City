extends RefCounted
## Step 4.4.1: road ribbons.
##
## One road record from game/world/streaming/dcp1_reader.gd becomes a flat strip
## of triangles in the XZ plane: grey, unshaded, so it reads as a road from above
## without needing a light. Coordinates are EPSG:32618 millimetres inside the
## pack; the mesh is built in metres relative to `origin_mm` (the pack centre), the
## same trick as floating_origin.gd - a float keeps centimetres, not kilometres.
##
## The build runs on a WorkerThreadPool task: a pilot pack holds about ten
## thousand roads, and doing that on the main thread would stall the frame. Nodes
## are still created on the main thread by the caller.

const WIDTH_M := 7.0
const COLOUR := Color(0.60, 0.60, 0.64)


## Build the ribbon mesh. Returns null when there is nothing to draw.
static func build(rows: Array, origin_mm: Array, width_m: float = WIDTH_M) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ox := float(origin_mm[0])
	var oy := float(origin_mm[1])
	var half := width_m * 0.5
	var quads := 0
	for row in rows:
		var xy: Array = row.get("xy", [])
		if xy.size() < 2:
			continue
		for i in xy.size() - 1:
			var ax := (float(xy[i][0]) - ox) / 1000.0
			var az := -(float(xy[i][1]) - oy) / 1000.0
			var bx := (float(xy[i + 1][0]) - ox) / 1000.0
			var bz := -(float(xy[i + 1][1]) - oy) / 1000.0
			var dx := bx - ax
			var dz := bz - az
			var length := sqrt(dx * dx + dz * dz)
			if length < 0.001:
				continue
			# perpendicular to the segment, in the XZ plane
			var px := -dz / length * half
			var pz := dx / length * half
			_tri(st, Vector3(ax + px, 0.0, az + pz), Vector3(ax - px, 0.0, az - pz),
				Vector3(bx + px, 0.0, bz + pz))
			_tri(st, Vector3(ax - px, 0.0, az - pz), Vector3(bx - px, 0.0, bz - pz),
				Vector3(bx + px, 0.0, bz + pz))
			quads += 1
	if quads == 0:
		return null
	var mesh := st.commit()
	if mesh != null and mesh.get_surface_count() > 0:
		mesh.surface_set_material(0, _material())
	return mesh


## Build on a worker thread and wait for it: the caller stays on the main thread,
## the arithmetic does not run there.
static func build_threaded(rows: Array, origin_mm: Array, width_m: float = WIDTH_M) -> ArrayMesh:
	var box := {"mesh": null}
	var task := WorkerThreadPool.add_task(func() -> void:
		box["mesh"] = build(rows, origin_mm, width_m), false, "road ribbons")
	WorkerThreadPool.wait_for_task_completion(task)
	return box["mesh"]


static func _tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3) -> void:
	st.set_normal(Vector3.UP)
	st.add_vertex(a)
	st.set_normal(Vector3.UP)
	st.add_vertex(b)
	st.set_normal(Vector3.UP)
	st.add_vertex(c)


static func _material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = COLOUR
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.no_depth_test = false
	return mat
