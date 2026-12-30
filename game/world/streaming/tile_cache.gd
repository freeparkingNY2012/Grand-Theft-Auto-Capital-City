extends RefCounted
## D-057 step B: disk cache for OSM tile replies, under user://cache/.
##
## An entry is keyed by the tile key AND the source hash (sha256 of the Overpass
## query), so a change to the query makes old entries miss. Each entry is two
## files named by sha256(tile_key + "|" + source_hash): the raw reply (.json) and
## a sidecar (.meta.json) with the tile key, source hash, sha256 of the reply, and
## the fetch time. A read re-hashes the reply; any mismatch is a miss, never data.
##
## Wiring the cache into osm_client.gd (use it before any network call) is step C.

const ROOT := "user://cache/"

static func sha256_hex(text: String) -> String:
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(text.to_utf8_buffer())
	return ctx.finish().hex_encode()


## The source hash for a query: a new query means a new source version.
static func source_hash(query: String) -> String:
	return sha256_hex(query)


static func entry_name(tile_key: String, src_hash: String) -> String:
	return sha256_hex(tile_key + "|" + src_hash)


## Writes one reply and its sidecar. Creates the directory if needed.
static func store(cache_dir: String, tile_key: String, src_hash: String, reply: String, fetched_unix: int) -> Error:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(cache_dir))
	var base := cache_dir.path_join(entry_name(tile_key, src_hash))
	var f := FileAccess.open(base + ".json", FileAccess.WRITE)
	if f == null:
		return FileAccess.get_open_error()
	f.store_string(reply)
	f.close()
	var meta := {
		"tile_key": tile_key,
		"source_hash": src_hash,
		"reply_sha256": sha256_hex(reply),
		"fetched_unix": fetched_unix,
	}
	var m := FileAccess.open(base + ".meta.json", FileAccess.WRITE)
	if m == null:
		return FileAccess.get_open_error()
	m.store_string(JSON.stringify(meta))
	m.close()
	return OK


## Returns {"hit": bool, "text": String, "reason": String}. A hit needs both files,
## a matching tile key and source hash, and a reply whose sha256 matches the sidecar.
static func load_entry(cache_dir: String, tile_key: String, src_hash: String) -> Dictionary:
	var base := cache_dir.path_join(entry_name(tile_key, src_hash))
	if not FileAccess.file_exists(base + ".json") or not FileAccess.file_exists(base + ".meta.json"):
		return {"hit": false, "text": "", "reason": "no entry"}
	var meta = JSON.parse_string(FileAccess.get_file_as_string(base + ".meta.json"))
	if typeof(meta) != TYPE_DICTIONARY:
		return {"hit": false, "text": "", "reason": "bad meta"}
	if String(meta.get("tile_key", "")) != tile_key or String(meta.get("source_hash", "")) != src_hash:
		return {"hit": false, "text": "", "reason": "key mismatch"}
	var text := FileAccess.get_file_as_string(base + ".json")
	if sha256_hex(text) != String(meta.get("reply_sha256", "")):
		return {"hit": false, "text": "", "reason": "hash mismatch"}
	return {"hit": true, "text": text, "reason": ""}


## Removes one entry (both files). Returns true if the reply file existed.
static func remove_entry(cache_dir: String, tile_key: String, src_hash: String) -> bool:
	var base := cache_dir.path_join(entry_name(tile_key, src_hash))
	var existed := FileAccess.file_exists(base + ".json")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(base + ".json"))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(base + ".meta.json"))
	return existed
