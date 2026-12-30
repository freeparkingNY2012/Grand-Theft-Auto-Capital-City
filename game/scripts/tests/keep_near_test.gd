extends Node3D
## Step 4.2.1: a scripted walk for keep-near streaming.
##
## Checks the hysteresis directly: a pack loaded at 0 m is still loaded when the
## camera is 470 m away (inside the 520 m drop radius) and is dropped at 530 m,
## and nothing is loaded and unloaded in the same update.

const PackIndex := preload("res://world/streaming/pack_index.gd")
const KeepNear := preload("res://world/streaming/keep_near.gd")

const MANIFEST_RELATIVE := "../out/packs/pilot/manifest.json"


func _ready() -> void:
	var label: Label = $UI/Label
	var path := ProjectSettings.globalize_path("res://").path_join(MANIFEST_RELATIVE).simplify_path()
	var index := PackIndex.load_manifest(path)
	var problems: Array = []
	var lines: Array = []

	if index.is_empty():
		problems.append("manifest not loaded from " + path)
	else:
		var all := PackIndex.packs(index)
		if all.is_empty():
			problems.append("index has no packs")
		else:
			var streamer := KeepNear.new()
			var first: Dictionary = all[0]
			var bounds: Array = first["bounds_mm"]
			var pack_id := String(first["id"])

			# stand just inside the first pack
			var inside := [int(bounds[0]) + 1000, int(bounds[1]) + 1000]
			var step1 := streamer.update(inside, index)
			lines.append("inside %s: loaded %d, unloaded %d" % [pack_id, step1["load"].size(), step1["unload"].size()])
			if not streamer.is_loaded(pack_id):
				problems.append("%s did not load when the camera was inside it" % pack_id)
			if step1["unload"].size() != 0:
				problems.append("something unloaded on the first update")

			# 470 m east of its east edge: inside the drop radius, so it stays
			var at_470 := [int(bounds[2]) + 470_000, int(bounds[1]) + 1000]
			var step2 := streamer.update(at_470, index)
			lines.append("470 m out: kept %s=%s, loaded %d" % [pack_id, str(streamer.is_loaded(pack_id)), step2["load"].size()])
			if not streamer.is_loaded(pack_id):
				problems.append("%s was dropped at 470 m; the drop radius is 520 m" % pack_id)
			if _overlap(step2):
				problems.append("a pack was loaded and unloaded in the same update (470 m)")

			# 530 m out: past the drop radius, so it goes
			var at_530 := [int(bounds[2]) + 530_000, int(bounds[1]) + 1000]
			var step3 := streamer.update(at_530, index)
			lines.append("530 m out: %s loaded=%s, unloaded %d" % [pack_id, str(streamer.is_loaded(pack_id)), step3["unload"].size()])
			if streamer.is_loaded(pack_id):
				problems.append("%s stayed loaded at 530 m; the drop radius is 520 m" % pack_id)
			if _overlap(step3):
				problems.append("a pack was loaded and unloaded in the same update (530 m)")

			# a scripted walk: 20 steps of 100 m east along the grid, then back
			var walker := KeepNear.new()
			var x := int(bounds[0]) + 1000
			var y := int(bounds[1]) + 1000
			var loads := 0
			var drops := 0
			for i in 20:
				var change := walker.update([x, y], index)
				if _overlap(change):
					problems.append("load and unload in one update during the walk")
				loads += change["load"].size()
				drops += change["unload"].size()
				x += 100_000
			for i in 20:
				var change := walker.update([x, y], index)
				loads += change["load"].size()
				drops += change["unload"].size()
				x -= 100_000
			lines.append("walk: %d loads, %d drops, %d loaded at the end" % [loads, drops, walker.loaded_ids().size()])
			if loads == 0:
				problems.append("the walk loaded nothing")
			if drops == 0:
				problems.append("the walk unloaded nothing, so the hysteresis never fired")

	# D-057 step C: the tile trigger uses the same 420 m / 520 m rule
	var tile := {"id": "live_tile", "bounds_mm": [0, 0, 1_000_000, 1_000_000]}
	var tiler := KeepNear.new()
	var t_in := tiler.update_tiles([500_000, 500_000], [tile])
	if not t_in["load"].has("live_tile"):
		problems.append("tile did not load when the camera was inside it")
	var t_400 := tiler.update_tiles([1_000_000 + 400_000, 500_000], [tile])
	if not tiler.tiles_loaded_ids().has("live_tile") or t_400["unload"].size() != 0:
		problems.append("tile dropped at 400 m; the drop radius is 520 m")
	var kept_400 := tiler.tiles_loaded_ids().has("live_tile")
	var t_600 := tiler.update_tiles([1_000_000 + 600_000, 500_000], [tile])
	if tiler.tiles_loaded_ids().has("live_tile") or not t_600["unload"].has("live_tile"):
		problems.append("tile stayed loaded at 600 m; the drop radius is 520 m")
	var t_far := KeepNear.new()
	if t_far.update_tiles([3_000_000, 500_000], [tile])["load"].size() != 0:
		problems.append("tile loaded at 2 km; the load radius is 420 m")
	lines.append("tiles: in=%d, 400 m kept=%s, 600 m dropped=%s" % [t_in["load"].size(), str(kept_400), str(t_600["unload"].has("live_tile"))])
	_report(label, problems, lines, "KEEP NEAR")


func _overlap(change: Dictionary) -> bool:
	for pack_id in change["load"]:
		if change["unload"].has(pack_id):
			return true
	return false


func _report(label: Label, problems: Array, lines: Array, what: String) -> void:
	var text := ""
	for line in lines:
		text += String(line) + "\n"
	if problems.is_empty():
		print("PASS: %s %s" % [what, "; ".join(PackedStringArray(lines))])
		label.text = "PASS  " + what + "\n" + text
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := ""
		for problem in problems:
			joined += String(problem) + "\n"
		print("FAIL: %s %s" % [what, joined.strip_edges()])
		label.text = "FAIL  " + what + "\n" + joined + "\n" + text
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)
