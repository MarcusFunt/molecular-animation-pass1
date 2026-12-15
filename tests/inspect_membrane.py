import bpy,json,numpy as np
from pathlib import Path
P=Path(__file__).resolve().parents[1]
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
bpy.ops.wm.open_mainfile(filepath=str(P/'tests/gala_membrane.blend'))
dg=bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
 if o.type=='MESH' and ('1C3W' in o.name or o.name in ('Membrane','Lipid')):
  print('OBJECT',o.name,'loc',list(o.location),'scale',list(o.scale),'dim',list(o.dimensions),'props',dict(o.items()),'matrix',str(o.matrix_world))
  if len(o.data.vertices):
   c=np.array([list(v.co) for v in o.data.vertices]);print('local bbox',c.min(0),c.max(0))
inst=[list(i.matrix_world.translation) for i in dg.object_instances if i.is_instance and i.parent and i.parent.original.name=='Membrane']
if inst:
 a=np.array(inst);print('MEMBRANE INSTANCES',len(a),a.min(0),a.max(0),a.mean(0))
