"""Extract evaluated ProteinBlender domain point clouds at integer and half frames."""
import bpy
import json
import sys
import numpy as np
from pathlib import Path

src, out = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=src)
scene = bpy.context.scene
domains = {"Residues 1-29_A_1_29", "Residues 30-59_A_30_59", "Residues 60-214_A_60_214"}
controllers = [bpy.data.objects[n] for n in ("AdK_domain_Controller", "AdK_domain_two_Controller")]

def alpha_sites():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    sites = {}
    for inst in dg.object_instances:
        if not (inst.is_instance and inst.parent and inst.parent.name in domains
                and inst.object.type == "POINTCLOUD"):
            continue
        attrs = inst.object.data.attributes
        if not all(name in attrs for name in ("res_id", "is_alpha_carbon", "position")):
            raise ValueError("Domain point cloud lacks required attributes")
        n = len(attrs["position"].data)
        xyz = np.empty(n * 3, np.float32)
        attrs["position"].data.foreach_get("vector", xyz)
        res = np.empty(n, np.int32)
        attrs["res_id"].data.foreach_get("value", res)
        ca = np.empty(n, np.bool_)
        attrs["is_alpha_carbon"].data.foreach_get("value", ca)
        matrix = np.array(inst.matrix_world)
        world = xyz.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
        for residue, position in zip(res[ca], world[ca]):
            if int(residue) in sites:
                raise ValueError(f"Duplicate residue {residue}")
            sites[int(residue)] = position * 100
    assert len(sites) == 214, len(sites)
    return sites

scene.frame_set(1)
initial = alpha_sites()
ids = sorted(initial)
pivots = [list(o.matrix_world.translation * 100) for o in controllers]
frames = []
for f in range(47):
    t = f / 2
    scene.frame_set(1 + int(t), subframe=t - int(t))
    sites = alpha_sites()
    assert sorted(sites) == ids
    frames.append([sites[r].tolist() for r in ids])
assert np.isfinite(frames).all()
report = {
    "xyz": frames, "residue": ids,
    "groups": [2 if r <= 29 else 1 if r <= 59 else 0 for r in ids],
    "pivots": pivots,
    "classification": "Evaluated ProteinBlender domain point clouds, sampled at integer and half frames. Rigid selections with unconstrained linkers.",
    "units": "Angstrom-equivalent display coordinates, source Blender units multiplied by 100",
    "source_frame_map": [1 + f / 2 for f in range(47)]
}
Path(out).write_text(json.dumps(report, separators=(",", ":"), allow_nan=False), encoding="utf-8")
print("PASS evaluated ProteinBlender point clouds", len(frames), len(ids))
