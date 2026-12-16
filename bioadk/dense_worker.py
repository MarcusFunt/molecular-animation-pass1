"""Blender worker for the illustrative mitochondrial density benchmark."""

import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda:stream.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def main():
    m = json.loads(Path(sys.argv[sys.argv.index("--")+1]).read_text(encoding="utf-8"))
    if digest(m["scene"]) != m["scene_sha256"]:
        raise ValueError("input scene hash mismatch")
    output = Path(m["output"])
    if output.exists():
        raise ValueError("dense scene already exists")
    bpy.ops.wm.open_mainfile(filepath=m["scene"])
    scene = bpy.context.scene
    names = ("complex_i","complex_iii","complex_iv","atp_synthase")
    templates = [bpy.data.objects[name] for name in names]
    context = [obj for obj in bpy.data.objects if obj.get("bioadk_role") == "schematic membrane"]
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ Vector(p) for obj in templates for p in obj.bound_box]
    lo = Vector(tuple(min(p[i] for p in corners) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in corners) for i in range(3)))
    dx,dy = hi.x-lo.x+5,hi.y-lo.y+5
    offsets = [(x*dx,y*dy,0) for y in (0,1) for x in (-1,0,1)]
    collection = bpy.data.collections.new("Illustrative repeated context")
    scene.collection.children.link(collection)
    for offset in offsets:
        if offset == (0,0,0):
            continue
        for obj in templates+context:
            copy = obj.copy()
            copy.name = "Dense_"+obj.name
            collection.objects.link(copy)
            copy.location += Vector(offset)
    for obj in bpy.data.objects:
        if obj.name.startswith("BioADK_annotation_") or obj.get("bioadk_role") == "illustrative marker":
            obj.hide_render = True
    camera = scene.camera
    rotation = camera.rotation_euler.to_quaternion()
    direction = rotation @ Vector((0,0,1))
    center = (lo+hi)/2+Vector((0,dy/2,0))
    distance = max(dx,dy)*5
    camera.location = center+direction*distance
    camera.data.clip_end = distance*5
    points = [p+Vector(offset) for offset in offsets for p in corners]
    inverse = rotation.inverted()
    projected = [inverse @ (p-center) for p in points]
    w,h = scene.render.resolution_x,scene.render.resolution_y
    camera.data.ortho_scale = max(max(p.x for p in projected)-min(p.x for p in projected),
        (max(p.y for p in projected)-min(p.y for p in projected))*w/h)*1.12
    camera.location += rotation @ Vector(((max(p.x for p in projected)+min(p.x for p in projected))/2,
                                         (max(p.y for p in projected)+min(p.y for p in projected))/2,0))
    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            obj.location = center+(obj.location-(lo+hi)/2)*3
            obj.data.energy *= 9
            obj.data.size *= 3
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    report = {"schema_version":1,"scene_sha256":digest(output),"source_scene_sha256":m["scene_sha256"],
        "copies":len(offsets),"offsets_scene_units":offsets,"shared_mesh_templates":list(names),
        "note":"Illustrative grid of repeated assemblies; density and placement are not experimentally measured."}
    Path(m["report"]).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    main()
