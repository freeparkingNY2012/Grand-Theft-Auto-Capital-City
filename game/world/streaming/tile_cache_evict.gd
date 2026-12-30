extends RefCounted
## Size limit for the tile cache (Tile-Cache lane, role item: eviction).
##
## Works on the layout written by tile_cache.gd (LS-B): each entry is
## <name>.json (the reply) and <name>.meta.json (sidecar with fetched_unix).
## Does not change tile_cache.gd.
##
## Policy: when the total size of all entries is over max_bytes, delete whole
## entries, oldest fetched_unix first, until the total is within the limit.
## This is oldest-fetched, not least-recently-used: the sidecar has no access
## time, and adding one would change LS-B's file.

const ENTRY_SUFFIX := ".meta.json"


## Total bytes of every entry (reply plus sidecar) under cache_dir.
static func total_bytes(cache_dir: String) -> int:
	var total := 0
	for e in _entries(cache_dir):
		total += int(e["bytes"])
	return total


## Deletes the oldest entries until total_bytes() <= max_bytes.
## Returns the number of entries removed.
static func evict_to(cache_dir: String, max_bytes: int) -> int:
	var entries := _entries(cache_dir)
	var total := 0
	for e in entries:
		total += int(e["bytes"])
	entries.sort_custom(func(a, b): return int(a["fetched"]) < int(b["fetched"]) if int(a["fetched"]) != int(b["fetched"]) else String(a["base"]) < String(b["base"]))
	var removed := 0
	for e in entries:
		if total <= max_bytes:
			break
		var base: String = e["base"]
		DirAccess.remove_absolute(ProjectSettings.globalize_path(base + ".json"))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(base + ".meta.json"))
		total -= int(e["bytes"])
		removed += 1
	return removed


## One dictionary per entry: {"base", "bytes", "fetched"}. Entries whose
## sidecar or reply is missing, or whose sidecar is unreadable, are skipped.
static func _entries(cache_dir: String) -> Array:
	var out: Array = []
	var dir := DirAccess.open(cache_dir)
	if dir == null:
		return out
	for f in dir.get_files():
		if not f.ends_with(ENTRY_SUFFIX):
			continue
		var base := cache_dir.path_join(f.trim_suffix(ENTRY_SUFFIX))
		var reply_path := base + ".json"
		if not FileAccess.file_exists(reply_path):
			continue
		var meta: Variant = JSON.parse_string(FileAccess.get_file_as_string(base + ENTRY_SUFFIX))
		if typeof(meta) != TYPE_DICTIONARY:
			continue
		var bytes := _size(reply_path) + _size(base + ENTRY_SUFFIX)
		out.append({"base": base, "bytes": bytes, "fetched": int(meta.get("fetched_unix", 0))})
	return out


static func _size(path: String) -> int:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return 0
	var n := f.get_length()
	f.close()
	return int(n)
