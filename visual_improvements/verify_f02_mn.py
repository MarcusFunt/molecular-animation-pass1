"""Reopen the saved Molecular Nodes F02 scene and check trajectory playback."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np

folder=Path(sys.argv[sys.argv.index("--")+1])
expected=np.load(folder/"expected-ca.npy",allow_pickle=False)*.1
bpy.ops.preferences.addon_enable(module="bl_ext.pass1local.molecularnodes")
bpy.ops.wm.open_mainfile(filepath=str(folder/"f02-molecularnodes.blend"))
scene=bpy.context.scene
meshes=[o for o in scene.objects if o.type=="MESH" and "AdK modeled path" in o.name]
assert len(meshes)==1,[(o.name,o.type) for o in scene.objects]
obj=meshes[0]
errors=[]
for frame in range(1,48):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    actual=np.array([v.co[:] for v in obj.data.vertices])
    assert actual.shape==expected[frame-1].shape
    errors.append(float(np.max(abs(actual-expected[frame-1]))))
result={"object":obj.name,"frames":47,"max_error_blender_units":max(errors),
        "tolerance":2e-5,"frame_errors":errors,"passed":max(errors)<2e-5}
(folder/"reopen-check.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
print("F02_REOPEN",result["passed"],max(errors))
assert result["passed"]
