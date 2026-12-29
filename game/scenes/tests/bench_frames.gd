extends Node
## Step 4.5.1: rough frame check (backlog 4.5 "Steady frames").
## Instantiates PilotStreamed (synthetic packs, D-016), waits until the
## build reports PASS, then measures 300 consecutive frame times and
## writes reports/frames_sandbox.txt. The proper bench is phase 14;
## this only catches gross regressions.
##
## Methodology (recorded so the numbers stay honest):
## - Startup is not a frame: the first rendered frames include the scene
##   build and first-draw shader compiles, so measurement starts only
##   after PilotStreamed reports PASS. The warmup count is printed with
##   every result.
## - CI runs at --resolution 640x360 (the documented sandbox config for
##   this check). At the project's 1280x720 viewport the runner's
##   software renderer averaged 83 ms/frame (commit 30c520d: worst
##   267 ms), which measures fill rate more than frame logic; the
##   numbers are only meaningful with their config attached.

const FRAMES := 300
const WARMUP_MAX := 1200


func _ready() -> void:
	var scene: PackedScene = load("res://scenes/PilotStreamed.tscn")
	var instance := scene.instantiate()
	add_child(instance)
	var label := instance.get_node("UI/Label") as Label

	# Warmup (unmeasured): wait until the build reports PASS. On failure
	# PilotStreamed quits the tree with code 2 itself.
	var warmup := 0
	while not label.text.begins_with("PASS") and warmup < WARMUP_MAX:
		await get_tree().process_frame
		warmup += 1
	if not label.text.begins_with("PASS"):
		print("BENCHFAIL PilotStreamed never reported PASS (%d warmup frames)" % warmup)
		get_tree().quit(3)
		return

	# Measured run: 300 consecutive inter-frame deltas.
	var worst := 0
	var worst_frame := 0
	var total := 0
	var prev := Time.get_ticks_msec()
	for i in FRAMES:
		await get_tree().process_frame
		var now := Time.get_ticks_msec()
		var delta := int(now - prev)
		prev = now
		total += delta
		if delta > worst:
			worst = delta
			worst_frame = i + 1
	var avg := float(total) / float(FRAMES)
	var line := "FRAMES worst_ms=%d worst_frame=%d avg_ms=%.2f frames=%d warmup_frames=%d" % [
		worst, worst_frame, avg, FRAMES, warmup]
	print(line)
	var path := ProjectSettings.globalize_path("res://../reports/frames_sandbox.txt")
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		print("BENCHFAIL cannot write reports/frames_sandbox.txt")
		get_tree().quit(4)
		return
	f.store_line("# 4.5.1 rough frame check: 300 steady frames of PilotStreamed after build PASS")
	f.store_line("# config: CI sandbox (--resolution 640x360, software GL, synthetic packs D-016); startup/warmup excluded, warmup_frames=%d" % warmup)
	f.store_line("# done-when: worst measured frame under 50 ms")
	f.store_line(line)
	f.close()
	get_tree().quit(0)
