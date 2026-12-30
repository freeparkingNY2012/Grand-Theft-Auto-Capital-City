extends Node3D
## D-057 step D: the fallback placeholder. No network. Checks the provenance
## marker (src=PROC, never OSM), the label text, and the ground size in metres
## for a known box: 0.005 deg of longitude at 38.8935 N is 433.2 m, and
## 0.003 deg of latitude is 334.0 m. The expected values are fixed numbers here, not
## a copy of the formula in fallback_tile.gd, so a change to the formula is caught.

const FallbackTile := preload("res://world/streaming/fallback_tile.gd")

const S := 38.892
const W := -77.040
const N := 38.895
const E := -77.035

func _ready() -> void:
	var label: Label = $UI/Label
	var problems: Array = []
	var lines: Array = []

	var info := FallbackTile.describe("T_test", S, W, N, E)
	if String(info["src"]) != "PROC":
		problems.append("src is %s, expected PROC" % String(info["src"]))
	if String(info["src"]) == "OSM":
		problems.append("placeholder claims OSM provenance")
	if not bool(info["placeholder"]):
		problems.append("placeholder flag is false")
	if String(info["label"]).find("src=PROC") < 0:
		problems.append("label does not carry src=PROC")

	var size := FallbackTile.size_m(S, W, N, E)
	var want_x := 433.2
	var want_y := 334.0
	lines.append("size %.1f x %.1f m" % [size.x, size.y])
	if absf(size.x - want_x) > 0.5 or absf(size.y - want_y) > 0.5:
		problems.append("size %.2f x %.2f m, expected %.2f x %.2f" % [size.x, size.y, want_x, want_y])

	var node := FallbackTile.build_node("T_test", S, W, N, E)
	if String(node.get_meta("src", "")) != "PROC":
		problems.append("node meta src is not PROC")
	var text_node := node.get_node_or_null("Label") as Label3D
	if text_node == null or text_node.text != FallbackTile.LABEL:
		problems.append("node has no Label3D with the placeholder text")
	var ground := node.get_node_or_null("Ground") as MeshInstance3D
	if ground == null or not (ground.mesh is PlaneMesh):
		problems.append("node has no PlaneMesh ground")
	elif absf((ground.mesh as PlaneMesh).size.x - want_x) > 0.5:
		problems.append("ground plane is the wrong width")
	add_child(node)

	if problems.is_empty():
		print("PASS: FALLBACK TILE src=PROC; %s" % "; ".join(PackedStringArray(lines)))
		label.text = "PASS  FALLBACK TILE\n" + "\n".join(PackedStringArray(lines))
		label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
	else:
		var joined := "\n".join(PackedStringArray(problems))
		print("FAIL: FALLBACK TILE %s" % joined)
		label.text = "FAIL  FALLBACK TILE\n" + joined
		label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
		get_tree().quit(2)
