extends Node3D
## Streamed pilot city scene (GDScript). Step 4.6.1.
##
## Wires the Phase 4 streaming pieces into one scene: a keep-near controller
## that loads the pilot packs around the camera, road ribbons and building
## meshes built from a pack, and a floating-origin controller to hold precision.
## Used by the preview workflow to capture roads.png / buildings.png.

const PACK_PATH := "out/packs/pilot/P_0_0.pack"


func _ready() -> void:
	# Floating origin keeps precision as the camera moves.
	var fo := load("res://world/streaming/floating_origin.gd").new()
	add_child(fo)

	# Road ribbons from a pack.
	var road_mesh := load("res://world/roads/road_mesh.gd").new()
	road_mesh.pack_path = PACK_PATH
	add_child(road_mesh)

	# Building meshes from the same pack.
	var bld_mesh := load("res://world/buildings/building_mesh.gd").new()
	bld_mesh.pack_path = PACK_PATH
	add_child(bld_mesh)

	# Keep-near streaming controller with a camera node for the walk.
	var cam := Camera3D.new()
	cam.global_position = Vector3(0.0, 10.0, 0.0)
	add_child(cam)
	var keep := load("res://world/streaming/keep_near.gd").new()
	keep.camera_node = cam
	add_child(keep)
