extends RefCounted
## D-057 step B: disk cache for OSM tile replies.
##
## One file per (tile, source). The source is the Overpass query text, hashed
## with SHA-256, so when the query changes (new tags, new kinds) the old files
## are not read: a cache entry only matches the query it was made from.
##
## Files live under user:// (per machine, not in the repo, not in the sandbox).
## Only raw reply text is stored; parsing stays in osm_client.gd.
##
## Usage:
##     var cache := TileCache.new()
##     var h := TileCache.source_hash(query)
##     if cache.has_tile("tile_12_34", h):
##         text = cache.load_tile("tile_12_34", h)
##     else:
##         ... fetch ...
##         cache.store_tile("tile_12_34", h, text)

const DEFAULT_DIR := "user://osm_tiles"

var cache_dir: String = DEFAULT_DIR


## SHA-256 of the query text, as lowercase hex. This is the "source" half of the key.
static func source_hash(query: String) -> String:
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(query.to_utf8_buffer())
	return ctx.finish().hex_encode()


## File name for one (tile, source) pair. Tile keys are reduced to [A-Za-z0-9_-]
## so a key cannot escape the cache directory.
static func file_name(tile_key: String, source: String) -> String:
	var safe := ""
	for i in tile_key.length():
		var code := tile_key.unicode_at(i)
		var keep := (code >= 48 and code <= 57) or (code >= 65 and code <= 90) \
			or (code >= 97 and code <= 122) or code == 95 or code == 45  # 0-9 A-Z a-z _ -
		safe += tile_key[i] if keep else "_"
	return "%s__%s.json" % [safe, source.substr(0, 16)]


func path_for(tile_key: String, source: String) -> String:
	return cache_dir.path_join(file_name(tile_key, source))


func has_tile(tile_key: String, source: String) -> bool:
	return FileAccess.file_exists(path_for(tile_key, source))


## Returns the cached reply text, or "" on a miss.
func load_tile(tile_key: String, source: String) -> String:
	var path := path_for(tile_key, source)
	if not FileAccess.file_exists(path):
		return ""
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return ""
	return f.get_as_text()


## Stores the reply text. Writes to a temp file first, so a crash mid-write
## leaves no half-written entry under the real name. Returns false on failure.
func store_tile(tile_key: String, source: String, text: String) -> bool:
	if DirAccess.make_dir_recursive_absolute(cache_dir) != OK:
		return false
	var path := path_for(tile_key, source)
	var tmp := path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(text)
	f.close()
	var dir := DirAccess.open(cache_dir)
	if dir == null:
		return false
	if FileAccess.file_exists(path):
		dir.remove(path.get_file())
	return dir.rename(tmp.get_file(), path.get_file()) == OK


func remove_tile(tile_key: String, source: String) -> bool:
	var path := path_for(tile_key, source)
	if not FileAccess.file_exists(path):
		return false
	var dir := DirAccess.open(cache_dir)
	return dir != null and dir.remove(path.get_file()) == OK
