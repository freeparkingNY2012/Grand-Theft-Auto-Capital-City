extends RefCounted
## OpenStreetMap credit (D-057 first step E, docs/tech/LIVE_STREAMING.md).
## OSM data is ODbL: the credit must appear on screen and in every export.
## Shot exports read the viewport, so a label on a CanvasLayer is in every PNG.

const TEXT := "© OpenStreetMap contributors"

## Adds a bottom-left credit label on its own CanvasLayer under `parent`.
static func add_to(parent: Node) -> Label:
	var layer := CanvasLayer.new()
	layer.name = "Attribution"
	layer.layer = 100
	parent.add_child(layer)
	var label := Label.new()
	label.name = "Label"
	label.text = TEXT
	label.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	label.offset_left = 16.0
	label.offset_top = -40.0
	label.offset_right = 520.0
	label.offset_bottom = -12.0
	label.add_theme_font_size_override("font_size", 18)
	label.add_theme_color_override("font_color", Color(1, 1, 1, 0.92))
	label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	label.add_theme_constant_override("shadow_offset_x", 1)
	label.add_theme_constant_override("shadow_offset_y", 1)
	layer.add_child(label)
	return label
