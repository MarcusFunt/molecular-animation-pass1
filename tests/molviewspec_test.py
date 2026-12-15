from pathlib import Path
import json
from molviewspec.builder import create_builder
from molviewspec.nodes import MVSJ,validate_state_tree
p=Path(r'D:\projects\molecular-animation\pass1')
builder=create_builder()
builder.download(url='https://files.rcsb.org/download/1UBQ.cif').parse(format='mmcif').model_structure().component(selector='polymer').representation(type='cartoon')
serialized=MVSJ(data=builder.get_state()).dumps()
validate_state_tree(serialized)
parsed=json.loads(serialized)
assert parsed['root']['kind']=='root'
(p/'assets'/'1ubq_molviewspec.mvsj').write_text(serialized,encoding='utf-8')
print('PASS: MolViewSpec tree created and validated; viewer playback remains separate')
