extends RefCounted
## Floating origin (step 4.3.1).
##
## World coordinates are EPSG:32618 millimetres, about 4.3e9 for a DC northing.
## A float32 cannot hold that exactly (its integer range stops at 2^24), so a
## mesh placed at the world position jitters. The fix is to keep a local origin
## near the camera: geometry is placed in metres relative to that origin, and
## when the camera gets further than THRESHOLD_MM from the origin, the origin
## moves to the camera and everything local moves by the same amount, so world
## positions are unchanged.
##
## The arithmetic here is int64 end to end, so a shift is exact: the test in
## game/scripts/tests/origin_test.gd measures the position error in millimetres
## and expects 0 (the backlog asks for under 1 mm).
##
## Usage:
##     var origin := FloatingOrigin.new()
##     var shift := origin.update(camera_mm)     # [dx, dy] moved, or [0, 0]
##     var local := origin.to_local(world_mm)    # metres for the engine
##     var world := origin.to_world(local)       # back to absolute millimetres

const THRESHOLD_MM := 1_000_000  # 1 km

var origin_mm: Array = [0, 0]
var shifts: int = 0


## Move the origin to the camera when the camera is further than the threshold.
## Returns the shift applied as [dx, dy] millimetres, or [0, 0] when it did not move.
func update(camera_mm: Array) -> Array:
	var dx: int = int(camera_mm[0]) - int(origin_mm[0])
	var dy: int = int(camera_mm[1]) - int(origin_mm[1])
	# Do not square an absolute coordinate: a DC northing is about 4.3e9 mm and
	# dx * dx overflows int64 past ~3.04e9, which silently wrapped the comparison
	# into nonsense (D-023). Test the axes against the threshold first, then
	# square only the remainders, which are under 1e6 and cannot overflow.
	if abs(dx) > THRESHOLD_MM or abs(dy) > THRESHOLD_MM:
		pass
	elif dx * dx + dy * dy <= THRESHOLD_MM * THRESHOLD_MM:
		return [0, 0]
	origin_mm = [int(camera_mm[0]), int(camera_mm[1])]
	shifts += 1
	return [dx, dy]


## Absolute millimetres to millimetres relative to the origin.
func to_local(world_mm: Array) -> Array:
	return [int(world_mm[0]) - int(origin_mm[0]), int(world_mm[1]) - int(origin_mm[1])]


## Millimetres relative to the origin back to absolute millimetres.
func to_world(local_mm: Array) -> Array:
	return [int(local_mm[0]) + int(origin_mm[0]), int(local_mm[1]) + int(origin_mm[1])]


## Local position in metres, which is what a Node3D transform wants.
func to_local_metres(world_mm: Array) -> Array:
	var local := to_local(world_mm)
	return [float(local[0]) / 1000.0, float(local[1]) / 1000.0]


func distance_from_origin_mm(point_mm: Array) -> int:
	var dx: int = int(point_mm[0]) - int(origin_mm[0])
	var dy: int = int(point_mm[1]) - int(origin_mm[1])
	return int(round(sqrt(float(dx) * float(dx) + float(dy) * float(dy))))
