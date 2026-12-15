import bpy,json,sys
from pathlib import Path
from collections import Counter

src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
bpy.ops.preferences.addon_enable(module="bl_ext.pass1local.proteinblender")
bpy.ops.wm.open_mainfile(filepath=str(src))
bpy.context.scene.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
counts=Counter()
examples={}
for inst in dg.object_instances:
    key=(inst.parent.name if inst.parent else "",inst.object.name,inst.object.type,str(inst.is_instance))
    counts[key]+=1
    examples.setdefault(key,list(inst.matrix_world.translation))
result=[{"parent":k[0],"object":k[1],"type":k[2],"instance":k[3],"count":n,
         "example_translation":examples[k]} for k,n in counts.items()]
out.write_text(json.dumps(result,indent=2),encoding="utf-8")
print("INSTANCE_GROUPS",len(result))
