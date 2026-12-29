extends RefCounted
## Buildings (step 4.4.2). Extrudes each building footprint to its height
## as a flat-shaded prism with one flat colour per building.
##
## Geometry data is built on a WorkerThreadPool task; the MeshInstance3D
## is added on the main thread via call_deferred (same pattern as roads).
## Vertex colours carry the per-building colour and the material uses
## them as albedo. Footprints are the first ring of record `geom`
## ("lon,lat;..."); roofs are fan-triangulated from the first vertex,
## which is exact for convex footprints and approximate otherwise
## (documented limitation until triangulation lands in a later phase).
## Flat shading: each triangle gets its own face normal, vertices are
## not shared between faces.

const RoadMeshScript := preload("res://world/roads/road_mesh.gd")


static func building_colour(record: Dictionary) -> Color:
	var h := float(posmod(int(record.get("id", 0)) * 2654435761, 100000)) / 100000.0
	return Color.from_hsv(0.06 + h * 0.04, 0.25 + h * 0.2, 0.55 + h * 0.25)


static func _add_tri(verts: PackedVector3Array, normals: PackedVector3Array, colours: PackedColorArray, a: Vector3, b: Vector3, c: Vector3, colour: Color) -> void:
	var n := (b - a).cross(c - a)
	if n.length() < 0.000001:
		return
	n = n.normalized()
	# Godot front faces are counter-clockwise; keep winding so faces show.
	verts.append_array([a, b, c])
	normals.append_array([n, n, n])
	colours.append_array([colour, colour, colour])


static func build_building_data(records: Array, origin_lon: float, origin_lat: float) -> Dictionary:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var colours := PackedColorArray()
	for record in records:
		var r: Dictionary = record
		var lonlat_pts: Array = RoadMeshScript.parse_geom(String(r.get("geom", "")))
		if lonlat_pts.size() < 3:
			continue
		var height := maxf(float(r.get("height", 6.0)), 0.5)
		var colour := building_colour(r)
		var bottom: Array = []
		var top: Array = []
		for p in lonlat_pts:
			var v: Vector2 = p
			var base := RoadMeshScript.lonlat_to_local(v.x, v.y, origin_lon, origin_lat)
			bottom.append(base)
			top.append(base + Vector3(0.0, height, 0.0))
		# Roof fan (seen from above: reverse winding so the normal points up
		# given z grows southwards).
		for i in range(1, bottom.size() - 1):
			_add_tri(verts, normals, colours, top[0], top[i + 1], top[i], colour)
		# Walls.
		var n := bottom.size()
		for i in n:
			var j := (i + 1) % n
			if bottom[i] == bottom[j]:
				continue
			_add_tri(verts, normals, colours, bottom[i], bottom[j], top[j], colour)
			_add_tri(verts, normals, colours, bottom[i], top[j], top[i], colour)
	return {"verts": verts, "normals": normals, "colours": colours}


static func make_mesh(data: Dictionary) -> ArrayMesh:
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = data.get("verts", PackedVector3Array())
	arrays[Mesh.ARRAY_NORMAL] = data.get("normals", PackedVector3Array())
	arrays[Mesh.ARRAY_COLOR] = data.get("colours", PackedColorArray())
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


static func colour_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 0.85
	return mat


func build_buildings_async(parent: Node3D, records: Array, origin_lon: float, origin_lat: float) -> void:
	var task := func() -> void:
		var data := build_building_data(records, origin_lon, origin_lat)
		_finish.call_deferred(data, parent)
	WorkerThreadPool.add_task(task)


func _finish(data: Dictionary, parent: Node3D) -> void:
	if not is_instance_valid(parent):
		return
	var mi := MeshInstance3D.new()
	mi.name = "Buildings"
	mi.mesh = make_mesh(data)
	mi.material_override = colour_material()
	parent.add_child(mi)
