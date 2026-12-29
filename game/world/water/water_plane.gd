extends RefCounted
## Sea-level water plane (step 5.4.1).
##
## One flat, semi-transparent plane at sea level (0 m), sized to the loaded
## packs' overall bounds, so the Potomac, Tidal Basin and harbour show
## wherever the ground falls below it once terrain exists (step 5.3.4).
## OSM water polygons are deliberately deferred to step 5.4.3; this plane
## is the whole surface until then.
##
## Coordinates follow the game convention: east is +X, north is -Z, Y is up,
## all metres relative to the floating origin. Bounds and origin arrive in
## EPSG:32618 millimetres and are subtracted in int64 before any float
## conversion (the road_mesh.gd pattern), so a northing near 4.3e9 mm loses
## nothing.
##
## WATER_Y_M lifts the plane 5 cm above y=0: the placeholder ground plane
## in PilotStreamed also sits at y=0 today, and coplanar transparent
## surfaces z-fight. Sea level itself is 0 m; when 5.3.4 terrain lands,
## terrain below 0 m reads as water-covered and terrain above it stays dry.

const WATER_Y_M := 0.05
const ALBEDO := Color(0.15, 0.35, 0.55, 0.55)
const ROUGHNESS := 0.35


## Overall extent of bounds_mm relative to origin_mm, in metres. Returns
## {"size_m": Vector2(east-west, north-south), "centre_m": Vector2(east,
## north)}; size components are <= 0 for degenerate bounds.
static func extent_m(bounds_mm: Array, origin_mm: Array) -> Dictionary:
	var west := int(bounds_mm[0])
	var south := int(bounds_mm[1])
	var east := int(bounds_mm[2])
	var north := int(bounds_mm[3])
	var origin_x := int(origin_mm[0])
	var origin_y := int(origin_mm[1])
	var size := Vector2(float(east - west) / 1000.0, float(north - south) / 1000.0)
	var centre := Vector2(
		float((west + east) / 2 - origin_x) / 1000.0,
		float((south + north) / 2 - origin_y) / 1000.0)
	return {"size_m": size, "centre_m": centre}


## Flat semi-transparent water material: one colour, no textures yet.
static func make_material() -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = ALBEDO
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.roughness = ROUGHNESS
	# Seen from above; disable culling so the surface reads from any side.
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	return material


## Build the water plane for bounds_mm as a MeshInstance3D at sea level,
## centred on the bounds relative to origin_mm. Returns null when the
## bounds are degenerate (callers check extent_m() first if they want the
## numbers for a message).
static func make_water_plane(bounds_mm: Array, origin_mm: Array):
	var extents := extent_m(bounds_mm, origin_mm)
	var size: Vector2 = extents["size_m"]
	if size.x <= 0.0 or size.y <= 0.0:
		return null
	var centre: Vector2 = extents["centre_m"]
	var plane := PlaneMesh.new()
	plane.size = size
	var instance := MeshInstance3D.new()
	instance.name = "WaterPlane"
	instance.mesh = plane
	instance.material_override = make_material()
	# north is -Z, so the centre's north offset becomes a negative z.
	instance.position = Vector3(centre.x, WATER_Y_M, -centre.y)
	return instance
