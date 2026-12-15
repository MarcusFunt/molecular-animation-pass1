"""Run Gala's pinned membrane vignette using a local, real PDB fixture."""
from pathlib import Path
import sys,runpy,json
import bpy
root=Path(__file__).resolve().parents[1]
repo=root/'repositories/blender_gala'
sys.path[:0]=[str(repo),str(repo/'vignettes')]
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
from bl_ext.pass1local import molecularnodes as mn
sys.modules['molecularnodes']=mn
import blender_gala as gala
from blender_gala.core import mn as bridge
bridge.MODULE_CANDIDATES=(mn.__name__,)+bridge.MODULE_CANDIDATES
from blender_gala.core.entity import AtomStructure
from biotite.structure.io import pdbx
array=pdbx.get_structure(pdbx.CIFFile.read(str(root/'assets/1C3W.cif')),model=1)
original_from_any=AtomStructure.from_any.__func__
def adapt_structure(cls,source,frame=None):
    if isinstance(source,mn.Molecule):
        return cls(array=array,object=source.object,molecule=source,frame=0 if frame is None else frame)
    return original_from_any(cls,source,frame)
AtomStructure.from_any=classmethod(adapt_structure)
import _common
def setup():
    gala.register()
    _common.clear_scene()
    return mn,gala
_common.setup=setup
def load_structure(code,**kwargs):
    assert code.lower()=='1c3w'
    mol=mn.Molecule.load(str(root/'assets/1C3W.cif'),name='1C3W')
    mol.object['world_scale']=0.1
    return mol
_common.load_structure=load_structure
def render(gala,name):
    s=bpy.context.scene
    s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    path=root/'renders/gala_membrane.png'
    s.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    return str(path)
_common.render=render
_common.save_blend=lambda name:bpy.ops.wm.save_as_mainfile(filepath=str(root/'tests/gala_membrane.blend'))
g=runpy.run_path(str(repo/'vignettes/10_membrane.py'),run_name='__main__')
assert g['lipids']>=10
out={'source':'Gala pinned vignettes/10_membrane.py; local 1C3W',
     'lipid_instances':int(g['lipids']),'node_count':len(g['tree'].nodes),
     'classification':'schematic lipid instances around experimental protein; inferred orientation'}
(root/'reports/gala-membrane.json').write_text(json.dumps(out,indent=2))
print('PASS',out)
