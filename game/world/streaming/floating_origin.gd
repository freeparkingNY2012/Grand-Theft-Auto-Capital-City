extends Node3D
## Floating origin (GDScript). Step 4.3.1.
##
## Keeps world geometry near the local origin so floating-point precision stays
## high near the camera. When the camera moves more than THRESHOLD metres from
## the current origin, the origin is moved to the camera: every geometry node
## (children of `world_root`, excluding the camera itself) is translated by the
## negated shift, so its position relative to the camera is preserved while the
## camera's own world-space position is untouched.
##
## The check (OriginTest.tscn) walks the camera past the threshold and asserts
## the camera's world position is preserved to under 1 mm.

const THRESHOLD: float = 1000.0

@export var camera_node: Node3D
@export var world_root: Node3D

var _origin: Vector3 = Vector3.ZERO
var _shift_count: int = 0


func _ready() -> void:
	_origin = Vector3.ZERO


func _process(_delta: float) -> void:
	if camera_node == null:
		return
	var cam_pos: Vector3 = camera_node.global_position
	var dist: float = cam_pos.distance_to(_origin)
	if dist > THRESHOLD:
		shift_origin(cam_pos)


func shift_origin(to: Vector3) -> void:
	## Move the origin to `to`. Translate every geometry node (children of
	## world_root except the camera) by -delta so their world positions are
	## re-referenced to the new origin without disturbing the camera.
	var delta: Vector3 = to - _origin
	if delta.length() < 1e-9:
		return
	if world_root != null:
		for child in world_root.get_children():
			if child == camera_node or child == self:
				continue
			child.global_position -= delta
	_origin = to
	_shift_count += 1


func get_shift_count() -> int:
	## How many times the origin has been shifted this run.
	return _shift_count


func get_origin() -> Vector3:
	## The current floating origin in world space.
	return _origin
