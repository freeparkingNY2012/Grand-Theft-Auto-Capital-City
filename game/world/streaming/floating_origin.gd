extends RefCounted
## Floating origin (step 4.3.1).
##
## World positions are kept relative to `origin`. When the camera gets more
## than SHIFT_RADIUS_M (1000 m) from the origin, the origin jumps to the
## camera and every registered node moves by the same -delta, so
## node.global_position + origin (the true world position) is unchanged
## and floats stay small and precise.
##
## Usage: register top-level world nodes with register(), call
## maybe_shift(camera_pos) once per frame, and place new nodes at
## world_pos - origin.

const SHIFT_RADIUS_M := 1000.0

var origin := Vector3.ZERO
var _nodes: Array = []


func register(node: Node3D) -> void:
	if node != null and not _nodes.has(node):
		_nodes.append(node)


func unregister(node: Node3D) -> void:
	_nodes.erase(node)


## True world position of a node currently placed relative to origin.
func world_position_of(node: Node3D) -> Vector3:
	return node.global_position + origin


## Shift when beyond the radius. Returns true when a shift happened.
## After shifting, camera relative position is (camera_pos - new_origin) == 0
## and every node's world position is preserved exactly (same float
## subtraction/addition pair), so error stays far below 1 mm.
func maybe_shift(camera_pos: Vector3) -> bool:
	if camera_pos.distance_to(origin) <= SHIFT_RADIUS_M:
		return false
	var delta := camera_pos - origin
	for node in _nodes:
		var n: Node3D = node
		if is_instance_valid(n):
			n.global_position -= delta
	origin = camera_pos
	return true
