extends RefCounted
## Junction detection and fills (steps 6.3.1 and 6.3.2).
##
## A junction is a place where road centrelines end at (nearly) the same
## point: OSM ways are split at intersections, so the arms of a junction are
## record endpoints. Pack records arrive with no junction topology (DCP2
## section 6 says clustering happens in the game, not on disk), so this file
## rebuilds it from geometry alone:
##
##   1. find_junctions() clusters endpoints within CLUSTER_RADIUS_M (1 m,
##      a spatial hash keeps it linear-ish on a 1 km pack). A cluster is a
##      junction when it holds at least two arms from at least two distinct
##      roads — a lone endpoint is a road ending in space, and a closed loop
##      meeting itself is one road, not a junction.
##   2. Each junction gets one convex fill polygon: the convex hull of a
##      square (side 2R) laid along every arm, where R is the widest arm's
##      half width. Sizing every arm's square by the junction-wide R is what
##      makes an orthogonal junction trim exactly: the hull edge facing an
##      arm is then perpendicular to that arm, so a ribbon cut at the hull
##      boundary meets the fill along a shared edge — no overlap, no gap.
##      (Sizing each square by its own arm's width makes slanted hull edges
##      at unequal-width junctions, which cut ribbon corners. Measured
##      trade-off, accepted here: at an orthogonal junction the fill flares
##      to the widest arm; at an acute one the slanted hull edge can still
##      leave a small wedge, which count_overlaps_gaps() measures instead
##      of hiding.)
##   3. trim_polyline() cuts a centreline back to a junction boundary: the
##      cut distance along an arm is where its centreline ray exits the
##      hull (ray_exit_t). RoadMesh applies it from both ends.
##
## Deliberate limits, so nobody reads more into the counts than is there:
## - An endpoint landing in the middle of another road's segment (a T that
##   OSM did not split) is not detected; only endpoint-to-endpoint clusters.
## - A road crossing another mid-segment with no shared endpoint likewise.
## - count_overlaps_gaps() measures the first/last ribbon quad of each arm
##   against the fill (clipped area) and the centreline overshoot past the
##   hull (excess length x road width). Both are real recomputations from
##   the trimmed output, printed by RoadsTest; they are not the builder's
##   own trim values read back.
##
## Everything here is pure maths on Vector2 metres (east, north) relative to
## the pack origin, so it runs on a WorkerThreadPool task like
## road_mesh.gd. Creating meshes happens in road_mesh.gd on the main
## thread; build_fill_arrays() only produces vertex/index arrays.

const Heightfield := preload("res://world/terrain/heightfield.gd")

const CLUSTER_RADIUS_M := 1.0


static func cross2(a: Vector2, b: Vector2) -> float:
	return a.x * b.y - a.y * b.x


## Direction from an endpoint into its road: start arm looks from point 0
## towards the next distinct point, end arm from the last point back towards
## the previous distinct point. Vector2.ZERO for a degenerate centreline.
static func inward_direction(points: Array, at_start: bool) -> Vector2:
	if points.size() < 2:
		return Vector2.ZERO
	if at_start:
		var first: Vector2 = points[0]
		for i in range(1, points.size()):
			var step: Vector2 = points[i] - first
			if step.length_squared() > 0.0:
				return step.normalized()
	else:
		var last: Vector2 = points[points.size() - 1]
		for i in range(points.size() - 2, -1, -1):
			var step_back: Vector2 = last - points[i]
			if step_back.length_squared() > 0.0:
				return step_back.normalized()
	return Vector2.ZERO


static func _find_root(parent: Array, index: int) -> int:
	var root := index
	while int(parent[root]) != root:
		root = int(parent[root])
	while int(parent[index]) != root:
		var next := int(parent[index])
		parent[index] = root
		index = next
	return root


## Cluster the endpoints of every centreline and return one Dictionary per
## junction: {"center": Vector2, "polygon": Array[Vector2] (CCW, metres),
## "arms": [{"road_index", "at_start", "endpoint", "inward", "perp",
## "half_width", "trim_t"}]}. `points_by_road` and `half_widths` are aligned
## by road index (records order); roads with fewer than 2 points, or a
## zero-length end segment, contribute no arm on that side.
static func find_junctions(points_by_road: Array, half_widths: Array, radius_m: float = CLUSTER_RADIUS_M) -> Array:
	var arms: Array = []
	for road_index in points_by_road.size():
		var points: Array = points_by_road[road_index]
		if points.size() < 2:
			continue
		var half_width := 3.5
		if road_index < half_widths.size():
			half_width = float(half_widths[road_index])
		var start_dir := inward_direction(points, true)
		if start_dir != Vector2.ZERO:
			arms.append({
				"road_index": road_index, "at_start": true,
				"endpoint": points[0], "inward": start_dir,
				"perp": Vector2(-start_dir.y, start_dir.x),
				"half_width": half_width,
			})
		var end_dir := inward_direction(points, false)
		if end_dir != Vector2.ZERO:
			arms.append({
				"road_index": road_index, "at_start": false,
				"endpoint": points[points.size() - 1], "inward": end_dir,
				"perp": Vector2(-end_dir.y, end_dir.x),
				"half_width": half_width,
			})
	if arms.size() < 2:
		return []

	# Union-find over arms whose endpoints sit within radius_m. A grid hash
	# with cell = radius keeps the neighbour search to the 3x3 cells around
	# each endpoint instead of an all-pairs scan over a whole pack.
	var parent: Array = []
	for i in arms.size():
		parent.append(i)
	var cell := radius_m if radius_m > 0.0 else 1.0
	var buckets := {}
	for i in arms.size():
		var arm: Dictionary = arms[i]
		var point: Vector2 = arm["endpoint"]
		var key := Vector2i(floori(point.x / cell), floori(point.y / cell))
		for cx in range(key.x - 1, key.x + 2):
			for cy in range(key.y - 1, key.y + 2):
				var neighbour_key := Vector2i(cx, cy)
				if not buckets.has(neighbour_key):
					continue
				for other in buckets[neighbour_key]:
					var other_arm: Dictionary = arms[int(other)]
					var other_point: Vector2 = other_arm["endpoint"]
					if point.distance_squared_to(other_point) <= radius_m * radius_m:
						var root_a := _find_root(parent, i)
						var root_b := _find_root(parent, int(other))
						if root_a != root_b:
							parent[root_b] = root_a
		if not buckets.has(key):
			buckets[key] = []
		buckets[key].append(i)

	# Group arms by cluster root, in first-arm order so the result is
	# deterministic for a given input order.
	var group_order: Array = []
	var groups := {}
	for i in arms.size():
		var root := _find_root(parent, i)
		if not groups.has(root):
			groups[root] = []
			group_order.append(root)
		groups[root].append(i)

	var junctions: Array = []
	for root in group_order:
		var member_indexes: Array = groups[root]
		if member_indexes.size() < 2:
			continue
		var roads_seen := {}
		var widest := 0.0
		var centre := Vector2.ZERO
		for index in member_indexes:
			var member: Dictionary = arms[int(index)]
			roads_seen[int(member["road_index"])] = true
			widest = maxf(widest, float(member["half_width"]))
			centre += Vector2(member["endpoint"])
		if roads_seen.size() < 2:
			continue
		centre /= float(member_indexes.size())

		# One square per arm, sized by the junction-wide widest arm (see the
		# header: equal squares are what make orthogonal trims exact).
		var hull_points: Array = []
		for index in member_indexes:
			var member2: Dictionary = arms[int(index)]
			var endpoint: Vector2 = member2["endpoint"]
			var inward: Vector2 = member2["inward"]
			var perp: Vector2 = member2["perp"]
			hull_points.append(endpoint + perp * widest)
			hull_points.append(endpoint - perp * widest)
			hull_points.append(endpoint + inward * widest + perp * widest)
			hull_points.append(endpoint + inward * widest - perp * widest)
		var polygon := convex_hull(hull_points)
		if polygon.size() < 3:
			continue

		var junction_arms: Array = []
		for index2 in member_indexes:
			var member3: Dictionary = arms[int(index2)]
			var arm_endpoint: Vector2 = member3["endpoint"]
			var arm_inward: Vector2 = member3["inward"]
			junction_arms.append({
				"road_index": int(member3["road_index"]),
				"at_start": bool(member3["at_start"]),
				"endpoint": arm_endpoint,
				"inward": arm_inward,
				"perp": Vector2(member3["perp"]),
				"half_width": float(member3["half_width"]),
				"trim_t": ray_exit_t(arm_endpoint, arm_inward, polygon),
			})
		junctions.append({
			"center": centre,
			"polygon": polygon,
			"arms": junction_arms,
		})
	return junctions


static func _point_less(a: Vector2, b: Vector2) -> bool:
	return a.x < b.x or (a.x == b.x and a.y < b.y)


## Monotone-chain convex hull: CCW points, no repeated closing point,
## collinear points on an edge dropped. Fewer than 3 points back for a
## degenerate input (the caller treats that as no fill).
static func convex_hull(points: Array) -> Array:
	var sorted_points: Array = points.duplicate()
	sorted_points.sort_custom(_point_less)
	var unique: Array = []
	for point in sorted_points:
		var candidate: Vector2 = point
		if unique.is_empty() or candidate.distance_squared_to(unique[unique.size() - 1]) > 1e-18:
			unique.append(candidate)
	if unique.size() < 3:
		return unique
	var lower: Array = []
	for point2 in unique:
		var p2: Vector2 = point2
		while lower.size() >= 2:
			var a2: Vector2 = lower[lower.size() - 2]
			var b2: Vector2 = lower[lower.size() - 1]
			if cross2(b2 - a2, p2 - a2) <= 0.0:
				lower.pop_back()
			else:
				break
		lower.append(p2)
	var upper: Array = []
	for index in range(unique.size() - 1, -1, -1):
		var p3: Vector2 = unique[index]
		while upper.size() >= 2:
			var a3: Vector2 = upper[upper.size() - 2]
			var b3: Vector2 = upper[upper.size() - 1]
			if cross2(b3 - a3, p3 - a3) <= 0.0:
				upper.pop_back()
			else:
				break
		upper.append(p3)
	lower.pop_back()
	upper.pop_back()
	var hull: Array = []
	hull.append_array(lower)
	hull.append_array(upper)
	return hull


## Distance from `origin` along `dir` to where the ray leaves the convex
## polygon (CCW or CW, the edge tests are symmetric). 0.0 when the ray
## never exits, which for a hull built around the endpoint cannot happen.
static func ray_exit_t(origin: Vector2, dir: Vector2, polygon: Array) -> float:
	var best := 1.0e30
	for i in polygon.size():
		var a: Vector2 = polygon[i]
		var b: Vector2 = polygon[(i + 1) % polygon.size()]
		var edge: Vector2 = b - a
		var denom := cross2(dir, edge)
		if absf(denom) < 1e-12:
			continue
		var rel: Vector2 = a - origin
		var t := cross2(rel, edge) / denom
		var s := cross2(rel, dir) / denom
		if t > 1e-9 and s >= -1e-9 and s <= 1.0 + 1e-9:
			best = minf(best, t)
	return best if best < 1.0e29 else 0.0


static func polyline_length(points: Array) -> float:
	var total := 0.0
	for i in range(1, points.size()):
		var a: Vector2 = points[i - 1]
		var b: Vector2 = points[i]
		total += a.distance_to(b)
	return total


## Point at arc length `s` along the polyline (clamped to its ends).
static func point_at_s(points: Array, s: float) -> Vector2:
	if points.is_empty():
		return Vector2.ZERO
	if points.size() == 1:
		return points[0]
	var target := clampf(s, 0.0, polyline_length(points))
	var travelled := 0.0
	for i in range(1, points.size()):
		var a: Vector2 = points[i - 1]
		var b: Vector2 = points[i]
		var segment := a.distance_to(b)
		if segment <= 0.0:
			continue
		if travelled + segment >= target:
			return a + (b - a) * ((target - travelled) / segment)
		travelled += segment
	return points[points.size() - 1]


## Arc length of the polyline point closest to `point`. Used to measure
## where a trimmed centreline actually starts, independently of the trim
## distance the builder asked for.
static func arc_position_of(points: Array, point: Vector2) -> float:
	var best_s := 0.0
	var best_d2 := 1.0e30
	var travelled := 0.0
	for i in range(1, points.size()):
		var a: Vector2 = points[i - 1]
		var b: Vector2 = points[i]
		var edge: Vector2 = b - a
		var length2 := edge.length_squared()
		var fraction := 0.0
		if length2 > 0.0:
			fraction = clampf((point - a).dot(edge) / length2, 0.0, 1.0)
		var closest: Vector2 = a + edge * fraction
		var d2 := point.distance_squared_to(closest)
		if d2 < best_d2:
			best_d2 = d2
			best_s = travelled + fraction * sqrt(length2)
		travelled += sqrt(length2)
	return best_s


## Cut `start_trim` metres off the front and `end_trim` off the back of a
## centreline, inserting interpolated points at both cuts so the ribbon
## keeps one straight quad across the cut. Returns [] when the cuts meet
## (the whole road lies inside junctions; the caller counts it skipped).
static func trim_polyline(points: Array, start_trim: float, end_trim: float) -> Array:
	if points.size() < 2:
		return []
	var total := polyline_length(points)
	var lo := clampf(start_trim, 0.0, total)
	var hi := clampf(total - end_trim, 0.0, total)
	if hi - lo <= 1e-6:
		return []
	var result: Array = [point_at_s(points, lo)]
	var travelled := 0.0
	for i in range(1, points.size()):
		var a: Vector2 = points[i - 1]
		var b: Vector2 = points[i]
		travelled += a.distance_to(b)
		if travelled > lo + 1e-9 and travelled < hi - 1e-9:
			result.append(b)
	result.append(point_at_s(points, hi))
	var unique: Array = []
	for point in result:
		var candidate2: Vector2 = point
		if unique.is_empty() or candidate2.distance_squared_to(unique[unique.size() - 1]) > 1e-18:
			unique.append(candidate2)
	return unique if unique.size() >= 2 else []


static func polygon_area(polygon: Array) -> float:
	if polygon.size() < 3:
		return 0.0
	var doubled := 0.0
	for i in polygon.size():
		var a: Vector2 = polygon[i]
		var b: Vector2 = polygon[(i + 1) % polygon.size()]
		doubled += cross2(a, b)
	return absf(doubled) * 0.5


static func _edge_intersection(p1: Vector2, p2: Vector2, a: Vector2, b: Vector2) -> Vector2:
	var edge: Vector2 = b - a
	var direction: Vector2 = p2 - p1
	var denom := cross2(edge, direction)
	if absf(denom) < 1e-12:
		return p2
	var t := cross2(edge, a - p1) / denom
	return p1 + direction * t


## Sutherland-Hodgman clip of a simple polygon against a convex CCW clip
## polygon. Returns the clipped points (possibly empty).
static func clip_convex(subject: Array, clip_polygon: Array) -> Array:
	var output: Array = subject.duplicate()
	for i in clip_polygon.size():
		if output.is_empty():
			break
		var a: Vector2 = clip_polygon[i]
		var b: Vector2 = clip_polygon[(i + 1) % clip_polygon.size()]
		var edge: Vector2 = b - a
		var input: Array = output
		output = []
		var previous: Vector2 = input[input.size() - 1]
		var previous_inside := cross2(edge, previous - a) >= -1e-9
		for current in input:
			var curr: Vector2 = current
			var current_inside := cross2(edge, curr - a) >= -1e-9
			if current_inside:
				if not previous_inside:
					output.append(_edge_intersection(previous, curr, a, b))
				output.append(curr)
			elif previous_inside:
				output.append(_edge_intersection(previous, curr, a, b))
			previous = curr
			previous_inside = current_inside
	return output


## Measure what the trimming left behind, from the trimmed centrelines:
## overlaps = arms whose first/last ribbon quad clips into a junction fill
## with area over 0.0001 m2; gaps = arms whose centreline starts past the
## hull exit by over 0.1 mm. Areas are summed either way. A road trimmed
## away entirely contributes neither (it is counted as skipped upstream).
static func count_overlaps_gaps(junctions: Array, points_by_road: Array, trimmed_by_road: Array, half_widths: Array) -> Dictionary:
	var overlaps := 0
	var gaps := 0
	var overlap_m2 := 0.0
	var gap_m2 := 0.0
	for junction in junctions:
		var j: Dictionary = junction
		var polygon: Array = j["polygon"]
		var junction_arms: Array = j["arms"]
		for arm in junction_arms:
			var member: Dictionary = arm
			var road_index := int(member["road_index"])
			var at_start := bool(member["at_start"])
			if road_index < 0 or road_index >= trimmed_by_road.size():
				continue
			var trimmed: Array = trimmed_by_road[road_index]
			if trimmed.size() < 2 or road_index >= points_by_road.size():
				continue
			var original: Array = points_by_road[road_index]
			var half_width := float(member["half_width"])
			var endpoint: Vector2 = member["endpoint"]
			var inward: Vector2 = member["inward"]
			var exit_t := ray_exit_t(endpoint, inward, polygon)

			var first: Vector2
			var second: Vector2
			var overshoot := 0.0
			if at_start:
				first = trimmed[0]
				second = trimmed[1]
				overshoot = arc_position_of(original, first) - exit_t
			else:
				first = trimmed[trimmed.size() - 1]
				second = trimmed[trimmed.size() - 2]
				overshoot = (polyline_length(original) - arc_position_of(original, first)) - exit_t
			if overshoot > 0.0001:
				gaps += 1
				gap_m2 += overshoot * 2.0 * half_width

			var direction: Vector2 = second - first
			if direction.length_squared() <= 0.0:
				continue
			direction = direction.normalized()
			var perp := Vector2(-direction.y, direction.x)
			var quad: Array = [
				first + perp * half_width, first - perp * half_width,
				second - perp * half_width, second + perp * half_width,
			]
			var area := polygon_area(clip_convex(quad, polygon))
			overlap_m2 += area
			if area > 0.0001:
				overlaps += 1
	return {
		"overlaps": overlaps, "gaps": gaps,
		"overlap_m2": overlap_m2, "gap_m2": gap_m2,
	}


static func _y_at(point: Vector2, terrain: Dictionary, lift_m: float, counters: Dictionary) -> float:
	if terrain.is_empty():
		return lift_m
	var hit: Dictionary = Heightfield.sample_height(terrain, point.x, point.y)
	if bool(hit.get("found", false)):
		counters["samples"] = int(counters.get("samples", 0)) + 1
		return float(hit.get("height", 0.0)) + lift_m
	counters["misses"] = int(counters.get("misses", 0)) + 1
	return lift_m


## Fan-triangulate one junction's convex fill into vertex/index arrays
## in the road_mesh.gd shape (metres, east = +X, north = -Z, up = +Y).
## Pure maths; safe on a worker thread. The fan centre is the polygon
## centroid, sampled like every other vertex so fills follow the ground.
## Empty arrays (vertex_count 0) for a degenerate polygon. Split out in
## 6.7.1 so road_mesh.gd can file each fill under its widest arm's class
## surface instead of one flat array.
static func build_fill_arrays_for(junction: Dictionary, terrain: Dictionary, lift_m: float) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var counters := {"samples": 0, "misses": 0}
	var polygon: Array = junction.get("polygon", [])
	if polygon.size() < 3:
		return {
			"vertices": vertices, "normals": normals, "indices": indices,
			"vertex_count": 0, "terrain_samples": 0, "terrain_misses": 0,
		}
	var centroid := Vector2.ZERO
	for point in polygon:
		centroid += Vector2(point)
	centroid /= float(polygon.size())
	vertices.append(Vector3(centroid.x, _y_at(centroid, terrain, lift_m, counters), -centroid.y))
	normals.append(Vector3.UP)
	for point2 in polygon:
		var corner: Vector2 = point2
		vertices.append(Vector3(corner.x, _y_at(corner, terrain, lift_m, counters), -corner.y))
		normals.append(Vector3.UP)
	for i in polygon.size():
		var a_idx := 1 + i
		var b_idx := 1 + ((i + 1) % polygon.size())
		indices.append_array(PackedInt32Array([0, a_idx, b_idx]))
	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"vertex_count": vertices.size(),
		"terrain_samples": int(counters["samples"]),
		"terrain_misses": int(counters["misses"]),
	}


## All junctions' fills concatenated (the pre-6.7.1 shape, kept for any
## caller that wants one flat array; road_mesh.gd uses the per-class
## split via build_fill_arrays_for).
static func build_fill_arrays(junctions: Array, terrain: Dictionary, lift_m: float) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var samples := 0
	var misses := 0
	var built := 0
	for junction in junctions:
		var j: Dictionary = junction
		var one := build_fill_arrays_for(j, terrain, lift_m)
		if int(one["vertex_count"]) == 0:
			continue
		var base := vertices.size()
		vertices.append_array(one["vertices"])
		normals.append_array(one["normals"])
		for idx in one["indices"]:
			indices.append(int(idx) + base)
		samples += int(one["terrain_samples"])
		misses += int(one["terrain_misses"])
		built += 1
	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"vertex_count": vertices.size(),
		"junction_count": built,
		"terrain_samples": samples,
		"terrain_misses": misses,
	}
