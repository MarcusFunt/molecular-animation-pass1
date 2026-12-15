"""Verify evaluated camera transforms in a reopened Blender scene."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

scene_file, spec_file, report_file = map(Path, sys.argv[sys.argv.index("--") + 1:])
spec = json.loads(spec_file.read_text(encoding="utf-8"))
bpy.ops.wm.open_mainfile(filepath=str(scene_file))
scene = bpy.context.scene
camera = scene.camera
assert camera is not None, "No active camera"
center = Vector(spec["center"])
radius = float(spec["radius"])
count = int(spec["frames"])
position_tolerance = max(0.0001, radius * 2e-6)
angle_tolerance = 0.001
errors = []
positions = []
for frame in range(1, count + 1):
    scene.frame_set(frame)
    evaluated = camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
    matrix = evaluated.matrix_world
    theta = (frame - 1) / (count - 1) * float(spec["angle_radians"])
    expected = center + Vector((math.sin(theta)*radius*4,
                                -math.cos(theta)*radius*4, radius*1.1))
    actual = matrix.translation
    target_rotation = (center - actual).to_track_quat("-Z", "Y")
    position_error = (actual - expected).length
    angle_error = matrix.to_quaternion().rotation_difference(target_rotation).angle
    angle_error = min(angle_error, abs(2*math.pi-angle_error))
    errors.append({"frame": frame, "position_error": position_error,
                   "angle_error_radians": angle_error})
    positions.append(actual.copy())
report = {
    "scene": str(scene_file), "camera": camera.name, "frames": count,
    "position_tolerance": position_tolerance, "angle_tolerance_radians": angle_tolerance,
    "max_position_error": max(x["position_error"] for x in errors),
    "max_angle_error_radians": max(x["angle_error_radians"] for x in errors),
    "endpoint_separation": (positions[-1] - positions[0]).length,
    "samples": errors,
}
report["passed"] = (report["max_position_error"] <= position_tolerance
                    and report["max_angle_error_radians"] <= angle_tolerance
                    and report["endpoint_separation"] > radius)
report_file.parent.mkdir(parents=True, exist_ok=True)
report_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
print("ASSEMBLY_REPLAY", json.dumps({k:v for k,v in report.items() if k != "samples"}))
assert report["passed"], "Reopened camera does not follow the recorded orbit"
