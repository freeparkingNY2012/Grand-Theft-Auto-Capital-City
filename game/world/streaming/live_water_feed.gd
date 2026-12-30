extends RefCounted
## D-057 step C (water feed): one live tile's water rings become a MeshInstance3D.
##
## apply_tile() builds the mesh from the parsed tile (see live_water.gd) and adds
## it under parent, named "LiveWater_<tile_key>". Applying the same key again
## replaces the mesh, so a tile is never drawn twice. remove_tile() takes it away.
## The tile request is not here: the caller (keep_near / osm_client wiring) fetches
## the tile and passes the reply in.

const LiveWater := preload("res://world/streaming/live_water.gd")
const WaterMesh := preload("res://world/water/water_mesh.gd")

const NAME_PREFIX := "LiveWater_"


## Build (or replace) the water mesh for one tile. origin_m is the floating origin
## in metres. Returns the MeshInstance3D, or null when the tile has no water areas.
static func apply_tile(parent: Node, tile_key: String, tile: Dictionary, origin_m: Vector2) -> MeshInstance3D:
	remove_tile(parent, tile_key)
	var rings := LiveWater.rings_from_tile(tile, origin_m)
	if rings.is_empty():
		return null
	var arrays := WaterMesh.build_arrays(rings)
	if int(arrays.get("vertex_count", 0)) == 0:
		return null
	var instance := MeshInstance3D.new()
	instance.name = NAME_PREFIX + tile_key
	instance.mesh = WaterMesh.make_mesh(arrays)
	instance.material_override = _material()
	parent.add_child(instance)
	return instance


## Remove the water mesh for one tile, if there is one.
static func remove_tile(parent: Node, tile_key: String) -> void:
	var node := parent.get_node_or_null(NAME_PREFIX + tile_key)
	if node != null:
		parent.remove_child(node)
		node.queue_free()


## The same look as the pilot's sea-level plane (pilot_streamed.gd, 5.4.1).
static func _material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.10, 0.30, 0.55, 0.7)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.2
	# Water is seen from above; the ring winding can face away from the camera.
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat
