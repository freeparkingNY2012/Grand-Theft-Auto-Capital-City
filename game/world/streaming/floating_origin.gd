class_name FloatingOrigin
extends RefCounted
## Floating origin (step 4.3.1). World positions stay in true metres inside
## this object; rendering code works in local space (world - origin). When
## the camera gets more than SHIFT_DISTANCE from the origin, the origin
## jumps to the camera (x/z) so local coordinates stay small and jitter-free
## far from zero. Y (height) is left untouched.

const SHIFT_DISTANCE := 1000.0

var origin := Vector3.ZERO


func to_local(world_pos: Vector3) -> Vector3:
	return world_pos - origin


func to_world(local_pos: Vector3) -> Vector3:
	return local_pos + origin


func maybe_shift(camera_world_pos: Vector3) -> bool:
	if camera_world_pos.distance_to(origin) > SHIFT_DISTANCE:
		origin = Vector3(camera_world_pos.x, origin.y, camera_world_pos.z)
		return true
	return false


## Round-trip error for a world position after shifting: must stay < 1 mm
## for the test scene to pass.
func position_error(world_pos: Vector3) -> float:
	return to_world(to_local(world_pos)).distance_to(world_pos)
