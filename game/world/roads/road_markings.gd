extends RefCounted
## Lane markings that follow the road (step 6.4.1).
##
## Built from the same trimmed centrelines as the ribbons (road_mesh.gd
## hands over the points after junction cuts), so a marking stops at a
## junction exactly where its road does, and curves where the road curves:
## every strip point is offset from the centreline by the segment
## direction, never billboarded, never projected from above.
##
## Rules, from the pack record (DCP2 / dcp1_reader.gd):
## - Width under 4.5 m or fewer than 2 effective lanes: no markings. That
##   covers footways, cycleways and paths without a class list to keep in
##   sync. Effective lanes = the `lanes` tag, else the drawn width
##   divided by road_mesh.gd's lane width (3.5 m), rounded.
## - Two-way (`oneway` 2, or 0 unknown outside motorway/trunk, which the
##   compiler defaults to one-way): a solid centre strip, 0.15 m wide.
##   The centre divider of an even-lane two-way road is that strip, not
##   a dashed line drawn twice.
## - Every other lane divider: dashes, 3 m painted, 9 m gap, phased by arc
##   length from the (trimmed) start of the road, split at vertices so a
##   dash bends with the road instead of bridging a corner.
## - One-way (`oneway` 1, or 0 on motorway/trunk): no centre strip; all
##   dividers dashed.
##
## Paint sits MARKING_LIFT_M (2 cm) above the ribbon lift, sampled onto
## the terrain the same way road_mesh.gd samples ribbon edges. Pure
## maths on Vector2 metres relative to the pack origin; safe on a worker
## thread. RoadMesh turns the arrays into a mesh with its own white
## material on the main thread.

const Heightfield := preload("res://world/terrain/heightfield.gd")

const MARKING_LIFT_M := 0.02
const STRIP_HALF_WIDTH_M := 0.075
const DASH_LENGTH_M := 3.0
const DASH_PERIOD_M := 12.0
const MIN_MARKED_WIDTH_M := 4.5
const LANE_WIDTH_M := 3.5


static func _y_at(point: Vector2, terrain: Dictionary, base_y: float) -> float:
	if terrain.is_empty():
		return base_y
	var hit: Dictionary = Heightfield.sample_height(terrain, point.x, point.y)
	if bool(hit.get("found", false)):
		return float(hit.get("height", 0.0)) + base_y
	return base_y


static func _is_oneway(record: Dictionary) -> bool:
	var oneway := int(record.get("oneway", 0))
	if oneway == 1:
		return true
	if oneway == 0:
		var highway := String(record.get("highway", ""))
		return highway == "motorway" or highway == "trunk"
	return false


## Markings for one pack. `records`, `points_by_road` (trimmed centrelines
## in metres) and `widths_m` (drawn widths) are aligned by road index.
## Returns {"vertices", "normals", "indices", "vertex_count", "dash_count",
## "centre_road_count", "centre_segment_count", "marked_road_count"} where
## dash_count counts painted dash runs across all dividers and roads.
static func build_markings_arrays(records: Array, points_by_road: Array, widths_m: Array, terrain: Dictionary, lift_m: float) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var dash_count := 0
	var centre_road_count := 0
	var centre_segment_count := 0
	var marked_road_count := 0
	var base_y := lift_m + MARKING_LIFT_M

	for road_index in records.size():
		if road_index >= points_by_road.size() or road_index >= widths_m.size():
			continue
		var points: Array = points_by_road[road_index]
		if points.size() < 2:
			continue
		var record: Dictionary = records[road_index]
		var width := float(widths_m[road_index])
		if width < MIN_MARKED_WIDTH_M:
			continue
		var lanes_tag := int(record.get("lanes", 0))
		var lanes := lanes_tag
		if lanes <= 0:
			lanes = maxi(1, int(round(width / LANE_WIDTH_M)))
		if lanes < 2:
			continue
		var lane_w := width / float(lanes)
		var oneway := _is_oneway(record)

		# Arc-length table for this centreline, shared by centre and dashes.
		var seg_starts: Array = []
		var seg_lengths: Array = []
		var total := 0.0
		for i in range(1, points.size()):
			var seg_a: Vector2 = points[i - 1]
			var seg_b: Vector2 = points[i]
			seg_starts.append(total)
			var seg_len := seg_a.distance_to(seg_b)
			seg_lengths.append(seg_len)
			total += seg_len
		if total <= 0.0:
			continue

		var emitted := false
		if not oneway:
			# Solid centre strip: one vertex pair per centreline point,
			# direction averaged like the ribbon builder averages it.
			var centre_first := vertices.size()
			for i in points.size():
				var centre_point: Vector2 = points[i]
				var centre_dir: Vector2
				if i == 0:
					centre_dir = points[1] - points[0]
				elif i == points.size() - 1:
					centre_dir = points[i] - points[i - 1]
				else:
					centre_dir = points[i + 1] - points[i - 1]
				if centre_dir.length_squared() <= 0.0:
					continue
				centre_dir = centre_dir.normalized()
				var centre_perp := Vector2(-centre_dir.y, centre_dir.x)
				var left: Vector2 = centre_point + centre_perp * STRIP_HALF_WIDTH_M
				var right: Vector2 = centre_point - centre_perp * STRIP_HALF_WIDTH_M
				vertices.append(Vector3(left.x, _y_at(left, terrain, base_y), -left.y))
				vertices.append(Vector3(right.x, _y_at(right, terrain, base_y), -right.y))
				normals.append(Vector3.UP)
				normals.append(Vector3.UP)
			var centre_vertices := vertices.size() - centre_first
			if centre_vertices >= 4:
				for v in range(centre_first, centre_first + centre_vertices - 2, 2):
					indices.append_array(PackedInt32Array([v, v + 1, v + 2, v + 1, v + 3, v + 2]))
					centre_segment_count += 1
				centre_road_count += 1
				emitted = true

		# Dash intervals [start, end] in arc length, phased from s = 0.
		var intervals: Array = []
		var dash_start := 0.0
		while dash_start < total:
			intervals.append(Vector2(dash_start, minf(dash_start + DASH_LENGTH_M, total)))
			dash_start += DASH_PERIOD_M

		for divider in range(1, lanes):
			var offset := (float(divider) - float(lanes) * 0.5) * lane_w
			if not oneway and absf(offset) < 0.01:
				continue  # the solid centre strip stands in for this one
			var divider_dashes := 0
			for seg_index in seg_lengths.size():
				var seg_len2 := float(seg_lengths[seg_index])
				if seg_len2 <= 0.0:
					continue
				var seg_from: Vector2 = points[seg_index]
				var seg_to: Vector2 = points[seg_index + 1]
				var seg_dir: Vector2 = (seg_to - seg_from) / seg_len2
				var seg_perp := Vector2(-seg_dir.y, seg_dir.x)
				var arc_from := float(seg_starts[seg_index])
				var arc_to := arc_from + seg_len2
				for interval in intervals:
					var span: Vector2 = interval
					if span.y <= arc_from or span.x >= arc_to:
						continue
					var u0 := maxf(span.x, arc_from) - arc_from
					var u1 := minf(span.y, arc_to) - arc_from
					if u1 - u0 <= 1e-9:
						continue
					var base0: Vector2 = seg_from + seg_dir * u0 + seg_perp * offset
					var base1: Vector2 = seg_from + seg_dir * u1 + seg_perp * offset
					var c0_left: Vector2 = base0 + seg_perp * STRIP_HALF_WIDTH_M
					var c0_right: Vector2 = base0 - seg_perp * STRIP_HALF_WIDTH_M
					var c1_left: Vector2 = base1 + seg_perp * STRIP_HALF_WIDTH_M
					var c1_right: Vector2 = base1 - seg_perp * STRIP_HALF_WIDTH_M
					var quad_first := vertices.size()
					vertices.append(Vector3(c0_left.x, _y_at(c0_left, terrain, base_y), -c0_left.y))
					vertices.append(Vector3(c0_right.x, _y_at(c0_right, terrain, base_y), -c0_right.y))
					vertices.append(Vector3(c1_left.x, _y_at(c1_left, terrain, base_y), -c1_left.y))
					vertices.append(Vector3(c1_right.x, _y_at(c1_right, terrain, base_y), -c1_right.y))
					for _n in 4:
						normals.append(Vector3.UP)
					indices.append_array(PackedInt32Array([
						quad_first, quad_first + 1, quad_first + 2,
						quad_first + 1, quad_first + 3, quad_first + 2,
					]))
					divider_dashes += 1
			if divider_dashes > 0:
				dash_count += intervals.size()
				emitted = true

		if emitted:
			marked_road_count += 1

	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"vertex_count": vertices.size(),
		"dash_count": dash_count,
		"centre_road_count": centre_road_count,
		"centre_segment_count": centre_segment_count,
		"marked_road_count": marked_road_count,
	}
