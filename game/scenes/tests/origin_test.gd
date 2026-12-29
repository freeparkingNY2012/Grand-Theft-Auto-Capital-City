extends Node
## Godot test scene for the floating origin (step 4.3.1).
##
## Attaches a FloatingOrigin controller, walks the camera past the 1000 m
## threshold, and prints PASS if the camera's world position is preserved to
## under 1 mm after the origin shifts. Run headless with:
##   godot --headless --script game/scenes/tests/origin_test.gd

const ERROR_LIMIT_M: float = 0.001

var _fo_script: Script
var _world: Node3D
var _cam: Node3D


func _ready() -> void:
	_fo_script = load("res://world/streaming/floating_origin.gd")
	_world = Node3D.new()
	add_child(_world)
	_cam = Node3D.new()
	_world.add_child(_cam)
	var fo = _fo_script.new()
	fo.camera_node = _cam
	fo.world_root = _world
	_world.add_child(fo)
	fo._ready()

	var target: Vector3 = Vector3(1500.0, 0.0, 0.0)
	_cam.global_position = target
	# Tick frames so _process runs and the shift fires.
	for _i in 4:
		await get_tree().process_frame

	var error: float = _cam.global_position.distance_to(target)
	if error < ERROR_LIMIT_M:
		print("PASS")
		get_tree().quit(0)
	else:
		print("FAIL: position error " + str(error) + " m (limit " + str(ERROR_LIMIT_M) + " m)")
		get_tree().quit(1)
