extends RefCounted
## Road ribbons (step 4.4.1): every road record becomes a flat grey strip.
##
## Widths come from the fused `lanes` field (tools/fuse/run.py): three and a half
## metres per lane, floored per class so a footway stays a path and a motorway
## stays wide. The strip is a quad per segment built at y = Y_M above the ground
## plane, with an unshaded grey material so the shape reads on a dark background
## and nothing depends on lights.
##
## Coordinates: vertices are metres relative to the pack centre, so a strip near
## the camera is a few hundred metres of float, not the 4.3e9 mm UTM northing.
## The caller places the node at (centre_mm - origin_mm) / 1000 (step 4.3.1).
##
## Everything here is pure data -> ArrayMesh: no scene tree, no nodes, so it is
## safe to call from a WorkerThreadPool thread. Only add_child() has to run on
## the main thread.

const Y_M := 0.15  # ribbon height above the ground plane, metres
const COLOUR := Color(0.55, 0.56, 0.58)  # grey
const METRES_PER_LANE := 3.4
const MIN_WIDTH_M := 1.5
const MAX_WIDTH_M := 26.0


## Strip width in metres for one road record.
static func width_m(record: Dictionary) -> float:
	var highway := String(record.get("highway", ""))
	var lanes := int(record.get("lanes", 1))
	var width := float(maxi(lanes, 1)) * METRES_PER_LANE
	match highway:
		"footway", "path", "cycleway", "pedestrian", "steps":
			width = minf(width, 2.4)
		"motorway", "trunk", "motorway_link", "trunk_link":
			width = maxf(width, 14.0)
	return clampf(width, MIN_WIDTH_M, MAX_WIDTH_M)


## Build the ribbon mesh for a list of road records.
## Returns {"mesh": ArrayMesh, "ribbons": int, "segments": int, "triangles": int,
## "metres": float}. An empty record list gives an empty ArrayMesh, not null, so
## the caller can add a node for a pack that only holds buildings.
static func build(records: Array, centre_mm: Array) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var cx := float(centre_mm[0])
	var cy := float(centre_mm[1])
	var ribbons := 0
	var segments := 0
	var metres := 0.0

	for record in records:
		var xy: Array = record.get("xy", [])
		if xy.size() < 2:
			continue
		ribbons += 1
		var half := width_m(record) * 0.5
		for i in xy.size() - 1:
			var ax := (float(xy[i][0]) - cx) / 1000.0
			var az := -(float(xy[i][1]) - cy) / 1000.0
			var bx := (float(xy[i + 1][0]) - cx) / 1000.0
			var bz := -(float(xy[i + 1][1]) - cy) / 1000.0
			var dx := bx - ax
			var dz := bz - az
			var length := sqrt(dx * dx + dz * dz)
			if length < 0.001:
				continue
			segments += 1
			metres += length
			var nx := -dz / length * half
			var nz := dx / length * half
			var al := Vector3(ax - nx, Y_M, az - nz)
			var ar := Vector3(ax + nx, Y_M, az + nz)
			var bl := Vector3(bx - nx, Y_M, bz - nz)
			var br := Vector3(bx + nx, Y_M, bz + nz)
			for point in [al, ar, br, al, br, bl]:
				vertices.append(point)
				normals.append(Vector3.UP)

	var mesh := ArrayMesh.new()
	if vertices.size() > 0:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = vertices
		arrays[Mesh.ARRAY_NORMAL] = normals
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mesh.surface_set_material(0, material())

	return {
		"mesh": mesh,
		"ribbons": ribbons,
		"segments": segments,
		"triangles": vertices.size() / 3,
		"metres": metres,
	}


## One shared grey material: unshaded, no culling, so a strip seen from below or
## from straight above is the same grey.
static func material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = COLOUR
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat
