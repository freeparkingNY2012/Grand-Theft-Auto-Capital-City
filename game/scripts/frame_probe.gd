extends Node3D
## Step 4.5.1: a rough frame-time check.
##
## Runs 300 frames, times each one, and writes the numbers to
## reports/frames_sandbox.txt in the repository (project-relative, one level up
## from game/). Prints one line so a runner can repeat it as a check annotation,
## because this project has no way to read an artifact back into a session.
##
## Where it ran matters (D-017): the sandbox has no renderer, so the run happens
## on the ci runner under llvmpipe. The file says so, and so does the print.

const FRAMES := 300
const OUT_RELATIVE := "../reports/frames_sandbox.txt"

var _times: Array = []
var _started := false


func _process(delta: float) -> void:
	if not _started:
		_started = true
		return
	_times.append(delta * 1000.0)
	if _times.size() < FRAMES:
		return
	_finish()


func _finish() -> void:
	var label: Label = $UI/Label
	var worst := 0.0
	var total := 0.0
	var sorted := _times.duplicate()
	sorted.sort()
	for t in _times:
		worst = max(worst, float(t))
		total += float(t)
	var mean := total / float(_times.size())
	var median := float(sorted[sorted.size() / 2])
	var over := 0
	for t in _times:
		if float(t) > 50.0:
			over += 1

	var rows := PackedStringArray()
	rows.append("# Rough frame times, step 4.5.1")
	rows.append("# Measured on the ci runner (GitHub-hosted ubuntu-latest, Godot 4.4.1,")
	rows.append("# gl_compatibility under xvfb, llvmpipe software rendering). The Arena")
	rows.append("# sandbox has no renderer, so this is not a sandbox measurement (D-017).")
	rows.append("frames %d" % _times.size())
	rows.append("worst_ms %.2f" % worst)
	rows.append("median_ms %.2f" % median)
	rows.append("mean_ms %.2f" % mean)
	rows.append("frames_over_50_ms %d" % over)
	rows.append("# delta is capped by the display's refresh (about 16.7 ms at 60 Hz), so a")
	rows.append("# worst frame equal to the cap means no frame took longer than the cap.")
	rows.append("verdict %s" % ("UNDER 50 ms" if worst < 50.0 else "OVER 50 ms"))

	var path := ProjectSettings.globalize_path("res://").path_join(OUT_RELATIVE).simplify_path()
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		print("FAIL: FRAME PROBE cannot write %s (error %d)" % [path, FileAccess.get_open_error()])
		label.text = "FAIL  frame probe\ncannot write " + path
		get_tree().quit(2)
		return
	for row in rows:
		file.store_line(row)
	file.close()

	var summary := "worst=%.2f ms median=%.2f ms mean=%.2f ms over50=%d frames=%d" % [
		worst, median, mean, over, _times.size()]
	print("FRAME PROBE " + summary)
	print("FRAME PROBE wrote " + path)
	label.text = "FRAME PROBE\n" + summary
	label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	# shot_mode.gd ends the process when it was asked for a picture; otherwise
	# nothing else would stop this scene.
	if not _shot_requested():
		get_tree().quit(0)


func _shot_requested() -> bool:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shot="):
			return true
	return false
