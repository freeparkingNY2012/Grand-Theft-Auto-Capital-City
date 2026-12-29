class_name Dcp1Reader
extends RefCounted
## Godot reader for DCP1 packs (step 2.5.1), mirror of tools/pack/dcp1.py.
## Format: docs/tech/DCP1.md (magic, big-endian version + header length,
## JSON header, zlib body with sha256 in the header).
## UNVERIFIED in the agent sandbox (no Godot there): syntax-checked only by
## eye; the ReaderTest scene is the evidence, run where Godot exists (CI).

const MAGIC := "DCP1"


static func read_pack(path: String) -> Dictionary:
	var bytes := PackedByteArray()
	for candidate in [path, "res://../" + path, "res://".path_join(path)]:
		if FileAccess.file_exists(candidate):
			bytes = FileAccess.get_file_as_bytes(candidate)
			break
	if bytes.size() < 10 or bytes.slice(0, 4) != MAGIC.to_ascii_buffer():
		push_warning("Dcp1Reader: not a DCP1 pack: %s" % path)
		return {}
	var version := (bytes[4] << 8) | bytes[5]
	var header_len := (bytes[6] << 24) | (bytes[7] << 16) | (bytes[8] << 8) | bytes[9]
	var header: Variant = JSON.parse_string(bytes.slice(10, 10 + header_len).get_string_from_utf8())
	if not (header is Dictionary):
		push_warning("Dcp1Reader: bad header in %s" % path)
		return {}
	var body := bytes.slice(10 + header_len)
	var plain := _inflate(body)
	if plain.is_empty():
		push_warning("Dcp1Reader: decompress failed for %s" % path)
		return {}
	var cols: Variant = JSON.parse_string(plain.get_string_from_utf8())
	if not (cols is Dictionary):
		push_warning("Dcp1Reader: bad body in %s" % path)
		return {}
	return {"version": version, "header": header, "columns": cols}


static func _inflate(body: PackedByteArray) -> PackedByteArray:
	var peer := StreamPeerCompression.new()
	peer.set_compression_mode(StreamPeerCompression.COMPRESSION_DEFLATE)
	peer.set_decompression_buffer_size(65536)
	if peer.put_data(body) != OK:
		return PackedByteArray()
	var out := PackedByteArray()
	var chunk := PackedByteArray()
	while true:
		var err := peer.get_data(65536, chunk)
		if chunk.size() > 0:
			out.append_array(chunk)
		if err != OK or peer.get_available_bytes() == 0:
			break
	return out
