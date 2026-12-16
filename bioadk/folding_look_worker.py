"""Add a production look to the verified Chignolin coordinate scene."""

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
    manifest = json.loads(Path(sys.argv[sys.argv.index("--")+1]).read_text(encoding="utf-8"))
    if digest(manifest["source"]) != manifest["source_sha256"]:
        raise ValueError("folding scene hash mismatch")
    destination = Path(manifest["destination"])
    if destination.exists():
        raise ValueError("production scene already exists")
    bpy.ops.wm.open_mainfile(filepath=manifest["source"])
    scene = bpy.context.scene
    obj = bpy.data.objects["BioADK_CA"]
    group = obj.modifiers["BioADK representation"].node_group
    output = next(n for n in group.nodes if n.bl_idname=="NodeGroupOutput")
    link = output.inputs["Geometry"].links[0]
    original = link.from_socket
    group.links.remove(link)
    material = bpy.data.materials.new("BioADK folding backbone")
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (.08,.55,.72,1)
    shader.inputs["Roughness"].default_value = .35
    material.diffuse_color = (.08,.55,.72,1)
    assign = group.nodes.new("GeometryNodeSetMaterial")
    assign.inputs["Material"].default_value = material
    group.links.new(original,assign.inputs["Geometry"])
    group.links.new(assign.outputs["Geometry"],output.inputs["Geometry"])
    center = sum((obj.matrix_world @ v.co for v in obj.data.vertices),Vector())/len(obj.data.vertices)
    radius = max(scene.camera.data.ortho_scale/5,1.0)
    collection = bpy.data.collections.new("BioADK production lights")
    scene.collection.children.link(collection)
    for name,offset,power,color,size in (
        ("key",(1,-2,3),12,(1,.9,.78),2),
        ("fill",(-2,-1,1),6,(.62,.8,1),2.5),
        ("rim",(0,2,2),16,(.5,.75,1),1.8)):
        light = bpy.data.lights.new("Folding "+name,"AREA")
        light.shape,light.size,light.energy,light.color = "DISK",size*radius,power*radius**2*40,color
        item = bpy.data.objects.new(light.name,light)
        collection.objects.link(item)
        item.location = center+Vector(offset)*radius
        item.rotation_euler = (center-item.location).to_track_quat("-Z","Y").to_euler()
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (.012,.020,.035,1)
    background.inputs["Strength"].default_value = .35
    scene.view_settings.view_transform = "AgX"
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(destination))


if __name__=="__main__":
    main()
