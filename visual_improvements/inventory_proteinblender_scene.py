import bpy,json,sys
from pathlib import Path

scene_path,out=map(Path,sys.argv[sys.argv.index("--")+1:])
bpy.ops.preferences.addon_enable(module="bl_ext.pass1local.proteinblender")
bpy.ops.wm.open_mainfile(filepath=str(scene_path))
s=bpy.context.scene
items=[]
for i in s.outliner_items:
    items.append({k:str(getattr(i,k,"")) for k in ("item_type","name","item_id","parent_id",
                                                  "controller_object_name","chain_id")})
objects=[]
for o in s.objects:
    objects.append({"name":o.name,"type":o.type,"parent":o.parent.name if o.parent else None,
                    "vertices":len(o.data.vertices) if o.type=="MESH" else None,
                    "modifiers":[(m.name,m.type) for m in o.modifiers],
                    "groups":[g.name for g in o.vertex_groups],
                    "location":list(o.matrix_world.translation),
                    "animated":bool(o.animation_data)})
out.write_text(json.dumps({"items":items,"objects":objects},indent=2),encoding="utf-8")
print("INVENTORY",len(items),len(objects))
