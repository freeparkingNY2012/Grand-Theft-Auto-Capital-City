extends RefCounted
## First terrain material (step 5.3.3).
##
## A flat StandardMaterial3D: one albedo colour, roughness high, no
## textures. Shading comes from the vertex normals built in
## terrain_mesh.gd/heightfield.gd, so slopes read as ground under the roads
## instead of one flat silhouette. Use make_material() once and share the
## instance, or call apply() to set it as a MeshInstance3D's override.
##
## Back-face culling stays at the default (back culling): the tile winding
## faces up (see terrain_mesh.gd), so the ground is visible from above and
## culled from below, as real ground is.

const ALBEDO := Color(0.40, 0.48, 0.32)
const ROUGHNESS := 0.95


static func make_material() -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = ALBEDO
	material.roughness = ROUGHNESS
	return material


## Put the shared terrain material on a mesh instance. Returns the material
## that was set (handy for tests).
static func apply(instance: MeshInstance3D) -> StandardMaterial3D:
	var material := make_material()
	instance.material_override = material
	return material
