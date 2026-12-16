"""Reopen a BioADK review scene in Blender and check its saved motion."""

import hashlib
import json
import math
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bioadk.motion import evaluate_controller


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda:stream.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def main():
    manifest = json.loads(Path(sys.argv[sys.argv.index("--")+1]).read_text(encoding="utf-8"))
    for key in ("scene","spec"):
        if digest(manifest[key+"_path"]) != manifest[key+"_sha256"]:
            raise ValueError(key+" hash mismatch")
    spec = json.loads(Path(manifest["spec_path"]).read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=manifest["scene_path"])
    scene = bpy.context.scene
    issues, maximum, samples = [],0.,{spec["frame_start"],spec["frame_end"]}
    if scene.camera is None or scene.camera.data.type != "ORTHO":
        issues.append("missing orthographic camera")
    if (scene.frame_start,scene.frame_end,scene.render.fps) != (spec["frame_start"],spec["frame_end"],spec["fps"]):
        issues.append("frame range or rate differs")
    parents = [o for o in bpy.data.objects if "bioadk_controller_id" in o]
    for ctrl in spec["controllers"].values():
        for cycle in range(ctrl["cycles"]):
            first = ctrl["frame_start"]+cycle*ctrl["cycle_frames"]
            samples.update((first,first+ctrl["cycle_frames"]-1))
            for phase in ctrl["phases"]:
                samples.add(first+round(phase["start_fraction"]*(ctrl["cycle_frames"]-1)))
    scale = spec["angstrom_to_scene_units"]
    bases = {}
    scene.frame_set(spec["frame_start"])
    for obj in parents:
        cid,component = obj["bioadk_controller_id"],obj["bioadk_component"]
        ctrl = spec["controllers"][cid]
        t = evaluate_controller(ctrl,spec["frame_start"])["transforms"][component]["translation_angstrom"]
        bases[obj.name] = [obj.location[i]-t[i]*scale for i in range(3)]
    for frame in sorted(samples):
        scene.frame_set(frame)
        for obj in parents:
            cid,component = obj["bioadk_controller_id"],obj["bioadk_component"]
            change = evaluate_controller(spec["controllers"][cid],frame)["transforms"][component]
            loc = max(abs(obj.location[i]-(bases[obj.name][i]+change["translation_angstrom"][i]*scale))
                      for i in range(3))
            rot = max(abs(obj.rotation_euler[i]-math.radians(change["rotation_degrees"][i]))
                      for i in range(3))
            maximum = max(maximum,loc,rot)
    if maximum > .0001:
        issues.append("saved controller transforms differ from specification")
    external = [str(x.filepath) for x in bpy.data.libraries if x.filepath]
    external += [str(x.filepath) for x in bpy.data.images if x.filepath and not x.packed_file]
    external += [str(x.filepath) for x in bpy.data.fonts
                 if x.filepath and x.filepath != "<builtin>" and not x.packed_file]
    if external:
        issues.append("external dependencies remain")
    absent = [x["id"] for x in spec["objects"] if bpy.data.objects.get(x["id"]) is None]
    if absent:
        issues.append("missing molecular objects")
    shape_checks = []
    for item in spec["objects"]:
        if not item["states"]:
            continue
        obj = bpy.data.objects.get(item["id"])
        keys = obj.data.shape_keys if obj and obj.type == "MESH" else None
        if not keys or keys.use_relative or len(keys.key_blocks) != len(item["states"]):
            issues.append("missing or incompatible absolute shape keys: " + item["id"])
            continue
        pivot = item["pivot_angstrom"] if item["controller_id"] is not None else (0,0,0)
        for state,key in zip(item["states"],keys.key_blocks):
            scene.frame_set(state["frame"])
            time_error = abs(keys.eval_time-key.frame)
            coordinate_error = max((abs(vertex.co[i]-(point[i]-pivot[i])*scale)
                for vertex,point in zip(key.data,state["coordinates_angstrom"]) for i in range(3)),default=0)
            shape_checks.append({"object":item["id"],"frame":state["frame"],"key_time_error":time_error,
                                 "coordinate_error_scene_units":coordinate_error})
            if time_error > .0001 or coordinate_error > .0001:
                issues.append("saved shape state differs from specification: " + item["id"])
    report = {"schema_version":1,"passed":not issues,"shot_id":spec["id"],
        "scene_sha256":manifest["scene_sha256"],"scene_spec_sha256":manifest["spec_sha256"],
        "sampled_frames":sorted(samples),"motion_parent_count":len(parents),
        "maximum_transform_error":maximum,"missing_objects":absent,
        "shape_state_checks":shape_checks,
        "external_dependencies":external,"issues":issues,"blender_version":bpy.app.version_string}
    Path(manifest["output_path"]).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    if issues:
        raise ValueError("; ".join(issues))


if __name__ == "__main__":
    main()
