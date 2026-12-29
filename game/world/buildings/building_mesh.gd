extends RefCounted
## Step 4.4.2: buildings from the packs.
##
## Each building record becomes walls plus a roof: the footprint is extruded to
## its height and the roof is triangulated with Geometry2D.triangulate_polygon.
## Every building gets a flat colour taken from its OSM id, unshaded, so a
## top-down view shows individual blocks instead of one grey mass (the real look
## comes in phase 9; this is the "flat colour per building for now" the backlog
## asks for).
##
## Height: `height_mm` when the record has one, else `levels * 3.5 m`, else 8 m.
## The `src_*` columns say which of those it was, so a height is never passed off
## as measured when it was guessed.

const LEVEL_M := 3.5
const DEFAULT_M := 8.0


## Height of one building record in metres, and whether it was a fallback.
static func height_of(row: Dictionary) -> Array:
	var height_mm := int(row.get("height_mm", 0))
	if height_mm > 0:
		return [float(height_mm) / 1000.0, false]
	var levels := int(row.get("levels", 0))
	if levels > 0:
		return [float(levels) * LEVEL_M, false]
	return [DEFAULT_M, true]


## A flat colour per building, stable for the same id.
static func colour_for(osm_id: int) -> Color:
	var h := float(abs(osm_id) % 997) / 997.0
	return Color.from_hsv(fmod(h * 0.35 + 0.05, 1.0), 0.28, 0.86)


## Build every building in `rows`. Returns null when there is nothing to draw.
static func build(rows: Array, origin_mm: Array) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ox := float(origin_mm[0])
	var oy := float(origin_mm[1])
	var built := 0
	for row in rows:
		var xy: Array = row.get("xy", [])
		if xy.size() < 3:
			continue
		var pts := PackedVector2Array()
		for p in xy:
			pts.append(Vector2((float(p[0]) - ox) / 1000.0, -(float(p[1]) - oy) / 1000.0))
		var height: float = height_of(row)[0]
		var colour := colour_for(int(row.get("osm_id", 0)))
		var roof := colour.darkened(0.25)
		# the four corners of each footprint edge, from the ground to the height
		for i in pts.size():
			var a := pts[i]
			var b := pts[(i + 1) % pts.size()]
			if a.is_equal_approx(b):
				continue
			_wall(st, a, b, height, colour)
		var tris := Geometry2D.triangulate_polygon(pts)
		if tris.size() >= 3:
			for i in range(0, tris.size() - 2, 3):
				_roof(st, pts[tris[i]], pts[tris[i + 1]], pts[tris[i + 2]], height, roof)
		built += 1
	if built == 0:
		return null
	var mesh := st.commit()
	if mesh != null and mesh.get_surface_count() > 0:
		mesh.surface_set_material(0, _material())
	return mesh


static func _wall(st: SurfaceTool, a: Vector2, b: Vector2, height: float, colour: Color) -> void:
	var a0 := Vector3(a.x, 0.0, a.y)
	var b0 := Vector3(b.x, 0.0, b.y)
	var a1 := Vector3(a.x, height, a.y)
	var b1 := Vector3(b.x, height, b.y)
	var normal := Vector3(b.y - a.y, 0.0, -(b.x - a.x)).normalized()
	_vert(st, a0, normal, colour)
	_vert(st, b0, normal, colour)
	_vert(st, b1, normal, colour)
	_vert(st, a0, normal, colour)
	_vert(st, b1, normal, colour)
	_vert(st, a1, normal, colour)


static func _roof(st: SurfaceTool, a: Vector2, b: Vector2, c: Vector2, height: float, colour: Color) -> void:
	_vert(st, Vector3(a.x, height, a.y), Vector3.UP, colour)
	_vert(st, Vector3(b.x, height, b.y), Vector3.UP, colour)
	_vert(st, Vector3(c.x, height, c.y), Vector3.UP, colour)


static func _vert(st: SurfaceTool, v: Vector3, normal: Vector3, colour: Color) -> void:
	st.set_normal(normal)
	st.set_color(colour)
	st.add_vertex(v)


static func _material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo = true
	mat.albedo_color = Color(1, 1, 1)
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat
