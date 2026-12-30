extends SceneTree
## Headless test for game/world/streaming/tile_cache_evict.gd.
## Run: tools/bin/godot --headless --path game -s res://tests/tile_cache_evict_test.gd
## Uses TileCache (LS-B, from main) to write real entries, then evicts at a limit.

const TileCache := preload("res://world/streaming/tile_cache.gd")
const TileCacheEvict := preload("res://world/streaming/tile_cache_evict.gd")

const DIR := "user://cache_evict_test/"
var failures := 0


func check(cond: bool, what: String) -> void:
	print(("PASS  " if cond else "FAIL  ") + what)
	if not cond:
		failures += 1


func _initialize() -> void:
	_wipe()
	var reply := "x".repeat(1000)
	# Five entries, fetched at t=100..500 (oldest first).
	for i in 5:
		TileCache.store(DIR, "tile/%d" % i, "src", reply, 100 * (i + 1))
	var per_entry := TileCacheEvict.total_bytes(DIR) / 5
	check(per_entry > 1000, "each entry is over 1000 bytes (%d)" % per_entry)
	var all := TileCacheEvict.total_bytes(DIR)

	# Under the limit: nothing removed.
	check(TileCacheEvict.evict_to(DIR, all) == 0, "limit equal to total removes nothing")
	check(TileCacheEvict.total_bytes(DIR) == all, "total unchanged at the limit")

	# Limit for three entries: the two oldest go.
	var removed := TileCacheEvict.evict_to(DIR, per_entry * 3 + 10)
	check(removed == 2, "removes exactly 2 entries (removed %d)" % removed)
	check(TileCacheEvict.total_bytes(DIR) <= per_entry * 3 + 10, "total within limit after eviction")
	check(not TileCache.load_entry(DIR, "tile/0", "src")["hit"], "oldest entry (t=100) evicted")
	check(not TileCache.load_entry(DIR, "tile/1", "src")["hit"], "second oldest (t=200) evicted")
	check(TileCache.load_entry(DIR, "tile/4", "src")["hit"], "newest entry (t=500) kept")

	# Limit of zero clears everything.
	TileCacheEvict.evict_to(DIR, 0)
	check(TileCacheEvict.total_bytes(DIR) == 0, "limit 0 empties the cache")

	# Empty or missing directory is safe.
	check(TileCacheEvict.evict_to("user://no_such_cache/", 10) == 0, "missing directory: no error, nothing removed")

	_wipe()
	print("RESULT: %s (%d failures)" % ["PASS" if failures == 0 else "FAIL", failures])
	quit(0 if failures == 0 else 1)


func _wipe() -> void:
	var dir := DirAccess.open(DIR)
	if dir == null:
		return
	for f in dir.get_files():
		DirAccess.remove_absolute(DIR + f)
