extends Node3D
## Step 4.3.1 test scene: at 75 km from the origin a shift must happen and
## the round-trip position error must stay under 1 mm. Prints PASS/FAIL;
## run via tools/shot.sh.

const FloatingOriginScript := preload("res://world/streaming/floating_origin.gd")


func _ready() -> void:
	var fo = FloatingOriginScript.new()
	var far_camera := Vector3(75000, 0, 0)
	var shifted: bool = fo.maybe_shift(far_camera)
	var probe := Vector3(12345.678, 10.0, -987.654)
	var err: float = fo.position_error(probe)
	var no_shift_at_start: bool = FloatingOriginScript.new().maybe_shift(Vector3(500, 0, 0)) == false
	if shifted and no_shift_at_start and err < 0.001:
		print("PASS floating-origin error_mm=", err * 1000.0)
	else:
		print("FAIL floating-origin shifted=", shifted, " err=", err)
