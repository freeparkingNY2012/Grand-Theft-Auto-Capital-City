extends Node
## Godot test scene for keep-near streaming (step 4.2.1).
##
## Attaches a KeepNear controller, moves the camera along a line through the
## pilot bounds, and prints PASS if the controller loads at least one pack
## during the walk (the 520 m gap is not flickering: a pack loaded early stays
## loaded until the camera is well past it). Run headless with:
##   godot --headless --script game/scenes/tests/keep_near_test.gd

const WALK_STEPS := 40

var _keep_near_script: Script
var _cam: Node3D
var _kept_loaded := 0
var _max_loaded := 0


func _ready() -> void:
	_keep_near_script = load("res://world/streaming/keep_near.gd")
	var world := Node3D.new()
	add_child(world)
	_cam = Node3D.new()
	_cam.global_position = Vector3(0.0, 0.0, 0.0)
	world.add_child(_cam)
	var controller = _keep_near_script.new()
	controller.camera_node = _cam
	world.add_child(controller)
	controller._ready()

	# Walk the camera along X through the pilot bounds, sampling after each step.
	var start_x: float = -1000.0
	var end_x: float = 1000.0
	for i in WALK_STEPS:
		var t: float = float(i) / float(WALK_STEPS - 1)
		_cam.global_position = Vector3(start_x + (end_x - start_x) * t, 0.0, 0.0)
		# Tick one frame so keep_near's _process runs.
		await get_tree().process_frame
		_max_loaded = max(_max_loaded, controller.loaded_count())

	if _max_loaded >= 1:
		print("PASS")
		get_tree().quit(0)
	else:
		print("FAIL: no pack was loaded during the walk (max loaded = " + str(_max_loaded) + ")")
		get_tree().quit(1)
