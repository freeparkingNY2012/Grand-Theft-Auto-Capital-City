extends Node3D
## Phase 0 placeholder world: a seeded, deterministic block of buildings on a ground plane.
## Replaced by the streamed pack loader in phase 4.

@export var seed_value: int = 20261229
@export var block_count: int = 12

const Attribution := preload("res://world/streaming/attribution.gd")

func _ready() -> void:
	_add_ground()
	Attribution.add_to(self)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	for i in block_count:
		for j in block_count:
			var h := rng.randf_range(6.0, 40.0)
			var w := rng.randf_range(10.0, 22.0)
			var d := rng.randf_range(10.0, 22.0)
			_add_box(Vector3(i * 40.0 - block_count * 20.0, h * 0.5, j * 40.0 - block_count * 20.0), Vector3(w, h, d), rng)

func _add_box(pos: Vector3, size: Vector3, rng: RandomNumberGenerator) -> void:
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mi.mesh = box
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color.from_hsv(0.06 + rng.randf() * 0.04, 0.25 + rng.randf() * 0.2, 0.5 + rng.randf() * 0.25)
	mat.roughness = 0.8
	mi.material_override = mat
	mi.position = pos
	add_child(mi)

func _add_ground() -> void:
	var mi := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(1200, 1200)
	mi.mesh = plane
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.32, 0.36, 0.3)
	mat.roughness = 0.95
	mi.material_override = mat
	add_child(mi)
