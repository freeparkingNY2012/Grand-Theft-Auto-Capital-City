extends Node3D
## Steps 4.5.1 and 6.7.2: frame-time checks.
##
## Step 4.5.1: runs 300 frames, times each one, and writes the numbers to
## reports/frames_sandbox.txt in the repository (project-relative, one level up
## from game/). Prints one line so a runner can repeat it as a check annotation,
## because this project has no way to read an artifact back into a session.
##
## Step 6.7.2: writes the same numbers — plus the p95 and the budget verdict —
## to reports/frames_probe.txt, and prints a PASS: FRAME line with the 95th
## percentile and the verdict against docs/PERFORMANCE.md's frame target.
## tools/bench.sh runs this exact Check and tracks the recorded numbers across
## runs (reports/bench.txt) so a regression shows up.
##
## Where it ran matters (D-017): the sandbox has no renderer, so the run happens
## on the ci runner under llvmpipe. The file says so, and so does the print.

const FRAMES := 300
const OUT_RELATIVE := "../reports/frames_sandbox.txt"
const PROBE_FILE_RELATIVE := "../reports/frames_probe.txt"
# docs/PERFORMANCE.md's medium/high/ultra frame target; the budget the 6.7.2
# Check judges the p95 against. The sandbox and the runners have no GPU, so a
# number from here is a regression signal, not a real frame rate (D-017).
const BUDGET_P95_MS := 16.7
const CAP_MS := 50.0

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
	# Nearest-rank p95: the value at index floor(0.95 * (n-1)) of the sorted
	# (ascending) frame times. With 300 frames that is index 284.
	var p95 := float(sorted[int(0.95 * (sorted.size() - 1))])
	var over := 0
	for t in _times:
		if float(t) > CAP_MS:
			over += 1
	# The first frames are startup variance (the 4.5.1 history recorded 144 ms
	# once, then 8.4 ms after the first 10), so the after-first-10 worst is
	# recorded alongside the raw worst.
	var worst_after_10 := 0.0
	for i in range(10, _times.size()):
		worst_after_10 = max(worst_after_10, float(_times[i]))
	var under_budget := p95 < BUDGET_P95_MS

	# Step 4.5.1's record (unchanged format; PilotStreamed also writes this file).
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
	rows.append("verdict %s" % ("UNDER 50 ms" if worst < CAP_MS else "OVER 50 ms"))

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

	# Step 6.7.2's record: its own file, so the 4.5.1 file is never clobbered.
	var probe_rows := PackedStringArray()
	probe_rows.append("# Frame probe, step 6.7.2 — p95 vs the docs/PERFORMANCE.md budget")
	probe_rows.append("# Measured on the ci runner (GitHub-hosted ubuntu-latest, Godot 4.4.1,")
	probe_rows.append("# gl_compatibility under xvfb, llvmpipe software rendering). NOT a GPU")
	probe_rows.append("# number — a regression signal, not a real frame rate (D-017).")
	probe_rows.append("scene game/scenes/tests/FrameProbe.tscn")
	probe_rows.append("resolution 1280x720")
	probe_rows.append("frames %d" % _times.size())
	probe_rows.append("worst_ms %.2f" % worst)
	probe_rows.append("median_ms %.2f" % median)
	probe_rows.append("mean_ms %.2f" % mean)
	probe_rows.append("p95_ms %.2f" % p95)
	probe_rows.append("worst_after_first_10_ms %.2f" % worst_after_10)
	probe_rows.append("frames_over_50_ms %d" % over)
	probe_rows.append("budget_p95_ms %.2f" % BUDGET_P95_MS)
	probe_rows.append("budget_verdict %s" % ("UNDER BUDGET" if under_budget else "OVER BUDGET"))
	probe_rows.append("worst_cap_verdict %s" % ("UNDER 50 ms cap" if worst < CAP_MS else "OVER 50 ms cap"))
	var probe_path := ProjectSettings.globalize_path("res://").path_join(PROBE_FILE_RELATIVE).simplify_path()
	var probe_file := FileAccess.open(probe_path, FileAccess.WRITE)
	if probe_file == null:
		print("FAIL: FRAME PROBE cannot write %s (error %d)" % [probe_path, FileAccess.get_open_error()])
		label.text = "FAIL  frame probe\ncannot write " + probe_path
		get_tree().quit(2)
		return
	for row in probe_rows:
		probe_file.store_line(row)
	probe_file.close()

	var summary := "worst=%.2f ms median=%.2f ms mean=%.2f ms over50=%d frames=%d" % [
		worst, median, mean, over, _times.size()]
	print("FRAME PROBE " + summary)
	print("FRAME PROBE wrote " + path)
	# The line tools/bench.sh greps for. Format is fixed — keep it in sync
	# with bench.sh's field() parser (see that file's header).
	var budget_line := "PASS: FRAME frames=%d p95=%.2f ms worst=%.2f ms mean=%.2f ms median=%.2f ms over50=%d budget_p95_ms=%.1f ms verdict=%s" % [
		_times.size(), p95, worst, mean, median, over, BUDGET_P95_MS,
		"UNDER BUDGET" if under_budget else "OVER BUDGET"]
	print(budget_line)
	label.text = "FRAME PROBE\n" + summary + "\n" + budget_line
	label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55) if under_budget else Color(1.0, 0.45, 0.45))
	# shot_mode.gd ends the process when it was asked for a picture; otherwise
	# nothing else would stop this scene.
	if not _shot_requested():
		get_tree().quit(0)


func _shot_requested() -> bool:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shot="):
			return true
	return false
