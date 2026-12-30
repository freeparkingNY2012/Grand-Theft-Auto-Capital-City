extends Node3D
## Step 6.7.2: hold the frame budget while the pilot city runs with roads,
## road markings and kerbs/footways on.
##
## It instances PilotStreamed (kerbs_on = true), waits for its streamed_ready
## signal (PASS: ROADS has printed), then times the next N frames, where N is
## the --frames= argument (default 300, as in the step's Check). The picture is
## saved to --shot= after the timing, and the process quits.
##
## Two things are deliberately different from PilotStreamed's own run:
## - PilotStreamed._process rewrites reports/frames_sandbox.txt on every frame.
##   That is a 4.5.1 debugging aid and would dominate what this probe measures,
##   so the pilot's _process is switched off here (its streaming does not use it).
## - The budget is the medium tier's frame target in docs/PERFORMANCE.md (16.7 ms).
##   The sandbox and the CI runner render with llvmpipe (software), so a number
##   measured there is not a GPU number. The printed line says where it ran.

const PILOT := preload("res://scenes/PilotStreamed.tscn")
const BUDGET_MS := 16.7
const WARMUP_FRAMES := 30

var _frames := 300
var _kerbs := true
var _shot_path := ""
var _pilot: Node
var _armed := false
var _warm := 0
var _times: Array = []
var _label: Label


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--frames="):
			_frames = int(a.substr(9))
		elif a.begins_with("--shot="):
			_shot_path = a.substr(7)
		elif a == "--kerbs=off":
			_kerbs = false
	_label = $UI/Label
	_label.text = "frame probe: building the pilot city with roads, markings and kerbs..."
	_pilot = PILOT.instantiate()
	_pilot.kerbs_on = _kerbs
	# PilotStreamed.tscn carries its own Shot node (shot_mode.gd). With --shot= it
	# would save its picture and quit after its own frame count, before this probe
	# has timed anything. Remove it from this instance only.
	var shot := _pilot.get_node_or_null("Shot")
	if shot != null:
		_pilot.remove_child(shot)
		shot.free()
	_pilot.streamed_ready.connect(_on_streamed_ready)
	add_child(_pilot)


func _on_streamed_ready() -> void:
	# Stop the pilot's per-frame file writer (see the header comment).
	_pilot.set_process(false)
	_armed = true


func _process(delta: float) -> void:
	if not _armed:
		return
	if _warm < WARMUP_FRAMES:
		_warm += 1
		return
	_times.append(delta * 1000.0)
	if _times.size() < _frames:
		return
	_finish()


func _finish() -> void:
	_armed = false
	var sorted := _times.duplicate()
	sorted.sort()
	var n := sorted.size()
	var p50 := float(sorted[n / 2])
	var p95 := float(sorted[min(n - 1, int(ceil(0.95 * n)) - 1)])
	var worst := float(sorted[n - 1])
	var kerbs: int = _pilot._kerb_nodes
	var where := "llvmpipe (software renderer; not a GPU measurement)"
	var verdict := "PASS: FRAME" if p95 <= BUDGET_MS else "MEASURED: FRAME OVER BUDGET"
	var line := "%s p95=%.2f ms p50=%.2f ms worst=%.2f ms budget=%.1f ms frames=%d kerb_packs=%d where=%s" % [
		verdict, p95, p50, worst, BUDGET_MS, n, kerbs, where]
	print(line)
	_label.text = line
	_label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55) if p95 <= BUDGET_MS else Color(0.95, 0.7, 0.4))
	if _shot_path != "":
		var img := get_viewport().get_texture().get_image()
		var err := img.save_png(_shot_path)
		if err != OK:
			push_error("screenshot failed: %s (%d)" % [_shot_path, err])
			get_tree().quit(1)
			return
		print("screenshot saved: ", _shot_path)
	get_tree().quit(0)
