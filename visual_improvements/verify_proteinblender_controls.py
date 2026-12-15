"""Measure controller isolation and boundary geometry on the saved ProteinBlender rig."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np

source,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=True)
bpy.ops.preferences.addon_enable(module="bl_ext.pass1local.proteinblender")
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
names=["AdK_domain_Controller","AdK_domain_two_Controller"]
controls=[bpy.data.objects[n] for n in names]
domains=[bpy.data.objects[n] for n in
         ("Residues 1-29_A_1_29","Residues 30-59_A_30_59","Residues 60-214_A_60_214")]
def world_vertices(obj):
    dg=bpy.context.evaluated_depsgraph_get()
    clouds=[]
    for inst in dg.object_instances:
        if not (inst.is_instance and inst.parent and inst.parent.name==obj.name
                and inst.object.type=="POINTCLOUD"):
            continue
        data=inst.object.data.attributes["position"].data
        coords=np.empty(len(data)*3,dtype=np.float32)
        data.foreach_get("vector",coords)
        matrix=np.array(inst.matrix_world)
        clouds.append(coords.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3])
    return np.concatenate(clouds) if clouds else np.empty((0,3))
def sample():
    bpy.context.view_layer.update()
    return [world_vertices(obj) for obj in domains]
def alpha_sites():
    dg=bpy.context.evaluated_depsgraph_get()
    sites={}
    domain_names={o.name for o in domains}
    for inst in dg.object_instances:
        if not (inst.is_instance and inst.parent and inst.parent.name in domain_names
                and inst.object.type=="POINTCLOUD"):
            continue
        attrs=inst.object.data.attributes
        if not all(name in attrs for name in ("res_id","is_alpha_carbon","position")):
            raise ValueError("Domain point cloud lacks residue or alpha-carbon attributes")
        n=len(attrs["position"].data)
        xyz=np.empty(n*3,np.float32);attrs["position"].data.foreach_get("vector",xyz)
        res=np.empty(n,np.int32);attrs["res_id"].data.foreach_get("value",res)
        ca=np.empty(n,np.bool_);attrs["is_alpha_carbon"].data.foreach_get("value",ca)
        mat=np.array(inst.matrix_world)
        world=xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
        for r,v in zip(res[ca],world[ca]):
            sites[int(r)]=v
    return sites
scene.frame_set(1)
baseline=sample()
assert all(len(q)>0 for q in baseline),[len(q) for q in baseline]
actions=[o.animation_data.action for o in controls]
initial=[o.rotation_euler.copy() for o in controls]
for o in controls:
    o.animation_data.action=None
def delta(a,b):
    assert a.shape==b.shape,(a.shape,b.shape)
    return float(np.max(np.linalg.norm(a-b,axis=1)))
tests={}
for i in range(2):
    for j,o in enumerate(controls):
        o.rotation_euler=initial[j]
    controls[i].rotation_euler.z += .2
    changed=sample()
    d=[delta(a,b) for a,b in zip(baseline,changed)]
    tests[names[i]]={"domain_max_displacements":d}
    assert d[i]>1e-4 and all(v<1e-6 for j,v in enumerate(d) if j!=i),d
for o,action in zip(controls,actions):
    o.animation_data.action=action
scene.frame_set(1)
controller_info=[{"name":o.name,"parent":o.parent.name if o.parent else None,
                  "pivot":list(o.matrix_world.translation),
                  "keyframe_range":list(o.animation_data.action.frame_range),
                  "constraints":[c.type for c in o.constraints]} for o in controls]
linker_samples=[]
for frame in range(1,25):
    scene.frame_set(frame)
    sites=alpha_sites()
    assert len(sites)==214,len(sites)
    linker_samples.append({"frame":frame,"CA_29_30":float(np.linalg.norm(sites[29]-sites[30])*100),
                           "CA_59_60":float(np.linalg.norm(sites[59]-sites[60])*100)})
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/"controller-replay.blend"))
poses=[]
for frame in (1,7,12,18,24):
    scene.frame_set(frame)
    q=sample()
    poses.append({"frame":frame,"domain_displacements":[delta(a,b) for a,b in zip(baseline,q)],
                  "pivots":[list(o.matrix_world.translation) for o in controls]})
bpy.ops.wm.open_mainfile(filepath=str(out/"controller-replay.blend"))
scene=bpy.context.scene
domains=[bpy.data.objects[n] for n in
         ("Residues 1-29_A_1_29","Residues 30-59_A_30_59","Residues 60-214_A_60_214")]
for item in poses:
    scene.frame_set(item["frame"])
    q=sample()
    actual=[delta(a,b) for a,b in zip(baseline,q)]
    assert np.allclose(actual,item["domain_displacements"],atol=1e-6,rtol=0),(actual,item)
report={"status":"passed","controllers":controller_info,"evaluated_vertex_counts":[len(q) for q in baseline],
        "isolation":tests,"reopened_poses":poses,"tolerance_blender_units":1e-6,
        "linker_CA_distances_A":linker_samples,
        "limits":"Domains 1-29 and 30-59 are rigid selections. C-alpha separations are a boundary diagnostic, not a covalent bond screen."}
(out/"control-check.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print("PROTEINBLENDER_CONTROLS",json.dumps(tests))
