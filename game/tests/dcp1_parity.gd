extends SceneTree
## Parity check between the Godot DCP1 reader and the Python writer.
##
## Reads the fixture pack written by tools/make_test_pack.py and compares it
## with out/packs/test/expected.json: pack id, body sha256, record counts and
## every field of a sample of records. Prints "PARITY OK" and exits 0 when they
## agree, prints the differences and exits 1 when they do not.
##
## Run: godot --headless --path game --script res://tests/dcp1_parity.gd \
##        -- --pack=<file.dcp> --expected=<expected.json>
## tools/parity.sh runs it and prints PARITY OK for the backlog check.

const Reader := preload("res://world/streaming/dcp1_reader.gd")


func _initialize() -> void:
	var pack_path := ""
	var expected_path := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--pack="):
			pack_path = arg.substr(7)
		elif arg.begins_with("--expected="):
			expected_path = arg.substr(11)
	if pack_path == "" or expected_path == "":
		printerr("usage: -- --pack=<file.dcp> --expected=<expected.json>")
		quit(2)
		return

	var failures := _compare(pack_path, expected_path)
	if failures.is_empty():
		print("GODOT READER: PARITY OK")
		quit(0)
		return
	for line in failures:
		printerr("PARITY FAIL: " + str(line))
	print("PARITY FAILED")
	quit(1)


func _compare(pack_path: String, expected_path: String) -> Array:
	var failures: Array = []
	var expected := _load_json(expected_path)
	if expected.is_empty():
		failures.append("cannot read " + expected_path)
		return failures

	var result: Dictionary = Reader.read_pack(pack_path)
	if result.is_empty():
		failures.append("godot reader returned nothing for " + pack_path)
		return failures

	var header: Dictionary = result["header"]
	if String(header.get("pack_id", "")) != String(expected.get("pack_id", "")):
		failures.append("pack_id %s != %s" % [str(header.get("pack_id")), str(expected.get("pack_id"))])
	if String(header.get("body_sha256", "")) != String(expected.get("body_sha256", "")):
		failures.append("body_sha256 %s != %s" % [str(header.get("body_sha256")), str(expected.get("body_sha256"))])

	var counts: Dictionary = expected.get("record_counts", {})
	for rtype in counts:
		var want := int(counts[rtype])
		var got: int = -1
		if result.has(rtype):
			got = (result[rtype] as Array).size()
		if got != want:
			failures.append("%s: %d records, python says %d" % [rtype, got, want])

	for sample in expected.get("samples", []):
		var rtype := String(sample.get("type", ""))
		var index := int(sample.get("index", -1))
		if not result.has(rtype):
			failures.append("%s: reader has no such record type" % rtype)
			continue
		var rows: Array = result[rtype]
		if index < 0 or index >= rows.size():
			failures.append("%s[%d]: reader has %d records" % [rtype, index, rows.size()])
			continue
		var row: Dictionary = rows[index]
		var fields: Dictionary = sample.get("fields", {})
		for field in fields:
			var line := _compare_field(rtype, index, field, fields[field], row)
			if line != "":
				failures.append(line)
	return failures


func _compare_field(rtype: String, index: int, field: String, want: Variant, row: Dictionary) -> String:
	var label := "%s[%d].%s" % [rtype, index, field]
	if field == "xy":
		if not row.has("xy"):
			return label + ": reader has no xy"
		var got_points: Array = row["xy"]
		var want_points: Array = want
		if got_points.size() != want_points.size():
			return "%s: %d points, python says %d" % [label, got_points.size(), want_points.size()]
		for i in want_points.size():
			var got_point: Array = got_points[i]
			if int(got_point[0]) != int(want_points[i][0]) or int(got_point[1]) != int(want_points[i][1]):
				return "%s[%d]: (%d,%d) != (%d,%d)" % [
					label, i,
					int(got_point[0]), int(got_point[1]),
					int(want_points[i][0]), int(want_points[i][1]),
				]
		return ""
	if not row.has(field):
		return label + ": reader has no such field"
	if typeof(want) == TYPE_STRING:
		if String(row[field]) != String(want):
			return "%s: %s != %s" % [label, str(row[field]), str(want)]
		return ""
	if int(row[field]) != int(want):
		return "%s: %d != %d" % [label, int(row[field]), int(want)]
	return ""


func _load_json(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		printerr("cannot open " + path)
		return {}
	var text := file.get_as_text()
	file.close()
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		printerr("not a JSON object: " + path)
		return {}
	return parsed
