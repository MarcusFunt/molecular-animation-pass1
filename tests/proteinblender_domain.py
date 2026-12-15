from pathlib import Path
import bpy,sys,json
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.proteinblender')
p=str(Path(__file__).resolve().parents[1])
result=bpy.ops.molecule.import_local('EXEC_DEFAULT',filepath=p+r'\assets\4AKE.cif',identifier_override='AdK',style_override='spheres')
print('IMPORT',result)
assert result=={'FINISHED'}
manager=sys.modules['bl_ext.pass1local.proteinblender.utils.scene_manager']
manager.build_outliner_hierarchy(bpy.context)
scene=bpy.context.scene
rows=[i for i in scene.outliner_items if i.item_type=='CHAIN']
print('CHAINS',[(x.item_id,x.name,x.chain_id) for x in rows])
assert rows
scene.selected_molecule_id=rows[0].parent_id
target=rows[0]
for item in scene.outliner_items:item.is_selected=item.item_id==target.item_id
result=bpy.ops.proteinblender.split_domain_popup('EXEC_DEFAULT',item_id=target.item_id,item_type=target.item_type,split_start=30,split_end=59)
print('SPLIT',result)
assert result=={'FINISHED'}
manager.build_outliner_hierarchy(bpy.context)
domains=[i for i in scene.outliner_items if i.item_type=='DOMAIN']
print('DOMAINS',[(x.item_id,x.name) for x in domains])
assert domains
for item in scene.outliner_items:item.is_selected=item.item_id==domains[0].item_id
res=bpy.ops.proteinblender.create_puppet('EXEC_DEFAULT',puppet_name='AdK_domain')
print('PUPPET',res); assert res=={'FINISHED'}
puppet=next(i for i in scene.outliner_items if i.item_type=='PUPPET' and i.name=='AdK_domain' and i.controller_object_name)
obj=bpy.data.objects[puppet.controller_object_name]
obj.rotation_euler=(0,0,0);obj.keyframe_insert(data_path='rotation_euler',frame=1)
obj.rotation_euler=(0,0,0.35);obj.keyframe_insert(data_path='rotation_euler',frame=24)
scene.frame_set(1);v1=obj.matrix_world.copy()
scene.frame_set(24);v2=obj.matrix_world.copy()
assert v1!=v2
manager.build_outliner_hierarchy(bpy.context)
domains=[i for i in scene.outliner_items if i.item_type=='DOMAIN' and i.name=='Chain A: 30-59']
assert domains, 'second domain not present'
for item in scene.outliner_items:item.is_selected=item.item_id==domains[0].item_id
assert bpy.ops.proteinblender.create_puppet('EXEC_DEFAULT',puppet_name='AdK_domain_two')=={'FINISHED'}
puppet2=next(i for i in scene.outliner_items if i.item_type=='PUPPET' and i.name=='AdK_domain_two' and i.controller_object_name)
obj2=bpy.data.objects[puppet2.controller_object_name]
for frame,angle in [(1,0),(24,-0.25)]:
 obj2.rotation_euler=(0,0,angle);obj2.keyframe_insert(data_path='rotation_euler',frame=frame)
scene.frame_set(1);a1=obj.matrix_world.copy();b1=obj2.matrix_world.copy()
scene.frame_set(24);a2=obj.matrix_world.copy();b2=obj2.matrix_world.copy()
assert a1!=a2 and b1!=b2 and obj!=obj2
bpy.ops.wm.save_as_mainfile(filepath=p+r'\tests\proteinblender_domain.blend')
print('PASS puppet',obj.name,'24-frame scripted domain rotation')
