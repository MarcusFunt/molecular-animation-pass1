"""Run inside Blender; accepts only the versioned local file protocol."""

import hashlib
import json
import math
import os
import platform
from pathlib import Path
import sys
import time
import traceback
import uuid

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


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
    points = nodes.new("GeometryNodeMeshToPoints")
    points.mode = "VERTICES"
    sphere = nodes.new("GeometryNodeMeshIcoSphere")
    sphere.inputs["Radius"].default_value = 0.13
    sphere.inputs["Subdivisions"].default_value = 1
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
    links.new(join.outputs["Geometry"], target.inputs["Geometry"])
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
    camera.data.ortho_scale = max(xmax - xmin + 0.26,
                                  (ymax - ymin + 0.26) * render["width"] / render["height"], 0.5) * 1.12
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


def render(output, manifest, job_id):
    # The package contains only standard-library dependencies and is not installed into Blender.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from bioadk.rendering import validate_png, write_checkpoint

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
    if (set(profile) != {"engine", "width", "height", "fps"} or profile["engine"] != "BLENDER_WORKBENCH"
            or any(type(profile[k]) is not int or profile[k] < 1 for k in ("width", "height", "fps"))
            or profile["width"] > 4096 or profile["height"] > 4096):
        raise ValueError("invalid render profile")
    if not isinstance(frames, list) or not frames or frames != sorted(set(frames)):
        raise ValueError("invalid frame list")
    bpy.ops.wm.open_mainfile(filepath=str(scene_file))
    scene = bpy.context.scene
    if any(type(f) is not int or f < scene.frame_start or f > scene.frame_end for f in frames):
        raise ValueError("render frame is outside the saved scene")
    scene.render.engine = profile["engine"]
    scene.render.resolution_x, scene.render.resolution_y = profile["width"], profile["height"]
    scene.render.resolution_percentage = 100
    scene.render.fps = profile["fps"]
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.use_file_extension = True
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "OBJECT"
    scene.display.render_aa = "8"
    scene.view_settings.view_transform = "Standard"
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
        write_checkpoint(destination, frame_number=frame, identity=identity,
                         width=profile["width"], height=profile["height"])
        timings.append({"frame": frame, "seconds": elapsed})
        print(f"BIOADK_FRAME_COMPLETE {frame}", flush=True)
    report_name = f"{job_id}.json"
    report = {"schema_version": 1, "identity": identity, "scene_sha256": manifest["scene_sha256"],
              "profile": profile, "actual_engine": scene.render.engine, "view_transform": scene.view_settings.view_transform,
              "lighting": scene.display.shading.light, "color_mode": scene.display.shading.color_type,
              "antialiasing": scene.display.render_aa, "device": "not independently verified",
              "frames": timings, "ram_vram": "not measured"}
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
