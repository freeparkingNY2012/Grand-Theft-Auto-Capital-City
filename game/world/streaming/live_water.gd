extends RefCounted
## D-057 step C (water part): live OpenStreetMap water records become the rings
## that water_mesh.gd draws.
##
## Input is a tile as osm_client.gd parses it: {"nodes": {id: {"lat", "lon"}},
## "ways": [{"id", "tags", "node_ids"}]}. Output has the same shape load_water()
## returns: an Array of rings, each an Array of Vector3 (x east, z = -north,
## y = 0) in metres relative to origin, ready for WaterMesh.build_arrays().
##
## Only closed ways tagged natural=water are areas, so only they become rings.
## Waterway lines (rivers, canals) are not areas and are skipped here; they are
## not drawn by this step.
##
## Node ids: JSON numbers parse as floats in Godot, but osm_client keys nodes by
## int, so every id is cast to int before lookup. Without that, no node is found.

const WaterMesh := preload("res://world/water/water_mesh.gd")


static func rings_from_tile(tile: Dictionary, origin: Vector2) -> Array:
	var rings: Array = []
	var nodes: Dictionary = tile.get("nodes", {})
	for way in tile.get("ways", []):
		var tags: Dictionary = way.get("tags", {})
		if String(tags.get("natural", "")) != "water":
			continue
		var ids: Array = way.get("node_ids", [])
		if ids.size() < 4:
			continue
		if int(ids[0]) != int(ids[ids.size() - 1]):
			continue  # not closed: a line, not an area
		var pts: Array = []
		var complete := true
		for nid in ids:
			var key := int(nid)
			if not nodes.has(key):
				complete = false  # a node outside the reply: skip the whole ring
				break
			var n: Dictionary = nodes[key]
			var e_n := WaterMesh.to_utm18n(float(n["lon"]), float(n["lat"]))
			pts.append(Vector3(e_n.x - origin.x, 0.0, -(e_n.y - origin.y)))
		if not complete:
			continue
		pts.pop_back()  # drop the closing point, as load_water() does for build_arrays()
		if pts.size() >= 3:
			rings.append(pts)
	return rings
