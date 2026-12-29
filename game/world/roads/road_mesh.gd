extends RefCounted
## Road ribbons from DCP1 road records (step 4.4.1).
##
## One record is a Dictionary from dcp1_reader.gd: "xy" is an Array of
## [x_mm, y_mm] int pairs in EPSG:32618 millimetres, plus "highway" and
## "lanes". Each polyline becomes a flat strip: at every point, two vertices
## offset sideways by half the road width. Coordinates are converted to
## metres relative to origin_mm (int64 millimetres are exact; the subtraction
## happens in integers before any float conversion, which is also what keeps
## far-from-zero UTM values precise). East is +X, north is -Z, so the map
## reads correctly with a camera looking down from the south.
##
## build_arrays() is pure data in / data out, so the caller can run it on a
## WorkerThreadPool task and add the mesh on the main thread.

const HIGHWAY_WIDTH_M := {
    "motorway": 14.0, "motorway_link": 7.0,
    "trunk": 14.0, "trunk_link": 7.0,
    "primary": 14.0, "primary_link": 7.0,
    "secondary": 10.5, "secondary_link": 5.0,
    "tertiary": 10.5, "tertiary_link": 5.0,
    "residential": 7.0, "unclassified": 7.0, "living_street": 5.0,
    "service": 5.0, "track": 3.5,
    "footway": 2.0, "path": 2.0, "cycleway": 2.0, "pedestrian": 3.5,
}
const DEFAULT_WIDTH_M := 7.0
const LANE_WIDTH_M := 3.5


## Ribbon width for one road record, in metres.
static func width_m_for(road: Dictionary) -> float:
    var lanes := int(road.get("lanes", 0))
    if lanes > 0:
        return clampf(float(lanes) * LANE_WIDTH_M, 2.0, 21.0)
    var highway := String(road.get("highway", ""))
    return float(HIGHWAY_WIDTH_M.get(highway, DEFAULT_WIDTH_M))


## Local-space position (metres) of one pack point, relative to origin_mm.
static func to_local(point: Array, origin_mm: Array) -> Vector3:
    var dx_mm := int(point[0]) - int(origin_mm[0])
    var dy_mm := int(point[1]) - int(origin_mm[1])
    return Vector3(float(dx_mm) / 1000.0, 0.0, -float(dy_mm) / 1000.0)


## Vertex/normal/index arrays for all roads. Roads with fewer than two
## points, or with a zero-length first segment, contribute nothing.
static func build_arrays(roads: Array, origin_mm: Array) -> Dictionary:
    var vertices := PackedVector3Array()
    var normals := PackedVector3Array()
    var indices := PackedInt32Array()
    for road in roads:
        var xy: Array = road.get("xy", [])
        if xy.size() < 2:
            continue
        var half := width_m_for(road) * 0.5
        var base := vertices.size()
        var made := 0
        for i in xy.size():
            var prev_point: Array = xy[maxi(i - 1, 0)]
            var next_point: Array = xy[mini(i + 1, xy.size() - 1)]
            var here := to_local(xy[i], origin_mm)
            var dir := to_local(next_point, origin_mm) - to_local(prev_point, origin_mm)
            dir.y = 0.0
            if dir.length() < 0.001:
                continue
            dir = dir.normalized()
            var side := Vector3(-dir.z, 0.0, dir.x) * half
            vertices.append(here - side)
            vertices.append(here + side)
            normals.append(Vector3.UP)
            normals.append(Vector3.UP)
            made += 1
        for i in range(made - 1):
            var a := base + i * 2
            indices.append_array(PackedInt32Array([a, a + 1, a + 2, a + 1, a + 3, a + 2]))
    return {"vertices": vertices, "normals": normals, "indices": indices, "roads": roads.size()}


## WorkerThreadPool entry point: Godot 4.4 has no get_task_result() in
## GDScript, so the result comes back through holder (an Array, passed by
## reference): holder[0] is the build_arrays() Dictionary when the task ends.
static func build_into(roads: Array, origin_mm: Array, holder: Array) -> void:
    holder.append(build_arrays(roads, origin_mm))


## ArrayMesh from build_arrays() output, ready to hand to a MeshInstance3D.
static func mesh_from_arrays(arrays: Dictionary) -> ArrayMesh:
    var mesh := ArrayMesh.new()
    if (arrays.get("vertices", PackedVector3Array()) as PackedVector3Array).is_empty():
        return mesh
    var surface: Array = []
    surface.resize(Mesh.ARRAY_MAX)
    surface[Mesh.ARRAY_VERTEX] = arrays["vertices"]
    surface[Mesh.ARRAY_NORMAL] = arrays["normals"]
    surface[Mesh.ARRAY_INDEX] = arrays["indices"]
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface)
    return mesh


## Bounds of the local-space points, as [min_x, min_z, max_x, max_z] metres.
static func local_bounds(roads: Array, origin_mm: Array) -> Array:
    var have := false
    var lo := Vector2.ZERO
    var hi := Vector2.ZERO
    for road in roads:
        for point in road.get("xy", []):
            var p := to_local(point, origin_mm)
            if not have:
                lo = Vector2(p.x, p.z)
                hi = lo
                have = true
            else:
                lo.x = minf(lo.x, p.x)
                lo.y = minf(lo.y, p.z)
                hi.x = maxf(hi.x, p.x)
                hi.y = maxf(hi.y, p.z)
    if not have:
        return [0.0, 0.0, 0.0, 0.0]
    return [lo.x, lo.y, hi.x, hi.y]
