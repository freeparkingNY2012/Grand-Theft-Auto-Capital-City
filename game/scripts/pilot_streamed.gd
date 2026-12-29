extends Node3D
## PilotStreamed (steps 4.4.1, 4.4.2): load the compiled pilot packs named by
## out/packs/pilot/manifest.json, build road ribbons on a WorkerThreadPool task
## (4.4.1) and add the mesh on the main thread, framed so the built roads fill
## the picture. Prints "PASS: ROADS BUILT ..." when ribbons were made.
##
## Build the packs first: python3 tools/pack/compile.py --pilot
## Rendered by tools/shot.sh: GODOT=tools/bin/godot tools/shot.sh \
##   game/scenes/PilotStreamed.tscn out/preview/roads.png 60
## On synthetic packs the road count is the synthetic count (D-016/D-028).

const PackIndex := preload("res://world/streaming/pack_index.gd")
const Reader := preload("res://world/streaming/dcp1_reader.gd")
const RoadMesh := preload("res://world/roads/road_mesh.gd")
const BuildingMesh := preload("res://world/buildings/building_mesh.gd")

const PACKS_RELATIVE := "../out/packs/pilot"


func _ready() -> void:
    var label: Label = $UI/Label
    var packs_dir := ProjectSettings.globalize_path("res://").path_join(PACKS_RELATIVE).simplify_path()
    var problems: Array = []
    var lines: Array = []

    var index := PackIndex.load_manifest(packs_dir.path_join("manifest.json"))
    var packs: Array = []
    var origin_mm: Array = [0, 0]
    if index.is_empty():
        problems.append("manifest not loaded from " + packs_dir)
    else:
        packs = PackIndex.packs(index)
        origin_mm = _grid_centre_mm(packs)

    var roads: Array = []
    var buildings: Array = []
    var packs_read := 0
    for info in packs:
        var pack_path := packs_dir.path_join(String(info["id"]) + ".dcp")
        var result: Dictionary = Reader.read_pack(pack_path)
        if result.is_empty():
            problems.append("pack not read: " + pack_path)
            continue
        packs_read += 1
        for road in result.get("road", []):
            roads.append(road)
        for building in result.get("building", []):
            buildings.append(building)

    lines.append("packs read: %d" % packs_read)
    lines.append("road records: %d" % roads.size())
    lines.append("building records: %d" % buildings.size())
    lines.append("origin_mm: %s" % str(origin_mm))

    if problems.is_empty() and roads.is_empty():
        problems.append("no road records in any pack (synthetic packs have 3)")
    if problems.is_empty() and buildings.is_empty():
        problems.append("no building records in any pack (synthetic packs have 3)")

    var vertex_count := 0
    var building_vertices := 0
    if problems.is_empty():
        print("building road ribbons on worker thread: %d roads" % roads.size())
        var holder: Array = []
        var task_id := WorkerThreadPool.add_task(
            Callable(RoadMesh, "build_into").bind(roads, origin_mm, holder), false, "road ribbons")
        while not WorkerThreadPool.is_task_completed(task_id):
            await get_tree().process_frame
        var arrays: Dictionary = holder[0] if not holder.is_empty() else {}
        vertex_count = (arrays.get("vertices", PackedVector3Array()) as PackedVector3Array).size()
        if vertex_count == 0:
            problems.append("road mesh has no vertices")
        else:
            var framed: Array = []
            framed.append_array(roads)
            framed.append_array(buildings)
            var bounds := RoadMesh.local_bounds(framed, origin_mm)
            _add_ground(bounds)
            var instance := MeshInstance3D.new()
            instance.name = "RoadRibbons"
            instance.mesh = RoadMesh.mesh_from_arrays(arrays)
            var material := StandardMaterial3D.new()
            material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
            material.albedo_color = Color(0.62, 0.62, 0.64)
            instance.material_override = material
            $Roads.add_child(instance)
            # Buildings (4.4.2): extrude footprints to height_mm, flat colour.
            # Culling disabled because footprint winding varies by source.
            var origin_v2 := Vector2(float(origin_mm[0]), float(origin_mm[1]))
            var building_mesh: ArrayMesh = BuildingMesh.build_buildings(buildings, origin_v2)
            if building_mesh.get_surface_count() == 0:
                problems.append("building mesh has no surfaces")
            else:
                building_vertices = (building_mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
                var buildings_instance := MeshInstance3D.new()
                buildings_instance.name = "Buildings"
                buildings_instance.mesh = building_mesh
                var building_material := StandardMaterial3D.new()
                building_material.albedo_color = Color(0.78, 0.66, 0.52)
                building_material.roughness = 1.0
                building_material.cull_mode = BaseMaterial3D.CULL_DISABLED
                buildings_instance.material_override = building_material
                $Roads.add_child(buildings_instance)
            _frame_camera(bounds)

    if problems.is_empty():
        print("PASS: ROADS BUILT BUILDINGS BUILT synthetic=%d packs=%d roads=%d vertices=%d buildings=%d building_vertices=%d" % [
            1, packs_read, roads.size(), vertex_count, buildings.size(), building_vertices])
        label.text = "PASS  ROADS BUILT (synthetic packs, D-016)\n" + "\n".join(PackedStringArray(lines))
        label.add_theme_color_override("font_color", Color(0.55, 0.95, 0.55))
    else:
        var joined := ""
        for problem in problems:
            joined += String(problem) + "\n"
        print("FAIL: ROADS " + joined.strip_edges())
        label.text = "FAIL  ROADS\n" + joined + "\n".join(PackedStringArray(lines))
        label.add_theme_color_override("font_color", Color(1.0, 0.45, 0.45))
        get_tree().quit(2)


func _grid_centre_mm(packs: Array) -> Array:
    var min_x := 0
    var min_y := 0
    var max_x := 0
    var max_y := 0
    for i in packs.size():
        var b: Array = packs[i]["bounds_mm"]
        if i == 0:
            min_x = int(b[0]); min_y = int(b[1]); max_x = int(b[2]); max_y = int(b[3])
        else:
            min_x = mini(min_x, int(b[0])); min_y = mini(min_y, int(b[1]))
            max_x = maxi(max_x, int(b[2])); max_y = maxi(max_y, int(b[3]))
    return [(min_x + max_x) / 2, (min_y + max_y) / 2]


func _frame_camera(bounds: Array) -> void:
    var centre := Vector3((float(bounds[0]) + float(bounds[2])) * 0.5, 0.0,
        (float(bounds[1]) + float(bounds[3])) * 0.5)
    var extent := maxf(float(bounds[2]) - float(bounds[0]), float(bounds[3]) - float(bounds[1]))
    var distance := clampf(extent * 1.35, 250.0, 6000.0)
    var camera: Camera3D = $Camera
    camera.position = centre + Vector3(0.0, distance * 0.85, distance * 0.55)
    camera.look_at(centre, Vector3.UP)


func _add_ground(bounds: Array) -> void:
    var centre := Vector3((float(bounds[0]) + float(bounds[2])) * 0.5, -0.05,
        (float(bounds[1]) + float(bounds[3])) * 0.5)
    var size_x := maxf(float(bounds[2]) - float(bounds[0]), 100.0) * 1.6
    var size_z := maxf(float(bounds[3]) - float(bounds[1]), 100.0) * 1.6
    var plane := PlaneMesh.new()
    plane.size = Vector2(size_x, size_z)
    var ground := MeshInstance3D.new()
    ground.name = "Ground"
    ground.mesh = plane
    ground.position = centre
    var material := StandardMaterial3D.new()
    material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    material.albedo_color = Color(0.16, 0.19, 0.14)
    ground.material_override = material
    add_child(ground)
