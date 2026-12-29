extends Node
## Preview capture. Run with: godot --path game -- --shot=<png path> [--frames=<n>]
## Saves one frame and quits. Used by tools/shot.sh and by the preview release workflow.

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var out_path := ""
	var frames := 30
	for a in args:
		if a.begins_with("--shot="):
			out_path = a.substr(7)
		elif a.begins_with("--frames="):
			frames = int(a.substr(9))
	if out_path == "":
		return
	_capture(out_path, frames)

func _capture(out_path: String, frames: int) -> void:
	for i in frames:
		await get_tree().process_frame
	var img := get_viewport().get_texture().get_image()
	var err := img.save_png(out_path)
	if err != OK:
		push_error("screenshot failed: %s (%d)" % [out_path, err])
		get_tree().quit(1)
		return
	print("screenshot saved: ", out_path)
	get_tree().quit(0)
