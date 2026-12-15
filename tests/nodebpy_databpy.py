from pathlib import Path
import bpy,numpy as np,json
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
import databpy as db
from nodebpy import geometry as g
coords=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]],dtype=np.float32)
obj=db.create_bob(coords,name='Pass1Data')
updated=coords+np.array([.25,.5,.75],dtype=np.float32)
obj.position=updated
assert np.max(np.abs(np.asarray(obj.position)-updated))<1e-6
obj.store_named_attribute(np.array([1,2,3],dtype=np.int32),'ids')
ids=np.asarray(obj.named_attribute('ids'))
assert ids.tolist()==[1,2,3]
with g.tree('Pass1NodeTree') as tree:
 g.Cube() >> tree.outputs.geometry('Geometry')
ng=bpy.data.node_groups['Pass1NodeTree']
assert len(ng.nodes)>0 and len(ng.links)>0
ng.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).resolve().parents[1] / 'tests/nodebpy_databpy.blend'))
print('PASS',json.dumps({'ids':ids.tolist(),'nodes':len(ng.nodes),'links':len(ng.links)}))

