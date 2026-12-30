extends RefCounted
## D-057 step D: the placeholder for a streamed tile that has no OpenStreetMap data.
##
## When osm_client.gd cannot give a tile (no network, a bad reply, or no data for
## the box), the streamed world needs something in that place. This is it: a flat
## ground plane the size of the tile, with a label that says it is a placeholder.
## It is marked src=PROC, the same provenance value the pack compiler uses for
## synthetic or filled data, so it can never be mistaken for OSM data. The label
## sits on the plane so it shows in every shot export.
##
## Wiring this into keep_near.gd (step C) is a separate step.

const SRC := "PROC"
const LABEL := "PLACEHOLDER src=PROC: no OpenStreetMap data for this tile"
const METRES_PER_DEG_LAT := 111320.0


## The tile as data: what the placeholder claims about itself.
static func describe(tile_key: String, south: float, west: float, north: float, east: float) -> Dictionary:
	return {
		"ok": true,
		"placeholder": true,
		"src": SRC,
		"tile_key": tile_key,
		"label": LABEL,
		"south": south,
		"west": west,
		"north": north,
		"east": east,
	}


## Ground size of the tile in metres: x is east-west, y is north-south.
static func size_m(south: float, west: float, north: float, east: float) -> Vector2:
	var mid_lat := (south + north) * 0.5
	var east_west := (east - west) * METRES_PER_DEG_LAT * cos(deg_to_rad(mid_lat))
	var north_south := (north - south) * METRES_PER_DEG_LAT
	return Vector2(east_west, north_south)


## The placeholder as a node: a Node3D with a "Ground" plane and a "Label".
## Meta "src" is set to PROC on the root so a reader can check provenance.
static func build_node(tile_key: String, south: float, west: float, north: float, east: float) -> Node3D:
	var root := Node3D.new()
	root.name = "Placeholder_" + tile_key
	root.set_meta("src", SRC)
	root.set_meta("tile_key", tile_key)

	var size := size_m(south, west, north, east)
	var plane := PlaneMesh.new()
	plane.size = size
	var ground := MeshInstance3D.new()
	ground.name = "Ground"
	ground.mesh = plane
	root.add_child(ground)

	var label := Label3D.new()
	label.name = "Label"
	label.text = LABEL
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.font_size = 96
	label.pixel_size = 0.5
	label.position = Vector3(0.0, 12.0, 0.0)
	root.add_child(label)
	return root
