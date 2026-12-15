"""Verify an isolated Molecular Nodes installation in Blender background mode."""
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector

pdb, destination = map(Path, sys.argv[sys.argv.index("--")+1:])
destination.mkdir(parents=True,exist_ok=True)
bpy.ops.preferences.addon_enable(module="bl_ext.pass1local.molecularnodes")
from bl_ext.pass1local import molecularnodes as mn
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
mol=mn.Molecule.load(str(pdb),name="reproduction ubiquitin")
mol.add_style("cartoon")
assert mol.object and mol.object.data
scene=bpy.context.scene
bpy.ops.object.camera_add(location=(12,-12,10))
cam=bpy.context.object
cam.rotation_euler=(-cam.location).to_track_quat("-Z","Y").to_euler()
scene.camera=cam
scene.render.engine="BLENDER_WORKBENCH"
scene.render.resolution_x=640
scene.render.resolution_y=360
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.filepath=str(destination/"ubiquitin.png")
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(destination/"ubiquitin.blend"))
bpy.ops.render.render(write_still=True)
report={"blender":bpy.app.version_string,"python":sys.version,
        "extension_file":mn.__file__,"config":bpy.utils.user_resource("CONFIG"),
        "object":mol.object.name,"render":scene.render.engine}
(destination/"profile-verification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print("MOLECULAR_NODES_PROFILE_VERIFIED",json.dumps(report))
