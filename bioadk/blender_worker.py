"""Run inside Blender; accepts only the versioned local file protocol."""

import hashlib
import json
import math
import os
import platform
import re
from pathlib import Path
import sys
import time
import traceback
import uuid

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Quaternion, Vector


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, data):
    path = Path(path)
    temp = path.with_name(path.name + "." + uuid.uuid4().hex + ".partial")
    try:
        temp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def load_manifest(request):
    data = json.loads(Path(request["input_manifest"]).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("unsupported input manifest")
    return data


def checked_json(path, expected):
    path = Path(path)
    if not path.is_absolute() or not path.is_file() or sha256_file(path) != expected:
        raise ValueError("input file is missing or its SHA-256 does not match the manifest")
    return json.loads(path.read_text(encoding="utf-8"))


def prepared_data(manifest):
    prepared = checked_json(manifest["prepared_path"], manifest["prepared_sha256"])
    if prepared.get("schema_version") != 1 or prepared.get("units") != "angstrom" or prepared.get("evidence") not in {"modeled", "simulated"}:
        raise ValueError("unsupported prepared coordinate data")
    residues = prepared.get("residues")
    frames = prepared.get("coordinates")
    if not isinstance(residues, list) or not residues or not isinstance(frames, list) or len(frames) < 2:
        raise ValueError("missing residues or coordinate frames")
    for frame in frames:
        if len(frame) != len(residues):
            raise ValueError("frame and residue counts differ")
        for point in frame:
            if len(point) != 3 or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in point):
                raise ValueError("coordinates must be finite 3D points")
    if prepared["evidence"] == "simulated":
        times = prepared.get("physical_times_ps")
        if (not isinstance(times, list) or len(times) != len(frames)
                or any(not isinstance(t, (int, float)) or not math.isfinite(t) for t in times)
                or any(a >= b for a, b in zip(times, times[1:]))):
            raise ValueError("simulated coordinates require strictly increasing source times")
    return prepared


def runtime():
    build_hash = bpy.app.build_hash
    return {"executable": bpy.app.binary_path, "blender_version": bpy.app.version_string,
            "build_hash": build_hash.decode() if isinstance(build_hash, bytes) else str(build_hash),
            "python_version": sys.version, "platform": platform.platform(),
            "enabled_extensions": sorted(bpy.context.preferences.addons.keys())}


def probe(output):
    mesh = bpy.data.meshes.new("bioadk_probe")
    mesh.from_pydata([(0, 0, 0), (1, 0, 0)], [(0, 1)], [])
    obj = bpy.data.objects.new("bioadk_probe", mesh)
    bpy.context.scene.collection.objects.link(obj)
    passed = len(obj.data.vertices) == 2 and len(obj.data.edges) == 1
    report = {"schema_version": 1, **runtime(),
              "scene_operation": {"operation": "create two vertices and an edge", "passed": passed},
              "render_device": "not tested by environment probe"}
    if not passed:
        raise RuntimeError("basic Blender scene operation failed")
    write_json(output / "environment.json", report)
    return ["environment.json"]


def geometry_nodes(obj):
    group = bpy.data.node_groups.new("BioADK_CA_representation", "GeometryNodeTree")
    group.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    group.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nodes, links = group.nodes, group.links
    source = nodes.new("NodeGroupInput")
    target = nodes.new("NodeGroupOutput")
    to_curve = nodes.new("GeometryNodeMeshToCurve")
    circle = nodes.new("GeometryNodeCurvePrimitiveCircle")
    circle.inputs["Radius"].default_value = 0.045
    tube = nodes.new("GeometryNodeCurveToMesh")
    smooth = nodes.new("GeometryNodeSetShadeSmooth")
    points = nodes.new("GeometryNodeMeshToPoints")
    points.mode = "VERTICES"
    sphere = nodes.new("GeometryNodeMeshIcoSphere")
    sphere.inputs["Radius"].default_value = 0.13
    sphere.inputs["Subdivisions"].default_value = 2
    instances = nodes.new("GeometryNodeInstanceOnPoints")
    realize = nodes.new("GeometryNodeRealizeInstances")
    join = nodes.new("GeometryNodeJoinGeometry")
    links.new(source.outputs["Geometry"], to_curve.inputs["Mesh"])
    links.new(to_curve.outputs["Curve"], tube.inputs["Curve"])
    links.new(circle.outputs["Curve"], tube.inputs["Profile Curve"])
    links.new(source.outputs["Geometry"], points.inputs["Mesh"])
    links.new(points.outputs["Points"], instances.inputs["Points"])
    links.new(sphere.outputs["Mesh"], instances.inputs["Instance"])
    links.new(instances.outputs["Instances"], realize.inputs["Geometry"])
    links.new(tube.outputs["Mesh"], join.inputs["Geometry"])
    links.new(realize.outputs["Geometry"], join.inputs["Geometry"])
    links.new(join.outputs["Geometry"], smooth.inputs["Geometry"])
    links.new(smooth.outputs["Geometry"], target.inputs["Geometry"])
    modifier = obj.modifiers.new("BioADK representation", "NODES")
    modifier.node_group = group


def build(output, manifest):
    prepared = prepared_data(manifest)
    scale = manifest.get("scale")
    fps = manifest.get("fps")
    render = manifest.get("render", {})
    if scale != 0.1 or type(fps) is not int or fps < 1:
        raise ValueError("build requires 0.1 scene units per angstrom and a positive integer fps")
    if any(type(render.get(key)) is not int or not 1 <= render[key] <= 4096 for key in ("width", "height")):
        raise ValueError("invalid render dimensions")
    destination = output / "scene.blend"
    if destination.exists():
        raise ValueError("scene already exists; choose a new output directory to preserve edits")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    residues, frames = prepared["residues"], prepared["coordinates"]
    edges = [(i, i + 1) for i in range(len(residues) - 1)
             if residues[i + 1]["residue"] == residues[i]["residue"] + 1
             and not (residues[i]["insertion_code"] or residues[i + 1]["insertion_code"])]
    mesh = bpy.data.meshes.new("BioADK_CA_coordinates")
    mesh.from_pydata([[scale * x for x in xyz] for xyz in frames[0]], edges, [])
    mesh.update()
    obj = bpy.data.objects.new("BioADK_CA", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.color = (0.12, 0.65, 0.8, 1.0)
    obj["bioadk_evidence"] = prepared["evidence"]
    obj["source_sha256"] = prepared["source_sha256"]
    obj["prepared_sha256"] = manifest["prepared_sha256"]
    obj["scene_units_per_angstrom"] = scale
    basis = obj.shape_key_add(name="model_1")
    for index, frame in enumerate(frames[1:], 2):
        key = obj.shape_key_add(name=f"model_{index}")
        for point, xyz in zip(key.data, frame):
            point.co = [scale * x for x in xyz]
    keys = obj.data.shape_keys
    keys.use_relative = False
    for index, key in enumerate(keys.key_blocks, 1):
        key.interpolation = "KEY_LINEAR"
        keys.eval_time = key.frame
        keys.keyframe_insert(data_path="eval_time", frame=index)
    geometry_nodes(obj)
    coords = [Vector([scale * x for x in p]) for frame in frames for p in frame]
    center = sum(coords, Vector()) / len(coords)
    radius = max((p - center).length for p in coords)
    bpy.ops.object.camera_add(location=center + Vector((0, -4 * radius, 1.1 * radius)))
    camera = bpy.context.object
    camera.name = "BioADK_camera"
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    view_rotation = camera.rotation_euler.to_quaternion().inverted()
    projected = [view_rotation @ (point - center) for point in coords]
    xmin, xmax = min(p.x for p in projected), max(p.x for p in projected)
    ymin, ymax = min(p.y for p in projected), max(p.y for p in projected)
    # Fit the projected bounds, including the C-alpha sphere radius, to the
    # actual image aspect ratio. Centering in camera coordinates avoids clipping.
    camera.location += camera.rotation_euler.to_quaternion() @ Vector(((xmin + xmax) / 2,
                                                                      (ymin + ymax) / 2, 0))
    camera.data.ortho_scale = max((xmax - xmin + 0.26) / .86,
                                  (ymax - ymin + 0.26) * render["width"] / render["height"] / .65, 0.5)
    scene = bpy.context.scene
    scene.camera = camera
    scene.frame_start, scene.frame_end, scene.render.fps = 1, len(frames), fps
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "OBJECT"
    scene.display.shading.show_shadows = True
    scene.render.resolution_x, scene.render.resolution_y = render["width"], render["height"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.world.color = (0.025, 0.035, 0.05)
    scene.view_settings.view_transform = "Standard"
    scene.frame_set(1)
    rotation = camera.rotation_euler.to_quaternion()
    right, up, forward = rotation @ Vector((1,0,0)), rotation @ Vector((0,1,0)), rotation @ Vector((0,0,1))
    width = camera.data.ortho_scale
    height = width * render["height"] / render["width"]
    overlay = camera.location - forward * max(.5, radius*.45)
    for i,(body,x,y,size,color) in enumerate((
        ("Chignolin | folding",.055,.92,.05,(.93,.96,1)),
        ("Deposited simulation · 0–11.9 ns",.055,.855,.027,(.70,.82,.90)),
        ("C-alpha trace · inserted poses modeled",.055,.065,.022,(.91,.72,.40)))):
        bpy.ops.object.text_add(location=overlay+right*((x-.5)*width)+up*((y-.5)*height))
        label = bpy.context.object
        label.name = f"BioADK_folding_label_{i}"
        label.data.body, label.data.size = body, size*width
        label.rotation_euler = camera.rotation_euler
        label.color = (*color,1)
        label.data.materials.append(_surface_material(color,emission=True))
    bpy.ops.wm.save_as_mainfile(filepath=str(destination))
    return ["scene.blend"]


def inspect(output, manifest):
    prepared = prepared_data(manifest)
    scene_file = Path(manifest["scene_path"])
    if not scene_file.is_absolute() or not scene_file.is_file() or sha256_file(scene_file) != manifest["scene_sha256"]:
        raise ValueError("scene is missing or hash mismatched")
    frames, tolerance = manifest.get("frames"), manifest.get("tolerance_scene_units")
    if not isinstance(frames, list) or not frames or any(type(f) is not int or f < 1 or f > len(prepared["coordinates"]) for f in frames):
        raise ValueError("invalid inspection frames")
    if not isinstance(tolerance, (float, int)) or not 0 < tolerance <= 0.01:
        raise ValueError("invalid coordinate tolerance")
    bpy.ops.wm.open_mainfile(filepath=str(scene_file))
    scene = bpy.context.scene
    obj = bpy.data.objects.get("BioADK_CA")
    if obj is None or scene.camera is None or obj.get("prepared_sha256") != manifest["prepared_sha256"]:
        raise ValueError("scene lacks camera, coordinate object, or matching prepared identity")
    modifier = obj.modifiers.get("BioADK representation")
    if modifier is None:
        raise ValueError("scene lacks representation")
    modifier.show_viewport = False
    errors = []
    for frame in frames:
        scene.frame_set(frame)
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            expected = prepared["coordinates"][frame - 1]
            if len(mesh.vertices) != len(expected):
                raise ValueError("evaluated coordinate count changed")
            if obj.get("scene_units_per_angstrom") != 0.1:
                raise ValueError("scene coordinate scale differs from the declared build convention")
            errors.extend(((evaluated.matrix_world @ vertex.co) - Vector([0.1 * x for x in xyz])).length
                          for vertex, xyz in zip(mesh.vertices, expected))
        finally:
            evaluated.to_mesh_clear()
    maximum = max(errors, default=0.0)
    external = [f"library:{item.filepath}" for item in bpy.data.libraries]
    external += [f"image:{item.filepath}" for item in bpy.data.images
                 if item.source == "FILE" and item.filepath and not item.packed_file]
    external += [f"sound:{item.filepath}" for item in bpy.data.sounds
                 if item.filepath and not item.packed_file]
    external += [f"movieclip:{item.filepath}" for item in bpy.data.movieclips if item.filepath]
    external += [f"cache:{item.filepath}" for item in bpy.data.cache_files if item.filepath]
    external += [f"font:{item.filepath}" for item in bpy.data.fonts
                 if item.filepath and item.filepath != "<builtin>" and not item.packed_file]
    if scene.camera.data.type != "ORTHO":
        raise ValueError("camera framing inspection currently requires an orthographic camera")
    spheres = [node for node in modifier.node_group.nodes if node.bl_idname == "GeometryNodeMeshIcoSphere"]
    if len(spheres) != 1:
        raise ValueError("cannot determine representation radius for camera inspection")
    sphere_radius = spheres[0].inputs["Radius"].default_value
    camera = scene.camera
    camera_rotation = camera.matrix_world.to_quaternion()
    right = camera_rotation @ Vector((sphere_radius, 0, 0))
    up = camera_rotation @ Vector((0, sphere_radius, 0))
    margins = []
    for frame in prepared["coordinates"]:
        for xyz in frame:
            position = Vector([0.1 * x for x in xyz])
            uv = world_to_camera_view(scene, camera, position)
            dx = abs(world_to_camera_view(scene, camera, position + right).x - uv.x)
            dy = abs(world_to_camera_view(scene, camera, position + up).y - uv.y)
            margins.extend([uv.x - dx, 1 - uv.x - dx, uv.y - dy, 1 - uv.y - dy])
    minimum_margin = min(margins)
    report = {"schema_version": 1, "passed": maximum <= tolerance and not external and minimum_margin >= 0.03,
              "sampled_frames": frames, "max_coordinate_error_scene_units": maximum,
              "tolerance_scene_units": tolerance, "scene_sha256": manifest["scene_sha256"],
              "prepared_sha256": manifest["prepared_sha256"], "camera": scene.camera.name,
              "residue_count": len(prepared["residues"]), "external_dependencies": sorted(external),
              "dependency_scope": "linked libraries, images, sounds, movie clips, cache files and fonts",
              "camera_framing": {"minimum_margin_fraction": minimum_margin, "threshold": 0.03,
                                 "representation_radius_scene_units": sphere_radius}}
    write_json(output / "inspection.json", report)
    if not report["passed"]:
        raise ValueError("scene coordinate or external-dependency check failed")
    return ["inspection.json"]


def _finite_points(points, *, name):
    if not isinstance(points, list) or not points:
        raise ValueError(f"{name} must be a nonempty coordinate array")
    result = []
    for point in points:
        if (not isinstance(point, (list, tuple)) or len(point) != 3
                or any(not isinstance(value, (int, float)) or not math.isfinite(value) for value in point)):
            raise ValueError(f"{name} contains a non-finite 3D coordinate")
        result.append([float(value) for value in point])
    return result


def _surface_material(color, emission=False):
    key = "BioADK_" + ("label_" if emission else "surface_") + "_".join(f"{float(c):.3f}" for c in color[:3])
    material = bpy.data.materials.get(key)
    if material:
        return material
    material = bpy.data.materials.new(key)
    material.diffuse_color = (*color[:3], 1)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    if emission:
        nodes.clear()
        shader, output = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
        shader.inputs["Color"].default_value = (*color[:3], 1)
        shader.inputs["Strength"].default_value = 1.4
        links.new(shader.outputs[0], output.inputs["Surface"])
    else:
        shader = nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color[:3], 1)
        shader.inputs["Roughness"].default_value = .38
        shader.inputs["Metallic"].default_value = .05
    return material


def _trace_node_group(obj, radius):
    group = bpy.data.node_groups.new("BioADK_review_trace", "GeometryNodeTree")
    group.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    group.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nodes, links = group.nodes, group.links
    source, target = nodes.new("NodeGroupInput"), nodes.new("NodeGroupOutput")
    to_curve = nodes.new("GeometryNodeMeshToCurve")
    circle = nodes.new("GeometryNodeCurvePrimitiveCircle")
    circle.inputs["Radius"].default_value = radius
    circle.inputs["Resolution"].default_value = 8
    tube = nodes.new("GeometryNodeCurveToMesh")
    smooth = nodes.new("GeometryNodeSetShadeSmooth")
    links.new(source.outputs["Geometry"], to_curve.inputs["Mesh"])
    links.new(to_curve.outputs["Curve"], tube.inputs["Curve"])
    links.new(circle.outputs["Curve"], tube.inputs["Profile Curve"])
    material = nodes.new("GeometryNodeSetMaterial")
    material.inputs["Material"].default_value = _surface_material(obj.color[:3])
    links.new(tube.outputs["Mesh"], smooth.inputs["Geometry"])
    links.new(smooth.outputs["Geometry"], material.inputs["Geometry"])
    links.new(material.outputs["Geometry"], target.inputs["Geometry"])
    modifier = obj.modifiers.new("BioADK backbone trace", "NODES")
    modifier.node_group = group


def _new_trace_mesh(name, coordinates, edges, *, color, radius, metadata):
    mesh = bpy.data.meshes.new(name + "_trace")
    mesh.from_pydata(coordinates, edges, [])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.color = (*color[:3], 1.0)
    obj["bioadk_evidence"] = metadata.get("evidence", "source structure")
    for key in ("source_id", "label_asym_id", "author_asym_id", "entity", "role", "source_sha256"):
        if key in metadata:
            obj["bioadk_" + key] = str(metadata[key])
    _trace_node_group(obj, radius)
    return obj


def _add_scene_primitive(spec, *, scale, collection):
    kind, name = spec.get("kind"), spec.get("id")
    color = spec.get("color", [0.8, 0.8, 0.8])
    if not isinstance(name, str) or not name:
        raise ValueError("context primitive requires a stable ID")
    if kind == "sphere":
        point = _finite_points([spec.get("position_angstrom")], name=name)[0]
        radius = spec.get("radius_angstrom")
        if not isinstance(radius, (int, float)) or not math.isfinite(radius) or radius <= 0:
            raise ValueError("sphere radius must be positive and finite")
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=float(radius) * scale,
            location=tuple(value * scale for value in point))
        obj = bpy.context.object
        obj.name = name
        obj.color = (*color[:3], 1.0)
        obj["bioadk_role"] = str(spec.get("role", "context"))
    elif kind == "box":
        center = _finite_points([spec.get("center_angstrom")], name=name)[0]
        dimensions = _finite_points([spec.get("dimensions_angstrom")], name=name)[0]
        if any(value <= 0 for value in dimensions):
            raise ValueError("box dimensions must be positive")
        bpy.ops.mesh.primitive_cube_add(size=1, location=tuple(value * scale for value in center))
        obj = bpy.context.object
        obj.name = name
        obj.dimensions = tuple(value * scale for value in dimensions)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        obj.color = (*color[:3], 1.0)
        obj["bioadk_role"] = str(spec.get("role", "context"))
    elif kind == "polyline":
        points = _finite_points(spec.get("coordinates_angstrom"), name=name)
        curve = bpy.data.curves.new(name + "_curve", "CURVE")
        curve.dimensions, curve.resolution_u = "3D", 1
        curve.bevel_depth = float(spec.get("radius_angstrom", 1.0)) * scale
        curve.bevel_resolution = 2
        spline = curve.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for item, point in zip(spline.points, points):
            item.co = (*[value * scale for value in point], 1.0)
        obj = bpy.data.objects.new(name, curve)
        bpy.context.scene.collection.objects.link(obj)
        obj.color = (*color[:3], 1.0)
        obj["bioadk_role"] = str(spec.get("role", "context"))
    else:
        raise ValueError(f"unsupported context primitive kind: {kind}")
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)
    if obj.data and hasattr(obj.data, "materials"):
        obj.data.materials.append(_surface_material(color))
    return obj


def _import_scene_assets(references, spec_path, scale, collection):
    """Import verified local meshes once and instance their placements."""
    from bioadk.importers import load_import_manifest
    bounds, count = [], 0
    for reference in references:
        if not isinstance(reference,dict) or set(reference) != {"path","sha256"}:
            raise ValueError("import references require path and SHA-256")
        path = (Path(spec_path).parent/reference["path"]).resolve()
        manifest = load_import_manifest(path,reference["sha256"])
        templates = {}
        for asset_id, asset in manifest["assets"].items():
            before = set(bpy.data.objects)
            if asset["format"] == "glb":
                bpy.ops.import_scene.gltf(filepath=asset["path"])
            else:
                bpy.ops.wm.stl_import(filepath=asset["path"])
            bpy.context.view_layer.update()
            objects = list(set(bpy.data.objects)-before)
            corners = [obj.matrix_world @ Vector(corner) for obj in objects if obj.type == "MESH"
                       for corner in obj.bound_box]
            if not corners:
                raise ValueError("imported asset contains no mesh geometry")
            template = bpy.data.collections.new("BioADK_asset_"+asset_id)
            for obj in objects:
                for old in list(obj.users_collection):
                    old.objects.unlink(obj)
                template.objects.link(obj)
            templates[asset_id] = (template,corners,asset)
        for i, placement in enumerate(manifest["instances"]):
            template,corners,asset = templates[placement["asset_id"]]
            instance = bpy.data.objects.new(f"BioADK_import_{manifest['id']}_{i}",None)
            collection.objects.link(instance)
            instance.instance_type,instance.instance_collection = "COLLECTION",template
            instance.location = Vector(placement["position_angstrom"])*scale
            instance.rotation_mode = "QUATERNION"
            instance.rotation_quaternion = Quaternion(placement["rotation_wxyz"])
            unit = asset["angstrom_per_unit"]*scale
            instance.scale = (unit,unit,unit)
            instance["bioadk_source"] = json.dumps(manifest["source"],sort_keys=True)
            instance["bioadk_asset_sha256"] = asset["sha256"]
            bounds.extend([list(instance.location+instance.rotation_quaternion @ (p*unit)) for p in corners])
            count += 1
    if references:
        bpy.ops.file.pack_all()
    return bounds,count


def build_review_shot(output, manifest):
    """Build an editable source-trace scene from an explicit shot assembly."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from bioadk.motion import evaluate_controller, validate_controller

    spec = checked_json(manifest.get("scene_spec_path"), manifest.get("scene_spec_sha256"))
    required = {"schema_version", "id", "title", "subtitle", "frame_start", "frame_end", "fps",
                "angstrom_to_scene_units", "background", "camera_direction", "objects", "context",
                "controllers", "annotations", "sources", "claims", "display_note", "resolution", "camera_follow"}
    if set(spec) not in (required,required|{"imports"}) or spec.get("schema_version") != 1:
        raise ValueError("review shot scene specification has missing fields or an unsupported version")
    if (not isinstance(spec["id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,63}", spec["id"])
            or type(spec["frame_start"]) is not int or type(spec["frame_end"]) is not int
            or type(spec["fps"]) is not int or spec["frame_start"] < 1
            or spec["frame_end"] < spec["frame_start"] or spec["fps"] <= 0):
        raise ValueError("invalid review shot ID or frame range")
    scale = spec["angstrom_to_scene_units"]
    if not isinstance(scale, (int, float)) or not math.isfinite(scale) or not 0 < scale <= 1:
        raise ValueError("angstrom_to_scene_units must be a finite value in (0,1]")
    if (not isinstance(spec["objects"], list) or (not spec["objects"] and not spec.get("imports"))
            or not isinstance(spec["controllers"], dict)):
        raise ValueError("review shot requires molecular objects and a controller map")
    controllers = {key: validate_controller(value) for key, value in spec["controllers"].items()}
    for name in bpy.data.objects.keys():
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    for group in list(bpy.data.node_groups):
        if group.users == 0:
            bpy.data.node_groups.remove(group)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.frame_start, scene.frame_end = spec["frame_start"], spec["frame_end"]
    scene.render.fps = spec["fps"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "OBJECT"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.curvature_ridge_factor = 1.15
    scene.display.shading.curvature_valley_factor = 0.9
    scene.display.render_aa = "8"
    scene.world.color = tuple(spec["background"][:3])
    scene.view_settings.view_transform = "Standard"

    molecular = bpy.data.collections.new("Molecular structures")
    context = bpy.data.collections.new("Biological context")
    labels = bpy.data.collections.new("Camera and annotations")
    scene.collection.children.link(molecular)
    scene.collection.children.link(context)
    scene.collection.children.link(labels)

    parent_map = {}
    renderable, all_points, moving_geometry = [], [], []

    def motion_parent(controller_id, component, pivot):
        if controller_id not in controllers or component not in controllers[controller_id]["cycle_displacement"]:
            raise ValueError("unknown motion controller or component")
        parent_key = (controller_id, component, tuple(pivot))
        parent = parent_map.get(parent_key)
        if parent is None:
            parent = bpy.data.objects.new(f"BIOADK_MOTION_{controller_id}_{component}_{len(parent_map)}", None)
            parent.empty_display_type, parent.empty_display_size = "PLAIN_AXES", 0.4
            parent.location = tuple(value * scale for value in pivot)
            scene.collection.objects.link(parent)
            parent["bioadk_controller_id"], parent["bioadk_component"] = controller_id, component
            parent_map[parent_key] = parent
        return parent
    name_ids = set()
    for item in spec["objects"]:
        expected = {"id", "source_id", "source_sha256", "label_asym_id", "author_asym_id",
                    "entity", "role", "color", "coordinates_angstrom", "segments", "radius_angstrom",
                    "states", "controller_id", "component", "pivot_angstrom", "evidence"}
        if not isinstance(item, dict) or set(item) != expected or item["id"] in name_ids:
            raise ValueError("molecular object has invalid fields or duplicate ID")
        name_ids.add(item["id"])
        coords = _finite_points(item["coordinates_angstrom"], name=item["id"])
        edges = []
        for segment in item["segments"]:
            if not isinstance(segment, list) or len(segment) < 2 or any(type(i) is not int or not 0 <= i < len(coords) for i in segment):
                raise ValueError(f"invalid backbone segment in {item['id']}")
            edges.extend((segment[i], segment[i + 1]) for i in range(len(segment) - 1))
        controller_id, component = item["controller_id"], item["component"]
        pivot = _finite_points([item["pivot_angstrom"]], name=item["id"])[0]
        if (controller_id is None) != (component is None):
            raise ValueError("controller_id and component must be both present or both null")
        parent = None
        if controller_id is not None:
            parent = motion_parent(controller_id, component, pivot)
            moving_geometry.append((controller_id, component, pivot, coords))
        local_coords = [[(point[k] - (pivot[k] if parent else 0.0)) * scale for k in range(3)] for point in coords]
        obj = _new_trace_mesh(item["id"], local_coords, edges, color=item["color"],
            radius=float(item["radius_angstrom"]) * scale,
            metadata={"evidence": item["evidence"], "source_id": item["source_id"],
                "source_sha256": item["source_sha256"], "label_asym_id": item["label_asym_id"],
                "author_asym_id": item["author_asym_id"], "entity": item["entity"], "role": item["role"]})
        for old in list(obj.users_collection):
            old.objects.unlink(obj)
        molecular.objects.link(obj)
        if parent:
            obj.parent = parent
            obj.location = (0.0, 0.0, 0.0)
            obj.rotation_euler = (0.0, 0.0, 0.0)
        obj["bioadk_label_asym_id"] = item["label_asym_id"]
        states = item["states"]
        if states:
            if len(states) < 2 or any(set(state) != {"frame", "coordinates_angstrom"} for state in states):
                raise ValueError(f"state mapping for {item['id']} needs at least two frame-indexed coordinate arrays")
            key_data = obj.shape_key_add(name="state_1")
            if len(key_data.data) != len(coords):
                raise ValueError("shape-key basis vertex count changed")
            for point, expected_point in zip(key_data.data, local_coords):
                point.co = expected_point
            for state in states[1:]:
                state_points = _finite_points(state["coordinates_angstrom"], name=item["id"] + " state")
                if len(state_points) != len(coords) or type(state["frame"]) is not int:
                    raise ValueError("mapped state coordinates must match the common residue mapping")
                key = obj.shape_key_add(name="state_" + str(len(obj.data.shape_keys.key_blocks)))
                for vertex, point in zip(key.data, state_points):
                    vertex.co = [(point[k] - (pivot[k] if parent else 0.0)) * scale for k in range(3)]
                all_points.extend([[value * scale for value in point] for point in state_points])
            shape_keys = obj.data.shape_keys
            shape_keys.use_relative = False
            # Absolute shape key times are spaced by Blender (normally 0, 10, ...).
            # Use those times so the animation reaches every mapped state.
            for key in shape_keys.key_blocks:
                key.interpolation = "KEY_LINEAR"
            frame_values = [key.frame for key in shape_keys.key_blocks]
            for frame, value in zip([state["frame"] for state in states], frame_values):
                if frame < spec["frame_start"] or frame > spec["frame_end"]:
                    raise ValueError("shape state frame falls outside the shot")
                shape_keys.eval_time = value
                shape_keys.keyframe_insert(data_path="eval_time", frame=frame)
            animation = shape_keys.animation_data
            if animation and animation.action:
                action = animation.action
                curves = (list(action.fcurves) if hasattr(action, "fcurves") else
                    [curve for layer in action.layers for strip in layer.strips
                     for bag in strip.channelbags for curve in bag.fcurves])
                for fcurve in curves:
                    for point in fcurve.keyframe_points:
                        point.interpolation = "LINEAR"
        for point in coords:
            all_points.append([value * scale for value in point])
        if parent:
            all_points.append([value * scale for value in pivot])
        renderable.append(obj)

    context_objects = []
    for item in spec["context"]:
        obj = _add_scene_primitive(item, scale=scale, collection=context)
        context_objects.append(obj)
        if item.get("controller_id") is not None:
            pivot = _finite_points([item.get("pivot_angstrom")], name=item["id"])[0]
            parent = motion_parent(item["controller_id"], item["component"], pivot)
            obj.parent = parent
            obj.location -= Vector(pivot) * scale
            moving_geometry.append((item["controller_id"], item["component"], pivot, [pivot]))
        if "position_angstrom" in item:
            all_points.append([value * scale for value in item["position_angstrom"]])
        if "center_angstrom" in item:
            all_points.append([value * scale for value in item["center_angstrom"]])
        if "coordinates_angstrom" in item:
            all_points.extend([[value * scale for value in point] for point in item["coordinates_angstrom"]])
    import_bounds, import_count = _import_scene_assets(spec.get("imports",[]),manifest["scene_spec_path"],scale,context)
    all_points.extend(import_bounds)

    controller_rows, phase_transitions = {}, {}
    for controller_id, controller in controllers.items():
        phase_transitions[controller_id] = []
        previous_phase = None
        for frame in range(controller["frame_start"], controller["frame_end"] + 1):
            evaluated = evaluate_controller(controller, frame)
            if evaluated["phase"] != previous_phase:
                phase_transitions[controller_id].append({"frame": frame, "phase": evaluated["phase"],
                    "contacts": {key: value["contact"] for key, value in evaluated["transforms"].items()}})
                previous_phase = evaluated["phase"]
            for (known_controller, component, pivot), parent in parent_map.items():
                if known_controller != controller_id:
                    continue
                transform = evaluated["transforms"][component]
                parent.location = tuple(float(pivot[i]) * scale
                    + float(transform["translation_angstrom"][i]) * scale for i in range(3))
                parent.rotation_euler = tuple(math.radians(float(value)) for value in transform["rotation_degrees"])
                parent.keyframe_insert(data_path="location", frame=frame)
                parent.keyframe_insert(data_path="rotation_euler", frame=frame)
        controller_rows[controller_id] = {"cycle_frames": controller["cycle_frames"],
            "cycles": controller["cycles"], "evidence": controller["evidence"],
            "reference_frame": controller["reference_frame"], "phase_transitions": phase_transitions[controller_id]}

    follow = spec["camera_follow"]
    if follow is None:
        for controller_id, component, pivot, coords in moving_geometry:
            ctrl = controllers[controller_id]
            sample = sorted({ctrl["frame_start"], ctrl["frame_end"], *range(ctrl["frame_start"],
                ctrl["frame_end"] + 1, max(1, (ctrl["frame_end"] - ctrl["frame_start"]) // 12))})
            for frame in sample:
                change = evaluate_controller(ctrl, frame)["transforms"][component]
                rot = Euler(tuple(math.radians(v) for v in change["rotation_degrees"])).to_matrix()
                target = Vector(pivot) + Vector(change["translation_angstrom"])
                all_points.extend([list((rot @ (Vector(p) - Vector(pivot)) + target) * scale) for p in coords])
    else:
        if not isinstance(follow, dict) or set(follow) != {"controller_id", "component", "bounds_angstrom"}:
            raise ValueError("camera follow requires a controller, component and bounds")
        ctrl = controllers[follow["controller_id"]]
        if follow["component"] not in ctrl["cycle_displacement"]:
            raise ValueError("unknown camera follow component")
        lo, hi = _finite_points(follow["bounds_angstrom"], name="camera bounds")
        if any(lo[i] >= hi[i] for i in range(3)):
            raise ValueError("camera bounds must have positive dimensions")
        all_points = [[(lo[i] if mask & (1 << i) else hi[i]) * scale for i in range(3)] for mask in range(8)]

    camera_direction = Vector(_finite_points([spec["camera_direction"]], name="camera_direction")[0])
    if camera_direction.length < 1e-6:
        raise ValueError("camera direction cannot be zero")
    camera_direction.normalize()
    if not all_points:
        raise ValueError("scene has no camera framing coordinates")
    vector_points = [Vector(point) for point in all_points]
    center = sum(vector_points, Vector()) / len(vector_points)
    radius = max((point - center).length for point in vector_points)
    distance = max(4.0, radius * 3.2)
    bpy.ops.object.camera_add(location=center + camera_direction * distance)
    camera = bpy.context.object
    camera.name = "BioADK_review_camera"
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.clip_start, camera.data.clip_end = 0.01, max(100.0, distance * 10)
    width, height = spec.get("resolution", [960, 540])
    if (not isinstance(width, int) or not isinstance(height, int)
            or width < 64 or height < 64 or width > 4096 or height > 4096):
        raise ValueError("resolution must contain dimensions from 64 to 4096")
    rotation = camera.rotation_euler.to_quaternion().inverted()
    projected = [rotation @ (point - center) for point in vector_points]
    xmin, xmax = min(point.x for point in projected), max(point.x for point in projected)
    ymin, ymax = min(point.y for point in projected), max(point.y for point in projected)
    camera.data.ortho_scale = max((xmax - xmin) / .90, (ymax - ymin) * width / height / .65, 1.0)
    camera.location += camera.rotation_euler.to_quaternion() @ Vector(((xmin + xmax) / 2,
        (ymin + ymax) / 2, 0.0))
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_percentage = 100
    scene.frame_set(spec["frame_start"])

    if follow is not None:
        base_location = camera.location.copy()
        for frame in range(ctrl["frame_start"], ctrl["frame_end"] + 1):
            change = evaluate_controller(ctrl, frame)["transforms"][follow["component"]]
            camera.location = base_location + Vector(change["translation_angstrom"]) * scale
            camera.keyframe_insert(data_path="location", frame=frame)
        scene.frame_set(spec["frame_start"])
    bpy.context.view_layer.update()

    # Lights follow the camera when it tracks a motor along a long filament.
    for light_name, offset, power, size, tint in (
        ("key", (0.8, -1.1, 1.6), 9, 1.1, (1.0,.90,.78)),
        ("fill", (-1.4, -.4, .5), 4, 1.3, (.65,.80,1.0)),
        ("rim", (.2, 1.5, 1.1), 12, 1.0, (.56,.78,1.0))):
        data = bpy.data.lights.new("BioADK_" + light_name, "AREA")
        data.energy, data.shape, data.size, data.color = power * distance**2, "DISK", size * radius, tint
        light = bpy.data.objects.new(data.name, data)
        labels.objects.link(light)
        light.location = center + Vector(offset) * radius
        light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()
        if follow is not None:
            light.parent = camera
            light.matrix_parent_inverse = camera.matrix_world.inverted()
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (*spec["background"][:3], 1)
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = .35

    camera_rot = camera.rotation_euler.to_quaternion()
    right, up, toward_camera = camera_rot @ Vector((1, 0, 0)), camera_rot @ Vector((0, 1, 0)), camera_rot @ Vector((0, 0, 1))
    ortho = camera.data.ortho_scale
    vertical = ortho * height / width
    overlay_origin = camera.location - toward_camera * max(0.5, distance * 0.15)
    overlay_specs = [{"text": spec["title"], "x": 0.055, "y": 0.92, "size": 0.050, "color": [0.93, 0.96, 1.0]},
        {"text": spec["subtitle"], "x": 0.055, "y": 0.855, "size": 0.027, "color": [0.70, 0.82, 0.90]},
        {"text": spec["display_note"], "x": 0.055, "y": 0.065, "size": 0.022, "color": [0.91, 0.72, 0.40]}]
    overlay_specs.extend(spec["annotations"])
    for index, label in enumerate(overlay_specs):
        if not isinstance(label, dict) or set(label) != {"text", "x", "y", "size", "color"}:
            raise ValueError("annotation requires text, normalized x/y, size and color")
        if not isinstance(label["text"], str) or not 0 <= label["x"] <= 1 or not 0 <= label["y"] <= 1:
            raise ValueError("annotation text and screen positions are invalid")
        bpy.ops.object.text_add(location=overlay_origin
            + right * ((label["x"] - 0.5) * ortho)
            + up * ((label["y"] - 0.5) * vertical))
        text_obj = bpy.context.object
        text_obj.name = f"BioADK_annotation_{index:02d}"
        text_obj.data.body = label["text"]
        text_obj.data.size = float(label["size"]) * ortho
        text_obj.rotation_euler = camera.rotation_euler
        text_obj.color = (*label["color"][:3], 1.0)
        text_obj.data.materials.append(_surface_material(label["color"], emission=True))
        for old in list(text_obj.users_collection):
            old.objects.unlink(text_obj)
        labels.objects.link(text_obj)
        if follow is not None:
            text_obj.parent = camera
            text_obj.matrix_parent_inverse = camera.matrix_world.inverted()

    destination = output / "scene.blend"
    if destination.exists():
        raise ValueError("scene file already exists; choose an empty output directory")
    bpy.ops.wm.save_as_mainfile(filepath=str(destination))
    inventory = {"schema_version": 1, "shot_id": spec["id"], "scene_spec_sha256": manifest["scene_spec_sha256"],
        "scene_sha256": sha256_file(destination), "frame_range": [spec["frame_start"], spec["frame_end"]],
        "fps": spec["fps"], "object_count": len(bpy.data.objects), "molecular_trace_count": len(renderable),
        "context_object_count": len(context_objects), "controller_count": len(controllers),
        "import_instance_count": import_count,
        "controllers": controller_rows, "source_count": len(spec["sources"]),
        "source_hashes": {source["id"]: source["sha256"] for source in spec["sources"]},
        "render_engine_at_build": scene.render.engine, "resolution": [width, height],
        "external_dependencies": []}
    write_json(output / "scene-inventory.json", inventory)
    write_json(output / "controller-evaluation.json", {"schema_version": 1,
        "controllers": {key: {"start": evaluate_controller(value, value["frame_start"]),
            "midpoint": evaluate_controller(value, (value["frame_start"] + value["frame_end"]) // 2),
            "end": evaluate_controller(value, value["frame_end"])} for key, value in controllers.items()},
        "phase_transitions": phase_transitions})
    return ["scene.blend", "scene-inventory.json", "controller-evaluation.json"]


def render(output, manifest, job_id):
    # The package contains only standard-library dependencies and is not installed into Blender.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from bioadk.rendering import validate_png, validate_exr, validate_profile, write_checkpoint
    from bioadk.resources import process_usage

    try:
        owner = json.loads((output / ".bioadk-render.lock").read_text(encoding="utf-8"))
        if owner.get("job_id") != job_id:
            raise ValueError("render lock belongs to a different job")
    except (OSError, ValueError, AttributeError) as exc:
        raise ValueError("render operation requires exclusive output ownership") from exc
    scene_file = Path(manifest["scene_path"])
    if not scene_file.is_absolute() or not scene_file.is_file() or sha256_file(scene_file) != manifest["scene_sha256"]:
        raise ValueError("render scene is missing or hash mismatched")
    profile, frames, identity = manifest["profile"], manifest["frames"], manifest["identity"]
    validate_profile(profile)
    if not isinstance(frames, list) or not frames or frames != sorted(set(frames)):
        raise ValueError("invalid frame list")
    bpy.ops.wm.open_mainfile(filepath=str(scene_file))
    scene = bpy.context.scene
    if any(type(f) is not int or f < scene.frame_start or f > scene.frame_end for f in frames):
        raise ValueError("render frame is outside the saved scene")
    try:
        scene.render.engine = profile["engine"]
    except TypeError:
        if profile["engine"] != "BLENDER_EEVEE_NEXT":
            raise
        scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = profile["width"], profile["height"]
    scene.render.resolution_percentage = 100
    scene.render.fps = profile["fps"]
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.use_file_extension = True
    if profile["engine"] == "BLENDER_WORKBENCH":
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "OBJECT"
        scene.display.render_aa = "8"
        scene.view_settings.view_transform = "Standard"
    else:
        scene.view_settings.view_transform = "AgX"
        if profile["engine"] == "BLENDER_EEVEE_NEXT":
            scene.eevee.taa_render_samples = profile["samples"]
        else:
            scene.cycles.samples = profile["samples"]
            scene.cycles.use_denoising = True
            scene.cycles.max_bounces = 4
            scene.cycles.device = "CPU"
            if profile["device"] == "OPTIX":
                prefs = bpy.context.preferences.addons["cycles"].preferences
                prefs.compute_device_type = "OPTIX"
                prefs.get_devices()
                devices = [d for d in prefs.devices if d.type == "OPTIX"]
                if not devices:
                    raise ValueError("OptiX requested but Blender found no OptiX devices")
                for device in prefs.devices:
                    device.use = device.type == "OPTIX"
                scene.cycles.device = "GPU"
    timings = []
    for frame in frames:
        scene.frame_set(frame)
        destination = output / f"frame_{frame:04d}.png"
        temporary = output / f"frame_{frame:04d}.{job_id}.partial.png"
        scene.render.filepath = str(temporary)
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        elapsed = time.monotonic() - started
        validate_png(temporary, width=profile["width"], height=profile["height"])
        os.replace(temporary, destination)
        if profile.get("master_exr"):
            master = destination.with_suffix(".exr")
            partial = master.with_name(master.stem + "." + job_id + ".partial.exr")
            settings = scene.render.image_settings
            settings.file_format = "OPEN_EXR"
            settings.color_mode = "RGBA"
            settings.color_depth = "16"
            bpy.data.images["Render Result"].save_render(str(partial), scene=scene)
            validate_exr(partial)
            os.replace(partial, master)
            settings.file_format = "PNG"
            settings.color_mode = "RGB"
            settings.color_depth = "8"
        write_checkpoint(destination, frame_number=frame, identity=identity,
                         width=profile["width"], height=profile["height"],
                         master_exr=profile.get("master_exr",False))
        timings.append({"frame": frame, "seconds": elapsed})
        print(f"BIOADK_FRAME_COMPLETE {frame}", flush=True)
    report_name = f"{job_id}.json"
    report = {"schema_version": 1, "identity": identity, "scene_sha256": manifest["scene_sha256"],
              "profile": profile, "actual_engine": scene.render.engine, "view_transform": scene.view_settings.view_transform,
              "lighting": scene.display.shading.light if profile["engine"] == "BLENDER_WORKBENCH" else "scene lights",
              "color_mode": scene.display.shading.color_type if profile["engine"] == "BLENDER_WORKBENCH" else "materials",
              "device": profile.get("device","graphics backend; device not independently verified"),
              "frames": timings, "process_usage":process_usage(),
              "vram": "not measured per process"}
    write_json(output / report_name, report)
    return [report_name]


def main():
    request_path = Path(sys.argv[sys.argv.index("--") + 1])
    request = json.loads(request_path.read_text(encoding="utf-8"))
    output = Path(request["output_dir"])
    result_path = output / f"result-{request['job_id']}.json"
    result = {"schema_version": 1, "job_id": request["job_id"], "operation": request["operation"],
              "profile_id": request["profile_id"], "status": "failed", "runtime": runtime(),
              "warnings": [], "artifacts": []}
    try:
        if request["schema_version"] != 1:
            raise ValueError("unsupported worker protocol version")
        operation = request["operation"]
        if operation == "probe":
            names = probe(output)
        elif operation == "build":
            names = build(output, load_manifest(request))
        elif operation == "build_shot":
            names = build_review_shot(output, load_manifest(request))
        elif operation == "inspect":
            names = inspect(output, load_manifest(request))
        elif operation == "render":
            names = render(output, load_manifest(request), request["job_id"])
        else:
            raise ValueError(f"unsupported worker operation: {operation}")
        result["artifacts"] = [{"path": name, "sha256": sha256_file(output / name)} for name in names]
        result["status"] = "succeeded"
    except Exception as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()}
        write_json(result_path, result)
        raise
    write_json(result_path, result)


if __name__ == "__main__":
    main()
