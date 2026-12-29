extends Node3D
## Road ribbons from pack records (step 4.4.1).
##
## Each road record is a centreline: "xy" holds [x_mm, y_mm] int64 pairs in
## EPSG:32618 millimetres, plus "lanes". The builder turns the centreline into
## a flat strip of quads: at every point the strip direction is the normalised
## average of its neighbouring segments, the two edge vertices sit half the
## road width either side of the point, and consecutive points form quads.
## Width, step 6.2.1 (docs/tech/DCP2.md): the pack's `width_mm` when it has one,
## otherwise lanes * 3.5 m clamped to [3, 18] m, otherwise the road class
## (footway 2 m, primary 11 m, motorway 14 m ...), otherwise two lanes (7 m).
## The 4.4.1 rule was lanes * 3.5 m alone, so every road was a guess. Records
## with fewer than 2 points, and zero-length segments, are skipped.
##
## Junctions, steps 6.3.1/6.3.2 (road_junctions.gd): endpoints within 1 m
## cluster into one convex fill polygon per junction, appended to the same
## arrays as the ribbons (same lift). Ribbons are cut back to the fill
## edge before they are built, and the overlap/gap measures in the stats
## are recomputed from the trimmed centrelines.
##
## Coordinates are converted from absolute millimetres to metres relative to
## an origin (see floating_origin.gd): east becomes +X, north becomes -Z, so
## looking down with up=north puts the map the right way up. The subtraction
## is int64 before any float conversion, so a northing near 4.3e9 mm loses
## nothing.
##
## Threading: the geometry maths (build_road_arrays) touches no scene nodes
## and no engine singletons, so it runs on a WorkerThreadPool task. Creating
## the ArrayMesh and adding the MeshInstance3D to the tree happens here on
## the main thread when the task completes. Usage:
##
##     var roads := RoadMesh.new()          # preload this script, add as child
##     roads.build_finished.connect(_on_roads_done)
##     roads.request_roads("P_1_1", pack["road"], origin_mm)
##
## signal build_finished(pack_id, mesh_instance, stats)

signal build_finished(pack_id: String, mesh_instance: MeshInstance3D, stats: Dictionary)

const Heightfield := preload("res://world/terrain/heightfield.gd")
const RoadJunctions := preload("res://world/roads/road_junctions.gd")
const RoadMarkings := preload("res://world/roads/road_markings.gd")

const LANE_WIDTH_M := 3.5
const LANE_MIN_WIDTH_M := 3.0   # the lanes rule's floor, kept from 4.4.1
const MIN_WIDTH_M := 1.5        # a measured width may be a footway
const MAX_WIDTH_M := 18.0
const DEFAULT_WIDTH_M := 7.0
# Same table as config/fusion.yaml's width fallback_rule and tools/fuse/run.py.
const WIDTH_BY_CLASS_M := {
	"motorway": 14.0, "trunk": 14.0, "primary": 11.0, "secondary": 9.0,
	"tertiary": 8.0, "residential": 7.0, "unclassified": 7.0, "service": 5.0,
	"pedestrian": 4.0, "cycleway": 2.5, "footway": 2.0, "path": 2.0, "track": 2.0,
}


## Width of one road record in metres, step 6.2.1: data first, then lanes, then
## the class. Pure; safe on a worker thread (RoadsTest calls it directly).
static func width_m_for(record: Dictionary) -> float:
	var width_mm := int(record.get("width_mm", 0))
	if width_mm > 0:
		return clampf(float(width_mm) / 1000.0, MIN_WIDTH_M, MAX_WIDTH_M)
	var lanes := int(record.get("lanes", 0))
	if lanes > 0:
		return clampf(float(lanes) * LANE_WIDTH_M, LANE_MIN_WIDTH_M, MAX_WIDTH_M)
	var highway := String(record.get("highway", ""))
	if WIDTH_BY_CLASS_M.has(highway):
		return clampf(float(WIDTH_BY_CLASS_M[highway]), MIN_WIDTH_M, MAX_WIDTH_M)
	return DEFAULT_WIDTH_M
const LIFT_M := 0.15  # strip height above the ground plane, avoids z-fighting

var _pending: Dictionary = {}  # task_id -> {"pack_id", "box"}


## Queue one pack's roads for building on a worker thread. Returns the
## WorkerThreadPool task id, or -1 when there is nothing to build. The worker
## writes its arrays into a shared box (@see _build_entry); the box is read
## here only after the task reports completion. (get_task_result is not used:
## Godot 4.4.1's GDScript parser rejects it — CI run 52603186905, exact error
## 'Static function "get_task_result()" not found in base
## "GDScriptNativeClass"'.)
func request_roads(pack_id: String, records: Array, origin_mm: Array, terrain: Dictionary = {}) -> int:
	if records.is_empty():
		return -1
	var box: Dictionary = {"result": null}
	# The worker only reads this dictionary. A deep copy keeps the caller's
	# streaming data independent while the task is in flight.
	var terrain_copy := terrain.duplicate(true)
	var task_id := WorkerThreadPool.add_task(
		_build_entry.bind(records, origin_mm.duplicate(), terrain_copy, box), false, "road_mesh:" + pack_id)
	_pending[task_id] = {"pack_id": pack_id, "box": box}
	return task_id


## Worker-thread entry point. Pure maths (build_road_arrays) plus one write
## into the shared box; nothing here touches the scene tree.
static func _build_entry(records: Array, origin_mm: Array, terrain: Dictionary, box: Dictionary) -> void:
	box["result"] = build_road_arrays(records, origin_mm, terrain)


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
		mesh_instance.name = "Roads_" + pack_id
		mesh_instance.mesh = make_mesh(arrays)
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(0.32, 0.32, 0.33)
		material.roughness = 0.95
		# The strip is a flat surface meant to be seen from above. Its winding
		# reads as a back face from that side (the Z axis is negated to put north
		# up), so with the default culling the ribbons are invisible in a
		# top-down shot - which is exactly what the first 4.4.1 picture showed.
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		mesh_instance.material_override = material
		add_child(mesh_instance)
		# Lane markings (6.4.1) share this pass but wear their own paint
		# material, so they arrive as a sibling mesh, not a surface.
		var markings_arrays: Dictionary = arrays.get("markings", {})
		if int(markings_arrays.get("vertex_count", 0)) > 0:
			var markings_instance := MeshInstance3D.new()
			markings_instance.name = "Markings_" + pack_id
			markings_instance.mesh = make_mesh(markings_arrays)
			markings_instance.material_override = markings_material()
			add_child(markings_instance)
		build_finished.emit(pack_id, mesh_instance, arrays)


## Build the ribbon for one pack synchronously and return it as a node.
## For tests and small packs; streaming code uses request_roads().
static func build_mesh_sync(records: Array, origin_mm: Array, terrain: Dictionary = {}) -> MeshInstance3D:
	var arrays := build_road_arrays(records, origin_mm, terrain)
	var mesh_instance := MeshInstance3D.new()
	mesh_instance.mesh = make_mesh(arrays)
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.32, 0.32, 0.33)
	material.roughness = 0.95
	# Flat strip meant to be seen from above; its winding reads as a back face
	# from that side, so the default culling hides it in a top-down shot.
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	mesh_instance.material_override = material
	# Markings (6.4.1) as a child so the synchronous path shows the same
	# city as the streamed one; tests find it by the name "Markings".
	var markings_arrays2: Dictionary = arrays.get("markings", {})
	if int(markings_arrays2.get("vertex_count", 0)) > 0:
		var markings_instance2 := MeshInstance3D.new()
		markings_instance2.name = "Markings"
		markings_instance2.mesh = make_mesh(markings_arrays2)
		markings_instance2.material_override = markings_material()
		mesh_instance.add_child(markings_instance2)
	return mesh_instance


## White paint for lane markings. Main thread only (creates a resource);
## the worker builds arrays, never materials.
static func markings_material() -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.92, 0.91, 0.86)
	material.roughness = 0.55
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	return material


## Turn one pack's road records into vertex/index arrays. Pure maths; safe to
## run on a worker thread. Returns {"vertices", "normals", "indices",
## "road_count", "skipped", "vertex_count", "terrain_samples",
## "terrain_misses", "junction_count", "junction_fill_count",
## "junction_overlaps", "junction_gaps", "junction_overlap_m2",
## "junction_gap_m2", "junctions", "points_by_road",
## "trimmed_points_by_road", "fully_trimmed_skipped", "half_widths",
## "widths_m", "markings", "marking_dashes", "marking_centre_roads",
## "marking_centre_segments", "marked_roads"}.
## Ribbons are built from the trimmed centrelines (6.3.2) and markings
## from the same trimmed points (6.4.1, road_markings.gd).
## With no terrain dictionary the original flat LIFT_M
## behaviour is retained; PilotStreamed supplies loaded DTM tiles to sample
## both edges of every ribbon vertex.
static func build_road_arrays(records: Array, origin_mm: Array, terrain: Dictionary = {}) -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var built := 0
	var skipped := 0
	var terrain_samples := 0
	var terrain_misses := 0
	var origin_x := int(origin_mm[0])
	var origin_y := int(origin_mm[1])

	# First pass: centrelines in metres (east, north) relative to the
	# origin, aligned by record index, plus each road's half width. The
	# junction pass needs every endpoint before any ribbon is built.
	var points_by_road: Array = []
	var half_widths: Array = []
	var widths_m: Array = []
	for pre_record in records:
		var pre_points: Array = []
		var pre_xy: Array = pre_record.get("xy", [])
		if pre_xy.size() >= 2:
			for pre_pair in pre_xy:
				var pre_east_m := float(int(pre_pair[0]) - origin_x) / 1000.0
				var pre_north_m := float(int(pre_pair[1]) - origin_y) / 1000.0
				pre_points.append(Vector2(pre_east_m, pre_north_m))
		points_by_road.append(pre_points)
		var full_width_m := width_m_for(pre_record)
		half_widths.append(full_width_m * 0.5)
		widths_m.append(full_width_m)
	var junctions: Array = RoadJunctions.find_junctions(points_by_road, half_widths)

	# 6.3.2: cut each centreline back to its junction polygons. A road in
	# two junctions trims from both ends; a road swallowed by them trims
	# to nothing and is counted skipped below, never drawn over a fill.
	var trims_by_road := {}
	for junction in junctions:
		var jj: Dictionary = junction
		var jarms: Array = jj["arms"]
		for jarm in jarms:
			var jm: Dictionary = jarm
			var ridx := int(jm["road_index"])
			if not trims_by_road.has(ridx):
				trims_by_road[ridx] = [0.0, 0.0]
			var trim_pair: Array = trims_by_road[ridx]
			if bool(jm["at_start"]):
				trim_pair[0] = float(jm["trim_t"])
			else:
				trim_pair[1] = float(jm["trim_t"])
			trims_by_road[ridx] = trim_pair
	var trimmed_points_by_road: Array = []
	var fully_trimmed := 0
	for trim_index in points_by_road.size():
		var trim_points: Array = points_by_road[trim_index]
		var trim_pair2: Array = trims_by_road.get(trim_index, [0.0, 0.0])
		if trim_points.size() >= 2 and (float(trim_pair2[0]) > 0.0 or float(trim_pair2[1]) > 0.0):
			var trimmed: Array = RoadJunctions.trim_polyline(trim_points, float(trim_pair2[0]), float(trim_pair2[1]))
			if trimmed.size() < 2:
				fully_trimmed += 1
			trimmed_points_by_road.append(trimmed)
		else:
			trimmed_points_by_road.append(trim_points)

	for road_index in records.size():
		var record: Dictionary = records[road_index]
		var points: Array = trimmed_points_by_road[road_index]
		if points.size() < 2:
			skipped += 1
			continue
		var half_width := float(half_widths[road_index])

		var first_vertex := vertices.size()
		var kept := 0
		for i in points.size():
			var dir: Vector2
			if i == 0:
				dir = points[1] - points[0]
			elif i == points.size() - 1:
				dir = points[i] - points[i - 1]
			else:
				dir = points[i + 1] - points[i - 1]
			if dir.length_squared() <= 0.0:
				continue
			dir = dir.normalized()
			var side := Vector2(-dir.y, dir.x) * half_width
			var centre: Vector2 = points[i]
			var left_east := centre.x + side.x
			var left_north := centre.y + side.y
			var right_east := centre.x - side.x
			var right_north := centre.y - side.y
			var left_y := LIFT_M
			var right_y := LIFT_M
			if not terrain.is_empty():
				var left_ground := Heightfield.sample_height(terrain, left_east, left_north)
				var right_ground := Heightfield.sample_height(terrain, right_east, right_north)
				if bool(left_ground.get("found", false)):
					left_y = float(left_ground.get("height", 0.0)) + LIFT_M
					terrain_samples += 1
				else:
					terrain_misses += 1
				if bool(right_ground.get("found", false)):
					right_y = float(right_ground.get("height", 0.0)) + LIFT_M
					terrain_samples += 1
				else:
					terrain_misses += 1
			vertices.append(Vector3(left_east, left_y, -left_north))
			vertices.append(Vector3(right_east, right_y, -right_north))
			normals.append(Vector3.UP)
			normals.append(Vector3.UP)
			kept += 1
		if kept < 2:
			# Degenerate centreline: drop the vertices just appended.
			vertices.resize(first_vertex)
			normals.resize(first_vertex)
			skipped += 1
			continue
		for i in range(first_vertex, vertices.size() - 2, 2):
			indices.append_array(PackedInt32Array([i, i + 1, i + 2, i + 1, i + 3, i + 2]))
		built += 1

	# Junction fills (6.3.1): one convex fan per junction, appended to the
	# ribbon arrays so fills and ribbons share lift and material. The
	# measures recompute, from the trimmed centrelines, what overlaps a
	# fill and what gaps past its edge (6.3.2).
	var fill := RoadJunctions.build_fill_arrays(junctions, terrain, LIFT_M)
	var fill_base := vertices.size()
	vertices.append_array(fill["vertices"])
	normals.append_array(fill["normals"])
	for fill_index in fill["indices"]:
		indices.append(int(fill_index) + fill_base)
	terrain_samples += int(fill["terrain_samples"])
	terrain_misses += int(fill["terrain_misses"])
	var measures := RoadJunctions.count_overlaps_gaps(junctions, points_by_road, trimmed_points_by_road, half_widths)

	# Lane markings (6.4.1) ride on the same trimmed centrelines, in the
	# same worker pass; road_markings.gd owns the paint rules and this
	# builder hands its arrays back in the stats under "markings".
	var markings := RoadMarkings.build_markings_arrays(records, trimmed_points_by_road, widths_m, terrain, LIFT_M)

	return {
		"vertices": vertices,
		"normals": normals,
		"indices": indices,
		"road_count": built,
		"skipped": skipped,
		"vertex_count": vertices.size(),
		"terrain_samples": terrain_samples,
		"terrain_misses": terrain_misses,
		"junction_count": junctions.size(),
		"junction_fill_count": int(fill["junction_count"]),
		"junction_overlaps": int(measures["overlaps"]),
		"junction_gaps": int(measures["gaps"]),
		"junction_overlap_m2": float(measures["overlap_m2"]),
		"junction_gap_m2": float(measures["gap_m2"]),
		"junctions": junctions,
		"points_by_road": points_by_road,
		"trimmed_points_by_road": trimmed_points_by_road,
		"fully_trimmed_skipped": fully_trimmed,
		"half_widths": half_widths,
		"widths_m": widths_m,
		"markings": markings,
		"marking_dashes": int(markings["dash_count"]),
		"marking_centre_roads": int(markings["centre_road_count"]),
		"marking_centre_segments": int(markings["centre_segment_count"]),
		"marked_roads": int(markings["marked_road_count"]),
	}


## Make an ArrayMesh from build_road_arrays output. Main thread only.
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
