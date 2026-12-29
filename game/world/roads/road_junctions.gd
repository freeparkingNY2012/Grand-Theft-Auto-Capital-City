extends Node3D
## Junction fills from pack records (step 6.3.1).
##
## OSM ways end at junctions, so every record endpoint is a junction
## candidate: endpoints within CLUSTER_RADIUS_M of each other form one
## junction (docs/tech/DCP2.md section 6 leaves the clustering to the
## game). For each cluster with at least two arms, the incoming ribbons'
## edge lines are intersected pairwise (adjacent arms in angular order)
## and the convex hull of those intersections plus the arms' rim points
## becomes one flat fill polygon, lifted 2 cm above the ribbons so the
## overlap never z-fights. A lone endpoint (dead end) gets no fill.
##
## Pure data like road_mesh.gd: build_junction_arrays touches no scene
## nodes, so it runs on a WorkerThreadPool task via request_junctions();
## build_mesh_sync is the synchronous path for tests. Coordinates follow
## the road_mesh convention: xy pairs are EPSG:32618 millimetres, east
## becomes +X and north becomes -Z relative to an origin.
##
## signal build_finished(pack_id, mesh_instance, stats)

signal build_finished(pack_id: String, mesh_instance: MeshInstance3D, stats: Dictionary)

const RoadMesh := preload("res://world/roads/road_mesh.gd")

const CLUSTER_RADIUS_M := 1.0  # endpoints closer than this are one junction
const LIFT_M := 0.17  # ribbons sit at 0.15; the fill floats 2 cm above them

var _pending: Dictionary = {}  # task_id -> {"pack_id", "box"}


## Queue one pack's junction fills for building on a worker thread.
## Same shape as RoadMesh.request_roads; returns the task id or -1 when
## there is nothing to build.
func request_junctions(pack_id: String, records: Array, origin_mm: Array) -> int:
	if records.is_empty():
		return -1
	var box: Dictionary = {"result": null}
	var task_id := WorkerThreadPool.add_task(
		_build_entry.bind(records, origin_mm.duplicate(), box), false, "road_junctions:" + pack_id)
	_pending[task_id] = {"pack_id": pack_id, "box": box}
	return task_id


## Worker-thread entry point. Pure maths (build_junction_arrays) plus one
## write into the shared box; nothing here touches the scene tree.
static func _build_entry(records: Array, origin_mm: Array, box: Dictionary) -> void:
	box["result"] = build_junction_arrays(records, origin_mm)


func _process(_delta: float) -> void:
	if _pending.is_empty():
		return
	for task_id in _pending.keys():
		if not WorkerThreadPool.is_task_completed(task_id):
			continue
		var info: Dictionary = _pending[task_id]
		var pack_id := String(info["pack_id"])
		_pending.erase(task_id)
		var arrays: Dictionary = info["box"]["result"]
		var mesh_instance := MeshInstance3D.new()
		mesh_instance.name = "Junctions_" + pack_id
		mesh_instance.mesh = make_mesh(arrays)
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(0.32, 0.32, 0.33)
		material.roughness = 0.95
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		mesh_instance.material_override = material
		add_child(mesh_instance)
		build_finished.emit(pack_id, mesh_instance, arrays)


## Build the fills for one pack synchronously and return them as a node.
## For tests and small packs; streaming code uses request_junctions().
static func build_mesh_sync(records: Array, origin_mm: Array) -> MeshInstance3D:
	var arrays := build_junction_arrays(records, origin_mm)
	var mesh_instance := MeshInstance3D.new()
	mesh_instance.mesh = make_mesh(arrays)
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.32, 0.32, 0.33)
	material.roughness = 0.95
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	mesh_instance.material_override = material
	return mesh_instance


## Cluster every record's endpoints, intersect the arms' ribbon edges and
## hull one convex fill per multi-arm cluster. Pure maths; safe on a worker
## thread. Returns {"vertices", "normals", "indices", "junction_count",
## "polygon_count", "areas", "skipped_clusters", "vertex_count"} where
## junction_count counts clusters with >= 2 arms (a degenerate collinear
## joint on a straight road counts, its hull is a proper quad) and areas
## holds one m^2 entry per emitted polygon.
static func build_junction_arrays(records: Array, origin_mm: Array) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var areas: Array = []
	var junction_count := 0
	var skipped_clusters := 0
	var origin_x := int(origin_mm[0])
	var origin_y := int(origin_mm[1])

	for cluster in _cluster_endpoints(records, origin_x, origin_y):
		var arms: Array = cluster["arms"]
		if arms.size() < 2:
			skipped_clusters += 1
			continue
		junction_count += 1
		var centre: Vector2 = cluster["centre"]
		var hull := _junction_polygon(centre, arms)
		if hull.size() < 3:
			continue
		var first_vertex := vertices.size()
		for p in hull:
			vertices.append(Vector3(p.x, LIFT_M, -p.y))
			normals.append(Vector3.UP)
		for i in range(1, hull.size() - 1):
			indices.append_array(PackedInt32Array([first_vertex, first_vertex + i, first_vertex + i + 1]))
		areas.append(_polygon_area(hull))

	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"junction_count": junction_count,
		"polygon_count": areas.size(),
		"areas": areas,
		"skipped_clusters": skipped_clusters,
		"vertex_count": vertices.size(),
	}


## Greedy endpoint clustering: walk the records in order, each end joins the
## first cluster whose centre is within CLUSTER_RADIUS_M (centre recomputed
## as the running mean), otherwise it starts a new cluster. Deterministic
## for a given record order. Each arm remembers the direction from the
## cluster centre out along its road and the road's half width.
static func _cluster_endpoints(records: Array, origin_x: int, origin_y: int) -> Array:
	var clusters: Array = []  # {"centre": Vector2, "sum": Vector2, "armed": int, "arms": [...]}
	for record in records:
		var xy: Array = record.get("xy", [])
		if xy.size() < 2:
			continue
		var half_width := RoadMesh.road_width_m(record) * 0.5
		var ends := [
			[_to_m(xy[0], origin_x, origin_y), _to_m(xy[1], origin_x, origin_y)],
			[_to_m(xy[xy.size() - 1], origin_x, origin_y), _to_m(xy[xy.size() - 2], origin_x, origin_y)],
		]
		for end in ends:
			var point: Vector2 = end[0]
			var neighbour: Vector2 = end[1]
			var placed := false
			for cluster in clusters:
				var centre: Vector2 = cluster["sum"] / float(cluster["armed"])
				if point.distance_to(centre) <= CLUSTER_RADIUS_M:
					cluster["sum"] = cluster["sum"] + point
					cluster["armed"] = int(cluster["armed"]) + 1
					cluster["arms"].append(_arm(centre, neighbour, half_width))
					placed = true
					break
			if not placed:
				clusters.append({"sum": point, "armed": 1, "arms": [_arm(point, neighbour, half_width)]})
	# Arm directions were taken against the centre at join time; recompute
	# them against the final centres so direction and centre agree.
	var out: Array = []
	for cluster in clusters:
		var centre: Vector2 = cluster["sum"] / float(cluster["armed"])
		for arm in cluster["arms"]:
			var neighbour: Vector2 = arm["neighbour"]
			var dir := neighbour - centre
			if dir.length_squared() > 0.0:
				arm["dir"] = dir.normalized()
		out.append({"centre": centre, "arms": cluster["arms"]})
	return out


static func _arm(centre: Vector2, neighbour: Vector2, half_width: float) -> Dictionary:
	var dir := neighbour - centre
	if dir.length_squared() > 0.0:
		dir = dir.normalized()
	return {"dir": dir, "half": half_width, "neighbour": neighbour}


static func _to_m(pair, origin_x: int, origin_y: int) -> Vector2:
	return Vector2(float(int(pair[0]) - origin_x) / 1000.0, float(int(pair[1]) - origin_y) / 1000.0)


## One junction's outline: intersect the facing ribbon edges of angularly
## adjacent arms, add every arm's rim points (centre +/- perp * half width)
## and a centreline point half a width down the arm (keeps a straight
## through-joint's hull a quad instead of a line), then take the convex
## hull. Points are (east, north) metres.
static func _junction_polygon(centre: Vector2, arms: Array) -> PackedVector2Array:
	var sorted := arms.duplicate()
	sorted.sort_custom(func(a, b): return atan2(a["dir"].y, a["dir"].x) < atan2(b["dir"].y, b["dir"].x))
	var seen := {}
	var points: Array = []

	var add_point := func(p: Vector2) -> void:
		var key := "%d,%d" % [int(round(p.x * 1000.0)), int(round(p.y * 1000.0))]
		if not seen.has(key):
			seen[key] = true
			points.append(p)

	for arm in sorted:
		var dir: Vector2 = arm["dir"]
		var half := float(arm["half"])
		var perp := Vector2(-dir.y, dir.x)
		add_point.call(centre + perp * half)
		add_point.call(centre - perp * half)
		add_point.call(centre + dir * half)

	for i in sorted.size():
		var a: Dictionary = sorted[i]
		var b: Dictionary = sorted[(i + 1) % sorted.size()]
		var dir_a: Vector2 = a["dir"]
		var dir_b: Vector2 = b["dir"]
		var perp_a := Vector2(-dir_a.y, dir_a.x)
		var perp_b := Vector2(-dir_b.y, dir_b.x)
		var pa := centre + perp_a * float(a["half"])  # a's edge facing b (CCW side)
		var pb := centre - perp_b * float(b["half"])  # b's edge facing a (CW side)
		var hit := _line_intersection(pa, dir_a, pb, dir_b)
		if hit.x == INF:  # parallel facing edges (straight through road)
			continue
		var reach := 4.0 * maxf(float(a["half"]), float(b["half"])) + 1.0
		if hit.distance_to(centre) <= reach:
			add_point.call(hit)

	var hull := _convex_hull(points)
	var result := PackedVector2Array()
	for p in hull:
		result.append(p)
	return result


## Intersection of lines p1 + t*d1 and p2 + s*d2; Vector2(INF, INF) when the
## lines are parallel so callers can skip without a second return value.
static func _line_intersection(p1: Vector2, d1: Vector2, p2: Vector2, d2: Vector2) -> Vector2:
	var denom := d1.x * d2.y - d1.y * d2.x
	if absf(denom) < 1.0e-9:
		return Vector2(INF, INF)
	var t := ((p2.x - p1.x) * d2.y - (p2.y - p1.y) * d2.x) / denom
	return p1 + d1 * t


## Andrew's monotone chain. Returns hull points CCW with no repeated start
## point; collinear points on an edge are dropped, so a rectangle's hull is
## its 4 corners, not its rim points.
static func _convex_hull(points: Array) -> Array:
	if points.size() < 3:
		return points.duplicate()
	var sorted := points.duplicate()
	sorted.sort_custom(func(a, b): return a.x < b.x or (a.x == b.x and a.y < b.y))
	var lower: Array = []
	for p in sorted:
		while lower.size() >= 2 and _cross(lower[lower.size() - 2], lower[lower.size() - 1], p) <= 0.0:
			lower.pop_back()
		lower.append(p)
	var upper: Array = []
	for i in range(sorted.size() - 1, -1, -1):
		var p: Vector2 = sorted[i]
		while upper.size() >= 2 and _cross(upper[upper.size() - 2], upper[upper.size() - 1], p) <= 0.0:
			upper.pop_back()
		upper.append(p)
	# drop the shared endpoints, they are each list's first point twice over
	lower.pop_back()
	upper.pop_back()
	lower.append_array(upper)
	return lower


static func _cross(a: Vector2, b: Vector2, c: Vector2) -> float:
	return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)


static func _polygon_area(poly: PackedVector2Array) -> float:
	var sum := 0.0
	for i in poly.size():
		var a: Vector2 = poly[i]
		var b: Vector2 = poly[(i + 1) % poly.size()]
		sum += a.x * b.y - b.x * a.y
	return absf(sum) * 0.5


## Make an ArrayMesh from build_junction_arrays output. Main thread only.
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
