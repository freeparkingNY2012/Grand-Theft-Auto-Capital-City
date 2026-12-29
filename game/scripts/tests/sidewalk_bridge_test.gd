extends Node3D
## Steps 6.5.1 and 6.6.1: kerbs, sidewalks, bridges and tunnels.
##
## Kerb's own test scene (issue #140): RoadsTest is Lane-owned and Lane is
## active on it (issue #139), so these two Checks run here instead of in
## RoadsTest, to avoid editing another lane's file. The PASS lines are the
## same ones the backlog names; folding them into RoadsTest is a follow-up
## after Lane's PR merges.
##
## The records are synthetic on purpose: the rules are arithmetic, they need
## no data runner and no fixture file, and the numbers below are assertions.
## No terrain dictionary is passed, so the ground is flat at 0 m and every
## height below is exact.
##
## Rendered by tools/shot.sh, so it is both `PASS: SIDEWALKS` /
## `PASS: BRIDGES` lines and a picture (out/preview/roads_sidewalks.png) of
## footways beside roads, a bridge deck with railings, and a sunk tunnel
## with portal walls.

const Sidewalk := preload("res://world/roads/sidewalk.gd")
const Bridge := preload("res://world/roads/bridge.gd")

const ORIGIN_MM := [323000000, 4306000000]
# Local-metre box around the first six sidewalk cases; the seventh case is
# deliberately outside it.
const PILOT_BOX_M := [-200.0, -200.0, 200.0, 200.0]


func _ready() -> void:
	_build()


func _build() -> void:
	var label: Label = $UI/Label
	_setup_camera()
	var problems: Array = []

	# --- 6.5.1: kerbs and sidewalks -------------------------------------
	# [record overrides, expected footway strips, why this case exists]
	var walk_cases := [
		[{"highway": "residential", "sidewalk": 2}, 2, "sidewalk=both: two strips"],
		[{"highway": "residential", "sidewalk": 1}, 0, "sidewalk=no: skipped"],
		[{"highway": "primary", "sidewalk": 3}, 1, "sidewalk=left: one strip"],
		[{"highway": "primary", "sidewalk": 4}, 1, "sidewalk=right: one strip"],
		[{"highway": "residential", "sidewalk": 0}, 2, "unknown: class fallback (both)"],
		[{"highway": "motorway", "sidewalk": 0}, 0, "unknown: class fallback (none)"],
	]
	var walk_records: Array = []
	for index in walk_cases.size():
		var case: Array = walk_cases[index]
		var overrides: Dictionary = case[0]
		var expected := int(case[1])
		var why := String(case[2])
		# A straight 240 m road along +X, offset 40 m north per case so the
		# strips do not overlap in the picture.
		var y := ORIGIN_MM[1] + index * 40000
		var record := {
			"osm_id": 960000 + index,
			"xy": [
				[ORIGIN_MM[0] - 120000, y],
				[ORIGIN_MM[0], y],
				[ORIGIN_MM[0] + 120000, y],
			],
		}
		for key in overrides:
			record[key] = overrides[key]
		var sides := Sidewalk.sides_for(record)
		var got := int(sides[0]) + int(sides[1])
		if got != expected:
			problems.append("%s: expected %d strips, got %d" % [why, expected, got])
		walk_records.append(record)

	# Outside the pilot box: tagged both sides, but the centroid is far
	# north of the box, so the box check must skip it.
	var outside := {
		"osm_id": 960100,
		"highway": "residential",
		"sidewalk": 2,
		"xy": [
			[ORIGIN_MM[0] - 120000, ORIGIN_MM[1] + 500000],
			[ORIGIN_MM[0], ORIGIN_MM[1] + 500000],
			[ORIGIN_MM[0] + 120000, ORIGIN_MM[1] + 500000],
		],
	}
	var outside_arrays := Sidewalk.build_sidewalk_arrays([outside], ORIGIN_MM, {}, PILOT_BOX_M)
	if int(outside_arrays["strip_count"]) != 0:
		problems.append("outside the pilot box: expected 0 strips, got %d" % int(outside_arrays["strip_count"]))

	var walk_arrays := Sidewalk.build_sidewalk_arrays(walk_records, ORIGIN_MM, {}, PILOT_BOX_M)
	var strips := int(walk_arrays["strip_count"])
	var kerbs := int(walk_arrays["kerb_count"])
	if strips != 6 or kerbs != 6:
		problems.append("six cases should give 6 footway strips and 6 kerbs, got %d and %d" % [strips, kerbs])
	var footway_vertices: PackedVector3Array = walk_arrays["footway"]["vertices"]
	if footway_vertices.is_empty() or absf(footway_vertices[0].y - Sidewalk.FOOTWAY_LIFT_M) > 0.001:
		problems.append("footway strips are not at the footway lift height")
	var walk_node := Sidewalk.build_mesh_sync(walk_records, ORIGIN_MM, {}, PILOT_BOX_M)
	if walk_node == null or walk_node.get_child_count() != 2:
		problems.append("the sidewalk node did not build its two meshes")
	else:
		add_child(walk_node)

	# --- 6.6.1: bridges and tunnels --------------------------------------
	# [record overrides, expected deck y (or -1), why this case exists]
	var bridge_cases := [
		[{"highway": "primary", "bridge": 1, "layer": 1, "width_mm": 10000}, 4.15, "bridge=yes layer=1: deck at 4 m + lift"],
		[{"highway": "primary", "bridge": 2, "layer": 0, "width_mm": 8000}, 0.15, "viaduct layer=0: deck at ground + lift"],
	]
	var bridge_records: Array = []
	for index in bridge_cases.size():
		var case: Array = bridge_cases[index]
		var overrides: Dictionary = case[0]
		var expected_y := float(case[1])
		var why := String(case[2])
		var y := ORIGIN_MM[1] + 300000 + index * 40000
		var record := {
			"osm_id": 961000 + index,
			"xy": [
				[ORIGIN_MM[0] - 120000, y],
				[ORIGIN_MM[0], y],
				[ORIGIN_MM[0] + 120000, y],
			],
		}
		for key in overrides:
			record[key] = overrides[key]
		if not Bridge.is_bridge_record(record):
			problems.append("%s: is_bridge_record is false" % why)
		if not Bridge.terrain_sample_allowed(record):
			problems.append("%s: a bridge should still be terrain-sampled" % why)
		bridge_records.append(record)

	var tunnel := {
		"osm_id": 961100,
		"highway": "primary",
		"tunnel": 1,
		"width_mm": 9000,
		"xy": [
			[ORIGIN_MM[0] - 120000, ORIGIN_MM[1] + 420000],
			[ORIGIN_MM[0], ORIGIN_MM[1] + 420000],
			[ORIGIN_MM[0] + 120000, ORIGIN_MM[1] + 420000],
		],
	}
	if not Bridge.is_tunnel_record(tunnel):
		problems.append("tunnel=yes: is_tunnel_record is false")
	if Bridge.terrain_sample_allowed(tunnel):
		problems.append("tunnel=yes: a tunnel must never be sampled onto the terrain")
	var normal := {
		"osm_id": 961101,
		"highway": "primary",
		"xy": [
			[ORIGIN_MM[0] - 120000, ORIGIN_MM[1] + 460000],
			[ORIGIN_MM[0], ORIGIN_MM[1] + 460000],
			[ORIGIN_MM[0] + 120000, ORIGIN_MM[1] + 460000],
		],
	}
	if Bridge.is_bridge_record(normal) or Bridge.is_tunnel_record(normal):
		problems.append("an untagged road is neither bridge nor tunnel")
	bridge_records.append(tunnel)
	bridge_records.append(normal)

	var bridge_arrays := Bridge.build_bridge_arrays(bridge_records, ORIGIN_MM)
	var bridges := int(bridge_arrays["bridge_count"])
	var tunnels := int(bridge_arrays["tunnel_count"])
	var portals := int(bridge_arrays["portal_count"])
	var railings := int(bridge_arrays["railing_count"])
	if bridges != 2 or tunnels != 1 or portals != 2 or railings != 4:
		problems.append("expected bridges=2 tunnels=1 portals=2 railings=4, got %d %d %d %d" % [bridges, tunnels, portals, railings])
	var deck_vertices: PackedVector3Array = bridge_arrays["deck"]["vertices"]
	if deck_vertices.is_empty() or absf(deck_vertices[0].y - 4.15) > 0.001:
		problems.append("the first deck is not at 4.15 m (layer 1 + lift)")
	var tunnel_vertices: PackedVector3Array = bridge_arrays["tunnel"]["vertices"]
	if tunnel_vertices.is_empty() or absf(tunnel_vertices[0].y + Bridge.TUNNEL_DEPTH_M) > 0.001:
		problems.append("the tunnel ribbon is not sunk TUNNEL_DEPTH_M below the datum")
	var bridge_node := Bridge.build_mesh_sync(bridge_records, ORIGIN_MM)
	if bridge_node == null or bridge_node.get_child_count() != 4:
		problems.append("the bridge node did not build its four meshes")
	else:
		add_child(bridge_node)

	if not problems.is_empty():
		_fail(label, problems)
		return

	var walk_summary := "strips=%d kerbs=%d roads=%d skipped=%d" % [
		strips, kerbs, int(walk_arrays["road_count"]), int(walk_arrays["skipped"])]
	var bridge_summary := "bridges=%d tunnels=%d portals=%d railings=%d" % [bridges, tunnels, portals, railings]
	print("PASS: SIDEWALKS " + walk_summary)
	print("PASS: BRIDGES " + bridge_summary)
	label.text = "PASS  SIDEWALKS\n" + walk_summary.replace(" ", "\n") + \
		"\nPASS  BRIDGES\n" + bridge_summary.replace(" ", "\n") + \
		"\nkerb 0.15 m + footway 2 m (6.5.1); deck + railings, sunk tunnel (6.6.1)"
	label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	await get_tree().process_frame


func _setup_camera() -> void:
	var camera: Camera3D = $Camera
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 600.0
	# The cases span north 0..460 m (z = -north), so the view is centred
	# on north 230 m to keep every strip, deck and portal in the picture.
	camera.position = Vector3(0.0, 500.0, -230.0)
	camera.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
	camera.current = true


func _fail(label: Label, problems: Array) -> void:
	var text := "FAIL: SIDEWALKS/BRIDGES\n" + "\n".join(problems)
	print(text)
	label.text = text
	label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
