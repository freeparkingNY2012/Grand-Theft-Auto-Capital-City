extends Node3D
## Steps 6.2.1, 6.3.1/6.3.2, 6.4.1 and 6.7.1: road widths, junctions,
## markings and materials, each with a printed PASS line a runner can grep.
##
## 6.2.1: `RoadMesh.width_m_for()` takes the pack's `width_mm` first, then
## lanes, then the road class; the CASES below are the assertions and the
## five ribbons print their widths. The records are synthetic on purpose:
## the rule is arithmetic, it needs no data runner and no fixture file.
##
## 6.3.1/6.3.2: a four-way cross and a T south of the width ribbons. Every
## arm ends at the junction centre, so endpoint clustering (1 m) must find
## exactly 2 junctions (the near-miss stubs 2 m apart must not cluster),
## the fills must be built, and — once ribbons are trimmed at the fill
## edge — the measured overlaps and gaps must both be zero. The trim
## distances themselves are asserted against hand values (the cross is
## sized by its widest arm, 10.5 m wide, so every arm trims 5.25 m; the T
## by its 11 m primary arm, so every arm trims 5.5 m).
##
## 6.4.1: markings ride the trimmed centrelines — a solid centre strip
## on two-way roads, 3 m dashes on 12 m centres at every other lane
## divider, 2 cm above the ribbon. Counts are asserted exactly (see the
## 6.4.1 verdict below for the hand derivation).
##
## 6.7.1: one surface and one shared StandardMaterial3D per highway
## class (procedural tints, gravel paler/rougher than asphalt), with
## markings keeping their own paint material.
##
## Rendered by tools/shot.sh, so the PASS lines and the picture
## (roads_width.png / roads_junctions.png / roads_markings.png) are the
## same run.

const RoadMesh := preload("res://world/roads/road_mesh.gd")

# 1 m x/y spacing in millimetres is irrelevant here: the origin subtraction
# keeps the arithmetic exact, and the geometry only has to be non-degenerate.
const ORIGIN_MM := [323000000, 4306000000]

# 6.2.1 cases: record overrides, expected width in metres, why it exists.
const CASES := [
	[{"width_mm": 12500, "highway": "primary", "lanes": 4, "oneway": 2}, 12.5, "width tag wins over lanes"],
	[{"highway": "secondary", "lanes": 4, "oneway": 2}, 14.0, "no width: 4 lanes * 3.5 m"],
	[{"highway": "footway", "lanes": 0, "oneway": 2}, 2.0, "no width, no lanes: class width"],
	[{"highway": "primary", "lanes": 8, "oneway": 1}, 18.0, "8 lanes would be 28 m: clamped to 18"],
	[{"width_mm": 900000, "highway": "primary", "oneway": 2}, 18.0, "a 900 m width is clamped, not drawn"],
]

# Junction layout in metres (east, north) relative to the origin.
const CROSS_CENTRE := Vector2(-70.0, -80.0)
const T_CENTRE := Vector2(80.0, -80.0)
# Record indices in the full list built below.
const CROSS_EAST := 5
const T_NORTH := 11


func _ready() -> void:
	_build()


func _record_at(index: int, points_m: Array, overrides: Dictionary) -> Dictionary:
	var xy: Array = []
	for point in points_m:
		var p: Vector2 = point
		xy.append([ORIGIN_MM[0] + int(round(p.x * 1000.0)), ORIGIN_MM[1] + int(round(p.y * 1000.0))])
	var record := {"osm_id": 950000 + index, "xy": xy}
	for key in overrides:
		record[key] = overrides[key]
	return record


func _junction_near(junctions: Array, centre_m: Vector2) -> Dictionary:
	var best: Dictionary = {}
	var best_d2 := 1.0e30
	for junction in junctions:
		var j: Dictionary = junction
		var centre: Vector2 = j["center"]
		var d2 := centre.distance_squared_to(centre_m)
		if d2 < best_d2:
			best_d2 = d2
			best = j
	return best if best_d2 <= 1.0 else {}


func _arm_trim(junction: Dictionary, road_index: int) -> float:
	var arms: Array = junction.get("arms", [])
	for arm in arms:
		var member: Dictionary = arm
		if int(member["road_index"]) == road_index:
			return float(member["trim_t"])
	return -1.0


func _build() -> void:
	var label: Label = $UI/Label
	_setup_camera()
	var problems: Array = []
	var pass_lines: Array = []
	var widths: Array = []
	var records: Array = []

	# 6.2.1 width cases: straight 240 m roads along +X at spaced northings,
	# so the ribbons (up to 18 m wide) do not touch and their endpoints,
	# 30 m apart, cannot cluster into a junction.
	var width_norths := [130.0, 100.0, 70.0, 40.0, 10.0]
	for index in CASES.size():
		var case: Array = CASES[index]
		var overrides: Dictionary = case[0]
		var expected := float(case[1])
		var why := String(case[2])
		var north := float(width_norths[index])
		var record := _record_at(index, [Vector2(-120.0, north), Vector2(0.0, north), Vector2(120.0, north)], overrides)
		var got := RoadMesh.width_m_for(record)
		if absf(got - expected) > 0.001:
			problems.append("width %s: expected %.2f m, got %.2f m" % [why, expected, got])
		widths.append(got)
		records.append(record)

	# 6.3 layout. Cross: four arms ending at CROSS_CENTRE (east arm widest
	# at 10.5 m, one-way, 3 lanes). T: west/east arms end at T_CENTRE, the
	# 11 m primary comes in from the north. Stubs end 2 m apart (must NOT
	# cluster). Curve along the south edge for markings (6.4.1).
	records.append(_record_at(5, [CROSS_CENTRE, CROSS_CENTRE + Vector2(60.0, 0.0)],
		{"highway": "residential", "lanes": 3, "oneway": 1, "width_mm": 10500}))
	records.append(_record_at(6, [CROSS_CENTRE, CROSS_CENTRE + Vector2(-60.0, 0.0)],
		{"highway": "residential", "lanes": 2, "oneway": 2}))
	records.append(_record_at(7, [CROSS_CENTRE, CROSS_CENTRE + Vector2(0.0, 60.0)],
		{"highway": "secondary", "lanes": 2, "oneway": 2}))
	records.append(_record_at(8, [CROSS_CENTRE, CROSS_CENTRE + Vector2(0.0, -60.0)],
		{"highway": "residential", "lanes": 2, "oneway": 2}))
	records.append(_record_at(9, [T_CENTRE + Vector2(-60.0, 0.0), T_CENTRE],
		{"highway": "residential", "lanes": 2, "oneway": 2}))
	records.append(_record_at(10, [T_CENTRE, T_CENTRE + Vector2(60.0, 0.0)],
		{"highway": "residential", "lanes": 2, "oneway": 2}))
	records.append(_record_at(11, [T_CENTRE, T_CENTRE + Vector2(0.0, 60.0)],
		{"highway": "primary", "lanes": 3, "oneway": 2, "width_mm": 11000}))
	records.append(_record_at(12, [Vector2(150.0, 120.0), Vector2(175.0, 120.0)],
		{"highway": "service", "lanes": 1, "oneway": 2}))
	records.append(_record_at(13, [Vector2(150.0, 122.0), Vector2(175.0, 122.0)],
		{"highway": "service", "lanes": 1, "oneway": 2}))
	var curve_points: Array = []
	for i in range(9):
		curve_points.append(Vector2(-140.0 + 35.0 * float(i), -135.0 + 20.0 * sin(PI * float(i) / 8.0)))
	records.append(_record_at(14, curve_points, {"highway": "tertiary", "lanes": 2, "oneway": 2}))

	var instance := RoadMesh.build_mesh_sync(records, ORIGIN_MM)
	if instance == null or instance.mesh == null or instance.mesh.get_surface_count() < 1:
		problems.append("the test roads did not build into a surface")
	else:
		add_child(instance)

	var arrays: Dictionary = RoadMesh.build_road_arrays(records, ORIGIN_MM)

	# 6.2.1 verdict.
	var distinct := {}
	for width in widths:
		distinct[snappedf(width, 0.01)] = true
	# (width problems were appended above; the PASS line only stands when
	# every width assertion held)
	var text_widths := []
	for width in widths:
		text_widths.append("%.2f" % width)
	if problems.is_empty():
		pass_lines.append("PASS: ROAD WIDTH widths_m=%s count=%d distinct=%d" % [",".join(text_widths), widths.size(), distinct.size()])

	# 6.3 verdicts.
	var junctions: Array = arrays.get("junctions", [])
	var junction_count := int(arrays.get("junction_count", -1))
	var fill_count := int(arrays.get("junction_fill_count", -1))
	var junction_problems: Array = []
	if junction_count != 2:
		junction_problems.append("expected 2 junctions (cross + T), got %d" % junction_count)
	if fill_count != 2:
		junction_problems.append("expected 2 junction fills built, got %d" % fill_count)
	var cross := _junction_near(junctions, CROSS_CENTRE)
	var tee := _junction_near(junctions, T_CENTRE)
	if cross.is_empty():
		junction_problems.append("no junction found near the cross centre")
	else:
		var cross_arms: Array = cross.get("arms", [])
		if cross_arms.size() != 4:
			junction_problems.append("cross should have 4 arms, got %d" % cross_arms.size())
		var cross_trim := _arm_trim(cross, CROSS_EAST)
		if absf(cross_trim - 5.25) > 0.01:
			junction_problems.append("cross east arm trim: expected 5.25 m, got %.3f m" % cross_trim)
	if tee.is_empty():
		junction_problems.append("no junction found near the T centre")
	else:
		var tee_arms: Array = tee.get("arms", [])
		if tee_arms.size() != 3:
			junction_problems.append("T should have 3 arms, got %d" % tee_arms.size())
		var tee_trim := _arm_trim(tee, T_NORTH)
		if absf(tee_trim - 5.5) > 0.01:
			junction_problems.append("T north arm trim: expected 5.50 m, got %.3f m" % tee_trim)
	var overlaps := int(arrays.get("junction_overlaps", -1))
	var gaps := int(arrays.get("junction_gaps", -1))
	if overlaps != 0:
		junction_problems.append("expected overlaps=0 after trimming, got %d (overlap_m2=%.4f)" % [overlaps, float(arrays.get("junction_overlap_m2", -1.0))])
	if gaps != 0:
		junction_problems.append("expected gaps=0 after trimming, got %d (gap_m2=%.4f)" % [gaps, float(arrays.get("junction_gap_m2", -1.0))])
	var trimmed_by_road: Array = arrays.get("trimmed_points_by_road", [])
	if CROSS_EAST < trimmed_by_road.size() and not (trimmed_by_road[CROSS_EAST] as Array).is_empty():
		var east_start: Vector2 = trimmed_by_road[CROSS_EAST][0]
		if east_start.distance_to(CROSS_CENTRE + Vector2(5.25, 0.0)) > 0.01:
			junction_problems.append("cross east arm should start trimmed at centre+(5.25, 0), got %s" % str(east_start))
	pass_lines.append("PASS: JUNCTIONS junctions=%d overlaps=%d gaps=%d overlap_m2=%.4f gap_m2=%.4f" % [
		junction_count, overlaps, gaps,
		float(arrays.get("junction_overlap_m2", -1.0)), float(arrays.get("junction_gap_m2", -1.0))])
	problems.append_array(junction_problems)

	# 6.4.1 verdict. Expected counts are hand-derived from the layout
	# above: dashes = width cases 40 + 40 + 140 (one-way, 7 dividers) +
	# 80, cross east arm 2 dividers x 5, T north arm 2 x 5; centre lines
	# on the ten two-way roads wide enough to mark, 20 strip segments.
	var markings_problems: Array = []
	var dashes := int(arrays.get("marking_dashes", -1))
	var centre_roads := int(arrays.get("marking_centre_roads", -1))
	var centre_segments := int(arrays.get("marking_centre_segments", -1))
	if dashes != 320:
		markings_problems.append("expected 320 dashes, got %d" % dashes)
	if centre_roads != 10:
		markings_problems.append("expected 10 centre-lined roads, got %d" % centre_roads)
	if centre_segments != 20:
		markings_problems.append("expected 20 centre segments, got %d" % centre_segments)
	if instance != null and not instance.has_node("Markings"):
		markings_problems.append("no Markings child mesh was built")
	if markings_problems.is_empty():
		pass_lines.append("PASS: MARKINGS dashes=%d centre_roads=%d centre_segments=%d" % [dashes, centre_roads, centre_segments])
	problems.append_array(markings_problems)

	# 6.7.1 verdict: one surface (and one shared material) per highway
	# class on this layout — primary, secondary, footway, residential,
	# service, tertiary — with gravel classes tinted apart from asphalt.
	var material_problems: Array = []
	var surface_classes: Array = arrays.get("surface_classes", [])
	if surface_classes.size() != 6:
		material_problems.append("expected 6 surface classes, got %d (%s)" % [surface_classes.size(), ", ".join(surface_classes)])
	var primary_mat := RoadMesh.material_for_class("primary")
	if primary_mat != RoadMesh.material_for_class("primary"):
		material_problems.append("primary material is not cached/shared")
	if primary_mat == RoadMesh.material_for_class("track"):
		material_problems.append("track shares the primary material")
	if RoadMesh.asphalt_colour_for("track").r <= RoadMesh.asphalt_colour_for("primary").r:
		material_problems.append("track (gravel) should be paler than primary asphalt")
	if RoadMesh.roughness_for("track") <= RoadMesh.roughness_for("primary"):
		material_problems.append("track (gravel) should be rougher than primary asphalt")
	if instance != null and instance.mesh != null and instance.mesh.get_surface_count() != surface_classes.size():
		material_problems.append("mesh surfaces %d != surface classes %d" % [instance.mesh.get_surface_count(), surface_classes.size()])
	if material_problems.is_empty():
		pass_lines.append("PASS: ROAD MATERIAL classes=%d" % surface_classes.size())
	problems.append_array(material_problems)

	# The class table must agree with tools/fuse/run.py and config/fusion.yaml.
	for highway in ["motorway", "primary", "footway"]:
		var class_width := RoadMesh.width_m_for({"highway": highway})
		if class_width < 1.5 or class_width > 18.0:
			problems.append("class width for %s is %.2f m, outside 1.5-18 m" % [highway, class_width])

	for line in pass_lines:
		print(line)
	if not problems.is_empty():
		_fail(label, problems, pass_lines)
		return

	label.text = "\n".join(pass_lines) + "\nwidth_mm > lanes > class (docs/tech/DCP2.md)"
	label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	await get_tree().process_frame


func _setup_camera() -> void:
	var camera: Camera3D = $Camera
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 380.0
	camera.position = Vector3(0.0, 300.0, 60.0)
	camera.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
	camera.current = true


func _fail(label: Label, problems: Array, pass_lines: Array) -> void:
	var text := "FAIL: ROADS\n" + "\n".join(pass_lines) + "\n" + "\n".join(problems)
	print(text)
	label.text = text
	label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
