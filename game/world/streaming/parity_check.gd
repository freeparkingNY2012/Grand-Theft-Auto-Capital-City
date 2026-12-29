extends SceneTree
## Parity check helper for DCP1 (step 2.6.1).
##
## Run headless: godot --headless parity_check.gd <pack_path>
## Reads the pack with the Godot reader, prints "count=<n> sha256=<hash>",
## where sha256 is the hex digest of the zlib-compressed body bytes.

const DCP1Reader := preload("res://game/world/streaming/dcp1_reader.gd")
const PATH := OS.get_cmdline_args()[1] if OS.get_cmdline_args().size() > 1 else ""

func _init() -> void:
	if PATH == "":
		printerr("parity_check: no pack path given")
		quit(1)
	var records := DCP1Reader.read_pack(PATH)
	# Recompute the body sha256 from the raw file bytes (after the header).
	var file := FileAccess.open(PATH, FileAccess.READ)
	var data: PackedByteArray = file.get_buffer(file.get_length())
	file.close()
	var header_len := _read_u32(data, 5)
	var body_start := 9 + header_len
	var body_bytes := data.slice(body_start, data.size())
	var digest := _sha256_hex(body_bytes)
	print("count=%d sha256=%s" % [records.size(), digest])
	quit(0)


static func _read_u32(body: PackedByteArray, pos: int) -> int:
	return (body[pos] & 0xFF) | ((body[pos + 1] & 0xFF) << 8) | ((body[pos + 2] & 0xFF) << 16) | ((body[pos + 3] & 0xFF) << 24)


static func _sha256_hex(bytes: PackedByteArray) -> String:
	var h := Hashing.create()
	h.update(bytes)
	return h.finish_hex_string()
