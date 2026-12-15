"""Reopen saved Pass 1 scenes and verify persisted transforms and attributes."""
import bpy,sys,json,importlib,importlib.metadata as md
from pathlib import Path
P=Path(r'D:\projects\molecular-animation\pass1')
args=sys.argv[sys.argv.index('--')+1:]
mode=args[0]; out={}
if mode=='inventory':
    bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
    out={'blender':bpy.app.version_string,'python':sys.version,'binary':bpy.app.binary_path,'packages':{}}
    for name in ('nodebpy','databpy','biotite','numpy'):
        mod=importlib.import_module(name)
        try:version=md.version(name)
        except md.PackageNotFoundError:version=getattr(mod,'__version__',None)
        out['packages'][name]={'version':str(version),'path':getattr(mod,'__file__',None)}
elif mode=='rotation':
    bpy.ops.wm.open_mainfile(filepath=str(P/'tests'/'workbench_rotation.blend'))
    ob=bpy.data.objects['Cube'];s=bpy.context.scene
    s.frame_set(1);a=ob.rotation_euler.copy()
    s.frame_set(24);b=ob.rotation_euler.copy()
    delta=(b.to_matrix().to_quaternion().rotation_difference(a.to_matrix().to_quaternion())).angle
    # Verify a different evaluated pose using an axis-angle-safe matrix comparison.
    delta=max(abs(b.to_matrix()[i][j]-a.to_matrix()[i][j]) for i in range(3) for j in range(3))
    assert delta>0.1,delta
    out={'scene':'workbench_rotation.blend','frame1':list(a),'frame24':list(b),'rotation_delta_rad':delta}
elif mode=='domains':
    bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.proteinblender')
    bpy.ops.wm.open_mainfile(filepath=str(P/'tests'/'proteinblender_domain.blend'))
    s=bpy.context.scene
    ctrls=[bpy.data.objects[i.controller_object_name] for i in s.outliner_items
           if i.item_type=='PUPPET' and i.controller_object_name]
    assert len(ctrls)>=2,len(ctrls)
    s.frame_set(1);a=[o.matrix_world.copy() for o in ctrls]
    s.frame_set(24);b=[o.matrix_world.copy() for o in ctrls]
    changes=[max(abs(x[i][j]-y[i][j]) for i in range(4) for j in range(4)) for x,y in zip(a,b)]
    assert all(v>1e-4 for v in changes),changes
    out={'controllers':[o.name for o in ctrls],'matrix_changes':changes}
else:raise ValueError(mode)
(P/'reports'/f'saved-scene-{mode}.json').write_text(json.dumps(out,indent=2))
print('PASS',mode,out)