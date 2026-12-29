extends Node
## Step 4.5.1: rough frame check. Instantiates PilotStreamed (synthetic
## packs, D-016), then measures 300 process frames and writes
## reports/frames_sandbox.txt with worst/average frame times.
## The proper bench is phase 14; this only catches gross regressions.

const FRAMES := 300


func _ready() -> void:
	var scene: PackedScene = load("res://scenes/PilotStreamed.tscn")
	var instance := scene.instantiate()
	add_child(instance)
	var worst := 0
	var worst_after_10 := 0
	var total := 0
	var prev := Time.get_ticks_msec()
	for i in FRAMES:
		await get_tree().process_frame
		var now := Time.get_ticks_msec()
		var delta := int(now - prev)
		prev = now
		total += delta
		worst = maxi(worst, delta)
		if i >= 10:
			worst_after_10 = maxi(worst_after_10, delta)
	var avg := float(total) / float(FRAMES)
	var line := "FRAMES worst_ms=%d worst_after10_ms=%d avg_ms=%.2f frames=%d" % [
		worst, worst_after_10, avg, FRAMES]
	print(line)
	var path := ProjectSettings.globalize_path("res://../reports/frames_sandbox.txt")
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f != null:
		f.store_line("# 4.5.1 rough frame check (sandbox/CI software rendering, synthetic packs D-016)")
		f.store_line("# scene: PilotStreamed (roads at this commit; buildings land in 4.4.2)")
		f.store_line(line)
		f.close()
	get_tree().quit(0)
