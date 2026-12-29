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
## Procedural asphalt/gravel tint per highway class (step 6.7.1): darker
## and smoother for the big roads, paler and rougher for service/track/
## paths, no textures yet. Pure table; unknown classes get the residential
## grey. The pack's `surface` tag is deliberately not consulted here —
## one material per class is the step's contract.
static func asphalt_colour_for(highway: String) -> Color:
	match highway:
		"motorway", "trunk":
			return Color(0.20, 0.20, 0.21)
		"primary":
			return Color(0.24, 0.24, 0.25)
		"secondary":
			return Color(0.27, 0.27, 0.28)
		"tertiary", "unclassified", "residential":
			return Color(0.32, 0.32, 0.33)
		"service":
			return Color(0.38, 0.36, 0.33)
		"track":
			return Color(0.46, 0.41, 0.33)
		"pedestrian":
			return Color(0.42, 0.42, 0.42)
		"cycleway":
			return Color(0.36, 0.39, 0.37)
		"footway", "path", "steps":
			return Color(0.49, 0.46, 0.41)
		_:
			return Color(0.32, 0.32, 0.33)


static func roughness_for(highway: String) -> float:
	match highway:
		"service", "track", "footway", "path", "steps":
			return 1.0
		_:
			return 0.95


static var _class_materials = null


## The one shared material for a highway class (6.7.1). Main thread only:
## it creates/caches resources. Workers build arrays; _process and
## build_mesh_sync call this when they make meshes.
static func material_for_class(highway: String) -> StandardMaterial3D:
	if _class_materials == null:
		_class_materials = {}
	if _class_materials.has(highway):
		return _class_materials[highway] as StandardMaterial3D
	var material := StandardMaterial3D.new()
	material.albedo_color = asphalt_colour_for(highway)
	material.roughness = roughness_for(highway)
	# Flat strips meant to be seen from above; their winding reads as a
	# back face from that side (north is -Z), so cull must stay disabled.
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	_class_materials[highway] = material
	return material


## materials_for_class map for make_mesh's per-surface materials.
static func materials_for_classes(classes: Array) -> Dictionary:
	var out := {}
	for highway in classes:
		out[String(highway)] = material_for_class(String(highway))
	return out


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
		# One surface per highway class, each wearing its class material
		# (6.7.1); the strips' cull is disabled in material_for_class, as
		# their winding reads as a back face from above (north is -Z).
		mesh_instance.mesh = make_mesh(arrays, materials_for_classes(arrays.get("surface_classes", [])))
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
	# Per-class surfaces and materials (6.7.1), as in _process.
	mesh_instance.mesh = make_mesh(arrays, materials_for_classes(arrays.get("surface_classes", [])))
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
## "marking_centre_segments", "marked_roads", "surfaces",
## "surface_classes"}. The flat "vertices"/"normals"/"indices" remain
## the concatenation of every surface's roads plus junction fills.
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

	# Per-road spans of the flat arrays, recorded so the same geometry can
	# be regrouped into per-class surfaces below (6.7.1) without building
	# two versions of every ribbon.
	var road_segments: Array = []

	for road_index in records.size():
		var record: Dictionary = records[road_index]
		var points: Array = trimmed_points_by_road[road_index]
		if points.size() < 2:
			skipped += 1
			continue
		var half_width := float(half_widths[road_index])

		var first_vertex := vertices.size()
		var seg_index0 := indices.size()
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
		road_segments.append({
			"class_name": String(record.get("highway", "")),
			"v0": first_vertex, "v1": vertices.size(),
			"i0": seg_index0, "i1": indices.size(),
		})

	# Junction fills (6.3.1): one convex fan per junction, appended to the
	# ribbon arrays so fills and ribbons share lift and material. Each
	# fill is also kept as its own chunk filed under its widest arm's
	# class for the per-class surfaces (6.7.1). The measures recompute,
	# from the trimmed centrelines, what overlaps a fill and what gaps
	# past its edge (6.3.2).
	var fill_chunks: Array = []
	var fill_count := 0
	for junction in junctions:
		var fj: Dictionary = junction
		var fill_one := RoadJunctions.build_fill_arrays_for(fj, terrain, LIFT_M)
		if int(fill_one["vertex_count"]) == 0:
			continue
		var fill_class := ""
		var fill_widest := -1.0
		var fill_arms: Array = fj["arms"]
		for farm in fill_arms:
			var fm: Dictionary = farm
			var fhw := float(fm["half_width"])
			if fhw > fill_widest:
				fill_widest = fhw
				var fridx := int(fm["road_index"])
				if fridx >= 0 and fridx < records.size():
					var frec: Dictionary = records[fridx]
					fill_class = String(frec.get("highway", ""))
		var fill_base := vertices.size()
		vertices.append_array(fill_one["vertices"])
		normals.append_array(fill_one["normals"])
		for fill_index in fill_one["indices"]:
			indices.append(int(fill_index) + fill_base)
		terrain_samples += int(fill_one["terrain_samples"])
		terrain_misses += int(fill_one["terrain_misses"])
		fill_chunks.append({"class_name": fill_class, "arrays": fill_one})
		fill_count += 1
	var measures := RoadJunctions.count_overlaps_gaps(junctions, points_by_road, trimmed_points_by_road, half_widths)

	# Lane markings (6.4.1) ride on the same trimmed centrelines, in the
	# same worker pass; road_markings.gd owns the paint rules and this
	# builder hands its arrays back in the stats under "markings".
	var markings := RoadMarkings.build_markings_arrays(records, trimmed_points_by_road, widths_m, terrain, LIFT_M)

	# Per-class surfaces (6.7.1): regroup the flat ribbon spans and fill
	# chunks by highway class. The flat arrays above stay untouched for
	# existing callers; make_mesh prefers "surfaces" when present, so a
	# pack renders with one material per class and markings keep theirs.
	var surfaces_by_class := {}
	var surface_classes: Array = []
	for seg in road_segments:
		var s: Dictionary = seg
		var bucket: Dictionary = _class_bucket(surfaces_by_class, surface_classes, String(s["class_name"]))
		var bucket_vertices: PackedVector3Array = bucket["vertices"]
		var bucket_normals: PackedVector3Array = bucket["normals"]
		var bucket_indices: PackedInt32Array = bucket["indices"]
		var bucket_base := bucket_vertices.size()
		for vi in range(int(s["v0"]), int(s["v1"])):
			bucket_vertices.append(vertices[vi])
			bucket_normals.append(normals[vi])
		for gi in range(int(s["i0"]), int(s["i1"])):
			bucket_indices.append(indices[gi] - int(s["v0"]) + bucket_base)
	for chunk in fill_chunks:
		var fc: Dictionary = chunk
		var chunk_bucket: Dictionary = _class_bucket(surfaces_by_class, surface_classes, String(fc["class_name"]))
		var chunk_arrays: Dictionary = fc["arrays"]
		var chunk_vertices: PackedVector3Array = chunk_bucket["vertices"]
		var chunk_normals: PackedVector3Array = chunk_bucket["normals"]
		var chunk_indices: PackedInt32Array = chunk_bucket["indices"]
		var chunk_base := chunk_vertices.size()
		chunk_vertices.append_array(chunk_arrays["vertices"])
		chunk_normals.append_array(chunk_arrays["normals"])
		for ci in chunk_arrays["indices"]:
			chunk_indices.append(int(ci) + chunk_base)
	var surfaces: Array = []
	for surface_class in surface_classes:
		var final_bucket: Dictionary = surfaces_by_class[surface_class]
		var final_vertices: PackedVector3Array = final_bucket["vertices"]
		surfaces.append({
			"class_name": surface_class,
			"vertices": final_bucket["vertices"],
			"normals": final_bucket["normals"],
			"indices": final_bucket["indices"],
			"vertex_count": final_vertices.size(),
		})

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
		"junction_fill_count": fill_count,
		"surfaces": surfaces,
		"surface_classes": surface_classes,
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


## Get-or-create one class bucket ({vertices, normals, indices}) in a
## build_road_arrays regrouping, recording first-appearance order in
## `class_order` so surface order is deterministic for a given input.
static func _class_bucket(buckets: Dictionary, class_order: Array, highway_class: String) -> Dictionary:
	if not buckets.has(highway_class):
		buckets[highway_class] = {
			"vertices": PackedVector3Array(),
			"normals": PackedVector3Array(),
			"indices": PackedInt32Array(),
		}
		class_order.append(highway_class)
	return buckets[highway_class]


## Make an ArrayMesh from build_road_arrays output. Main thread only.
## With "surfaces" in the arrays (6.7.1), builds one surface per highway
## class and applies `materials_by_class` per surface when supplied;
## markings and legacy flat arrays keep the single-surface path.
static func make_mesh(arrays: Dictionary, materials_by_class: Dictionary = {}) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	var surfaces: Array = arrays.get("surfaces", [])
	if not surfaces.is_empty():
		for entry in surfaces:
			var se: Dictionary = entry
			if int(se.get("vertex_count", 0)) == 0:
				continue
			var surface_arrays: Array = []
			surface_arrays.resize(Mesh.ARRAY_MAX)
			surface_arrays[Mesh.ARRAY_VERTEX] = se["vertices"]
			surface_arrays[Mesh.ARRAY_NORMAL] = se["normals"]
			surface_arrays[Mesh.ARRAY_INDEX] = se["indices"]
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
			var surface_class := String(se.get("class_name", ""))
			if materials_by_class.has(surface_class):
				mesh.surface_set_material(mesh.get_surface_count() - 1, materials_by_class[surface_class])
		return mesh
	if int(arrays.get("vertex_count", 0)) == 0:
		return mesh
	var legacy_arrays: Array = []
	legacy_arrays.resize(Mesh.ARRAY_MAX)
	legacy_arrays[Mesh.ARRAY_VERTEX] = arrays["vertices"]
	legacy_arrays[Mesh.ARRAY_NORMAL] = arrays["normals"]
	legacy_arrays[Mesh.ARRAY_INDEX] = arrays["indices"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, legacy_arrays)
	return mesh
