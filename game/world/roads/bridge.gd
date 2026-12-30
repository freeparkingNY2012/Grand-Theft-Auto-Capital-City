extends Node3D
## Bridges and tunnels from pack records (step 6.6.1).
##
## Each road record is a centreline: "xy" holds [x_mm, y_mm] int64 pairs in
## EPSG:32618 millimetres, plus "bridge" (0 no/unknown, 1 yes, 2 viaduct),
## "tunnel" (0 no/unknown, 1 yes, 2 culvert) and "layer" (signed OSM layer,
## 0 the ground level) — docs/tech/DCP2.md §3. Those three fields are
## presence flags, not geometry, so the heights are decided here:
##
##   - bridge=yes: a deck ribbon at the ground height plus layer *
##     LAYER_HEIGHT_M (4 m per layer, the usual OSM step), with a railing
##     strip along each deck edge 1 m above the deck. The deck is flat: it
##     takes the ground height at the centreline midpoint and holds it, so
##     the terrain can never poke through the deck between the ends. A
##     bridge with layer 0 sits at ground level and is still drawn as a
##     deck, because the tag says it is one.
##   - tunnel=yes: a ribbon sunk TUNNEL_DEPTH_M (4 m) below the ground
##     datum, flat along its length, plus a portal wall at each end spanning
##     the road width and PORTAL_HEIGHT_M (4 m) tall. A tunnel ribbon is
##     never draped vertex-by-vertex onto the terrain the way road_mesh.gd
##     drapes normal roads, so it can never be painted onto a hill surface;
##     terrain_sample_allowed() says so in a form road_mesh.gd can call when
##     the builders are wired together. The ground mesh itself is untouched:
##     the deck is lifted above it and the tunnel sinks below it, which is
##     what "keep the ground mesh out of the way" means for a first cut.
##     Cutting a hole in the terrain under a tunnel is later work.
##
## Deck and tunnel widths come from RoadMesh.width_m_for() (step 6.2.1:
## width_mm, then lanes, then class), read-only — this file does not edit
## road_mesh.gd. Coordinates follow road_mesh.gd: east becomes +X, north
## becomes -Z, origin subtraction in int64 before any float conversion.
##
## Threading: build_bridge_arrays() touches no scene nodes and no engine
## singletons, so it runs on a WorkerThreadPool task (the road_mesh.gd
## pattern). Creating the ArrayMeshes and adding the MeshInstance3Ds happens
## here on the main thread when the task completes. Usage:
##
##     var bridges := Bridge.new()          # preload this script, add as child
##     bridges.build_finished.connect(_on_bridges_done)
##     bridges.request_bridges("P_1_1", pack["road"], origin_mm, terrain)
##
## signal build_finished(pack_id, node, stats)

signal build_finished(pack_id: String, node: Node3D, stats: Dictionary)

const Heightfield := preload("res://world/terrain/heightfield.gd")
const RoadMesh := preload("res://world/roads/road_mesh.gd")

const LAYER_HEIGHT_M := 4.0
const RAILING_WIDTH_M := 0.1
const RAILING_HEIGHT_M := 1.0
const TUNNEL_DEPTH_M := 4.0
const PORTAL_HEIGHT_M := 4.0
const DECK_LIFT_M := 0.15  # same lift as the road ribbon, above the deck datum

var _pending: Dictionary = {}  # task_id -> {"pack_id", "box"}


## True when the record is tagged bridge=yes or bridge=viaduct. Pure.
static func is_bridge_record(record: Dictionary) -> bool:
	return int(record.get("bridge", 0)) > 0


## True when the record is tagged tunnel=yes or tunnel=culvert. Pure.
static func is_tunnel_record(record: Dictionary) -> bool:
	return int(record.get("tunnel", 0)) > 0


## False for tunnels: a tunnel ribbon must never be sampled onto the terrain
## (see the header). road_mesh.gd should ask this before draping a ribbon.
## Pure.
static func terrain_sample_allowed(record: Dictionary) -> bool:
	return not is_tunnel_record(record)


## Deck height in metres: the ground height plus layer * LAYER_HEIGHT_M.
## Pure.
static func deck_height_m(record: Dictionary, ground_m: float) -> float:
	return ground_m + float(int(record.get("layer", 0))) * LAYER_HEIGHT_M


## Queue one pack's bridges and tunnels for building on a worker thread.
## Returns the WorkerThreadPool task id, or -1 when there is nothing to
## build. The worker writes its arrays into a shared box (@see
## _build_entry); the box is read here only after the task reports
## completion (the road_mesh.gd idiom).
func request_bridges(pack_id: String, records: Array, origin_mm: Array, terrain: Dictionary = {}) -> int:
	if records.is_empty():
		return -1
	var box: Dictionary = {"result": null}
	var terrain_copy := terrain.duplicate(true)
	var task_id := WorkerThreadPool.add_task(
		_build_entry.bind(records, origin_mm.duplicate(), terrain_copy, box), false, "bridge:" + pack_id)
	_pending[task_id] = {"pack_id": pack_id, "box": box}
	return task_id


## Worker-thread entry point. Pure maths (build_bridge_arrays) plus one
## write into the shared box; nothing here touches the scene tree.
static func _build_entry(records: Array, origin_mm: Array, terrain: Dictionary, box: Dictionary) -> void:
	box["result"] = build_bridge_arrays(records, origin_mm, terrain)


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
		add_child(build_nodes(arrays, pack_id))
		build_finished.emit(pack_id, self, arrays)


## Build the deck, railing, tunnel and portal meshes synchronously and
## return them as a node with one MeshInstance3D per surface. For tests and
## small packs; streaming code uses request_bridges().
static func build_mesh_sync(records: Array, origin_mm: Array, terrain: Dictionary = {}) -> Node3D:
	return build_nodes(build_bridge_arrays(records, origin_mm, terrain), "sync")


## Wrap build_bridge_arrays output in a node with one MeshInstance3D per
## surface (deck, railing, tunnel, portal), each with its own material.
## Main thread only.
static func build_nodes(arrays: Dictionary, pack_id: String) -> Node3D:
	var root := Node3D.new()
	root.name = "Bridges_" + pack_id
	var deck := MeshInstance3D.new()
	deck.name = "Decks_" + pack_id
	deck.mesh = make_mesh(arrays["deck"])
	var deck_material := StandardMaterial3D.new()
	deck_material.albedo_color = Color(0.40, 0.40, 0.42)
	deck_material.roughness = 0.9
	deck_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	deck.material_override = deck_material
	root.add_child(deck)
	var railing := MeshInstance3D.new()
	railing.name = "Railings_" + pack_id
	railing.mesh = make_mesh(arrays["railing"])
	var railing_material := StandardMaterial3D.new()
	railing_material.albedo_color = Color(0.75, 0.75, 0.72)
	railing_material.roughness = 0.6
	railing_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	railing.material_override = railing_material
	root.add_child(railing)
	var tunnel := MeshInstance3D.new()
	tunnel.name = "Tunnels_" + pack_id
	tunnel.mesh = make_mesh(arrays["tunnel"])
	var tunnel_material := StandardMaterial3D.new()
	tunnel_material.albedo_color = Color(0.25, 0.25, 0.27)
	tunnel_material.roughness = 0.95
	tunnel_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	tunnel.material_override = tunnel_material
	root.add_child(tunnel)
	var portal := MeshInstance3D.new()
	portal.name = "Portals_" + pack_id
	portal.mesh = make_mesh(arrays["portal"])
	var portal_material := StandardMaterial3D.new()
	portal_material.albedo_color = Color(0.55, 0.50, 0.45)
	portal_material.roughness = 0.9
	portal_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	portal.material_override = portal_material
	root.add_child(portal)
	return root


## Turn one pack's road records into deck, railing, tunnel and portal
## arrays. Pure maths; safe to run on a worker thread. Returns {"deck",
## "railing", "tunnel", "portal", "bridge_count", "tunnel_count",
## "portal_count", "railing_count", "skipped"} where the four surfaces are
## each {"vertices", "normals", "indices", "vertex_count"}. Records that
## are neither bridge nor tunnel are skipped (they are road_mesh.gd's job).
## Decks and tunnel ribbons are flat at their datum heights; only the datum
## itself comes from one terrain sample at the centreline midpoint.
static func build_bridge_arrays(records: Array, origin_mm: Array, terrain: Dictionary = {}) -> Dictionary:
	var deck := {"vertices": PackedVector3Array(), "normals": PackedVector3Array(), "indices": PackedInt32Array()}
	var railing := {"vertices": PackedVector3Array(), "normals": PackedVector3Array(), "indices": PackedInt32Array()}
	var tunnel := {"vertices": PackedVector3Array(), "normals": PackedVector3Array(), "indices": PackedInt32Array()}
	var portal := {"vertices": PackedVector3Array(), "normals": PackedVector3Array(), "indices": PackedInt32Array()}
	var bridges := 0
	var tunnels := 0
	var portals := 0
	var railings := 0
	var skipped := 0
	var origin_x := int(origin_mm[0])
	var origin_y := int(origin_mm[1])

	for record in records:
		var xy: Array = record.get("xy", [])
		if xy.size() < 2:
			skipped += 1
			continue
		var bridge := is_bridge_record(record)
		var is_tunnel := is_tunnel_record(record)
		if not bridge and not is_tunnel:
			skipped += 1
			continue
		var half_width := RoadMesh.width_m_for(record) * 0.5

		var points: Array = []
		for pair in xy:
			var east_m := float(int(pair[0]) - origin_x) / 1000.0
			var north_m := float(int(pair[1]) - origin_y) / 1000.0
			points.append(Vector2(east_m, north_m))

		var ground := _midpoint_ground(points, terrain)
		if bridge:
			var deck_y := deck_height_m(record, ground) + DECK_LIFT_M
			if _append_flat_ribbon(deck, points, half_width, deck_y):
				bridges += 1
				if _append_edge_strip(railing, points, half_width, 1.0, deck_y + RAILING_HEIGHT_M):
					railings += 1
				if _append_edge_strip(railing, points, half_width, -1.0, deck_y + RAILING_HEIGHT_M):
					railings += 1
			else:
				skipped += 1
		if is_tunnel:
			var tunnel_y := ground - TUNNEL_DEPTH_M
			if _append_flat_ribbon(tunnel, points, half_width, tunnel_y):
				tunnels += 1
				portals += _append_portals(portal, points, half_width, tunnel_y)
			else:
				skipped += 1

	deck["vertex_count"] = (deck["vertices"] as PackedVector3Array).size()
	railing["vertex_count"] = (railing["vertices"] as PackedVector3Array).size()
	tunnel["vertex_count"] = (tunnel["vertices"] as PackedVector3Array).size()
	portal["vertex_count"] = (portal["vertices"] as PackedVector3Array).size()
	return {
		"deck": deck,
		"railing": railing,
		"tunnel": tunnel,
		"portal": portal,
		"bridge_count": bridges,
		"tunnel_count": tunnels,
		"portal_count": portals,
		"railing_count": railings,
		"skipped": skipped,
	}


## Ground height at the centreline midpoint: one terrain sample, or 0 m
## with no terrain dictionary. Decks and tunnel ribbons take this single
## datum and hold it flat; neither is draped vertex-by-vertex.
static func _midpoint_ground(points: Array, terrain: Dictionary) -> float:
	if terrain.is_empty() or points.is_empty():
		return 0.0
	var mid: Vector2 = points[points.size() / 2]
	var sample := Heightfield.sample_height(terrain, mid.x, mid.y)
	if bool(sample.get("found", false)):
		return float(sample.get("height", 0.0))
	return 0.0


## Append a flat ribbon at a fixed height along a centreline, spanning the
## full width. Returns true when at least two points survived.
static func _append_flat_ribbon(strip: Dictionary, points: Array, half_width: float, y: float) -> bool:
	var vertices: PackedVector3Array = strip["vertices"]
	var normals: PackedVector3Array = strip["normals"]
	var indices: PackedInt32Array = strip["indices"]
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
		var side := Vector2(-dir.y, dir.x)
		var centre: Vector2 = points[i]
		var left_east := centre.x + side.x * half_width
		var left_north := centre.y + side.y * half_width
		var right_east := centre.x - side.x * half_width
		var right_north := centre.y - side.y * half_width
		vertices.append(Vector3(left_east, y, -left_north))
		vertices.append(Vector3(right_east, y, -right_north))
		normals.append(Vector3.UP)
		normals.append(Vector3.UP)
		kept += 1
	if kept < 2:
		vertices.resize(first_vertex)
		normals.resize(first_vertex)
		return false
	for i in range(first_vertex, vertices.size() - 2, 2):
		indices.append_array(PackedInt32Array([i, i + 1, i + 2, i + 1, i + 3, i + 2]))
	return true


## Append one railing strip: RAILING_WIDTH_M wide, just inside the deck
## edge, on the "sign" side of the centreline (+1 left, -1 right). Returns
## true when at least two points survived.
static func _append_edge_strip(strip: Dictionary, points: Array, half_width: float, sign: float, y: float) -> bool:
	var vertices: PackedVector3Array = strip["vertices"]
	var normals: PackedVector3Array = strip["normals"]
	var indices: PackedInt32Array = strip["indices"]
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
		var side := Vector2(-dir.y, dir.x) * sign
		var centre: Vector2 = points[i]
		var inner_east := centre.x + side.x * (half_width - RAILING_WIDTH_M)
		var inner_north := centre.y + side.y * (half_width - RAILING_WIDTH_M)
		var outer_east := centre.x + side.x * half_width
		var outer_north := centre.y + side.y * half_width
		vertices.append(Vector3(inner_east, y, -inner_north))
		vertices.append(Vector3(outer_east, y, -outer_north))
		normals.append(Vector3.UP)
		normals.append(Vector3.UP)
		kept += 1
	if kept < 2:
		vertices.resize(first_vertex)
		normals.resize(first_vertex)
		return false
	for i in range(first_vertex, vertices.size() - 2, 2):
		indices.append_array(PackedInt32Array([i, i + 1, i + 2, i + 1, i + 3, i + 2]))
	return true


## Append one portal wall at each centreline end: a vertical quad spanning
## the road width, from the tunnel ribbon height up PORTAL_HEIGHT_M, facing
## along the road direction. Returns the number of walls appended (0, 1 or
## 2). The quad is two triangles; with culling disabled it reads from
## either side.
static func _append_portals(portal: Dictionary, points: Array, half_width: float, base_y: float) -> int:
	var vertices: PackedVector3Array = portal["vertices"]
	var normals: PackedVector3Array = portal["normals"]
	var indices: PackedInt32Array = portal["indices"]
	var appended := 0
	for end in [0, points.size() - 1]:
		var centre: Vector2 = points[end]
		var dir: Vector2
		if end == 0:
			dir = points[1] - points[0]
		else:
			dir = points[end] - points[end - 1]
		if dir.length_squared() <= 0.0:
			continue
		dir = dir.normalized()
		var side := Vector2(-dir.y, dir.x)
		var first := vertices.size()
		var top_y := base_y + PORTAL_HEIGHT_M
		vertices.append(Vector3(centre.x + side.x * half_width, base_y, -(centre.y + side.y * half_width)))
		vertices.append(Vector3(centre.x - side.x * half_width, base_y, -(centre.y - side.y * half_width)))
		vertices.append(Vector3(centre.x + side.x * half_width, top_y, -(centre.y + side.y * half_width)))
		vertices.append(Vector3(centre.x - side.x * half_width, top_y, -(centre.y - side.y * half_width)))
		for k in 4:
			normals.append(Vector3(dir.x, 0.0, -dir.y))
		indices.append_array(PackedInt32Array([first, first + 1, first + 2, first + 1, first + 3, first + 2]))
		appended += 1
	return appended


## Make an ArrayMesh from one surface dictionary. Main thread only.
static func make_mesh(surface: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	if int(surface.get("vertex_count", 0)) == 0:
		return mesh
	var surface_arrays: Array = []
	surface_arrays.resize(Mesh.ARRAY_MAX)
	surface_arrays[Mesh.ARRAY_VERTEX] = surface["vertices"]
	surface_arrays[Mesh.ARRAY_NORMAL] = surface["normals"]
	surface_arrays[Mesh.ARRAY_INDEX] = surface["indices"]
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, surface_arrays)
	return mesh
