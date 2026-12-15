"""Use Molecular Nodes to play and export the independently modeled F02 path."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

folder=Path(sys.argv[sys.argv.index("--")+1])
expected=np.load(folder/"expected-ca.npy",allow_pickle=False)*.1
bpy.ops.preferences.addon_enable(module="bl_ext.pass1local.molecularnodes")
from bl_ext.pass1local import molecularnodes as mn
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
mol=mn.Molecule.load(str(folder/"adk-ca.pdb"),str(folder/"adk-display.dcd"),name="AdK modeled path")
mol.add_style("spheres")
# Molecular Nodes maps Blender frame numbers directly to trajectory indices.
mol.offset=1
scene=bpy.context.scene
scene.frame_start=1
scene.frame_end=47
scene.render.fps=24
scene.render.engine="BLENDER_WORKBENCH"
scene.render.resolution_x=640
scene.render.resolution_y=360
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
def coords(frame):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    return np.array([v.co[:] for v in mol.object.data.vertices],dtype=float)
first=coords(1)
assert first.shape==(214,3),first.shape
offset=first-expected[0]
errors=[]
for frame in range(1,48):
    actual=coords(frame)
    errors.append(float(np.max(abs(actual-expected[frame-1]-offset))))
report={"frames":47,"sites":214,"max_coordinate_error_blender_units":max(errors),
        "first_offset_max":float(np.max(abs(offset))),"frame_errors":errors,
        "method":"Molecular Nodes trajectory playback of externally modeled coordinates"}
(folder/"mn-coordinate-check.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
assert max(errors)<2e-5,report
center=Vector((expected.min(axis=(0,1))+expected.max(axis=(0,1)))/2)
radius=float(np.linalg.norm(expected-np.array(center),axis=2).max())
bpy.ops.object.camera_add(location=center+Vector((0,-radius*5.5,radius*1.2)))
camera=bpy.context.object
camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.type="ORTHO"
camera.data.ortho_scale=radius*3
scene.camera=camera
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"f02-molecularnodes.blend"))
frames=folder/"frames"
frames.mkdir(exist_ok=True)
for frame in range(1,48):
    scene.frame_set(frame)
    scene.render.filepath=str(frames/f"frame_{frame:04d}.png")
    bpy.ops.render.render(write_still=True)
print("F02_MOLECULAR_NODES_EXPORTED",max(errors))
