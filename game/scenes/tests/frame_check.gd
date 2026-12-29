extends Node3D
## Rough frame check (GDScript). Step 4.5.1.
##
## Runs a 300-frame loop, measuring the time of each frame with
## Time.get_ticks_usec(), and writes the per-frame times (one per line, in
## milliseconds) to reports/frames_sandbox.txt. The proper bench is in Phase
## 14; this is a rough sandbox check only.
##
## Run headless with:
##   godot --headless --script game/scenes/tests/frame_check.gd

const FRAME_COUNT := 300
const OUT_PATH := "reports/frames_sandbox.txt"

func _ready() -> void:
	var f := FileAccess.open(OUT_PATH, FileAccess.WRITE)
	if f == null:
		print("FAIL: cannot open " + OUT_PATH)
		get_tree().quit(1)
		return
	var worst: float = 0.0
	for i in FRAME_COUNT:
		var t0: int = Time.get_ticks_usec()
		await get_tree().process_frame
		var t1: int = Time.get_ticks_usec()
		var ms: float = float(t1 - t0) / 1000.0
		f.store_line(str(ms))
		worst = max(worst, ms)
	f.close()
	print("frames: %d, worst %.3f ms -> %s" % [FRAME_COUNT, worst, OUT_PATH])
	get_tree().quit(0)
