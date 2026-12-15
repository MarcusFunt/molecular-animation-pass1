"""Capture local license metadata. Missing metadata is explicitly unresolved."""
from pathlib import Path
import subprocess,json,hashlib,shutil
P=Path(__file__).resolve().parents[1]
def sha(f):
 h=hashlib.sha256()
 with f.open('rb') as s:
  for b in iter(lambda:s.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
code="""import importlib.metadata as m,json
out={}
for d in m.distributions():
 n=d.metadata.get('Name','unknown')
 out[n]={'version':d.version,'expression':d.metadata.get('License-Expression'),
         'license':(d.metadata.get('License') or '')[:220],
         'classifiers':[x for x in d.metadata.get_all('Classifier',[]) if x.startswith('License ::')]}
print(json.dumps(out))
"""
envs={}
for exe in (P/'environments').glob('*/Scripts/python.exe'):
 try:envs[exe.parents[1].name]=json.loads(subprocess.check_output([str(exe),'-c',code],text=True,timeout=60))
 except Exception as e:envs[exe.parents[1].name]={'capture_error':str(e)}
repos={}
for d in (P/'repositories').iterdir():
 if not d.is_dir():continue
 files=[f for f in d.iterdir() if f.is_file() and f.name.lower().startswith(('license','licence','copying','notice'))]
 if files:
  repos[d.name]=[{'file':str(f),'sha256':sha(f),'first_lines':f.read_text(encoding='utf-8',errors='replace')[:400]} for f in files]
tools={}
for tool in ('git','git-lfs','uv','node','ffmpeg','ffprobe'):
 exe=shutil.which(tool)
 if exe:
  try:
   p=subprocess.run([exe,'--version' if tool not in ('ffmpeg','ffprobe') else '-version'],capture_output=True,text=True,timeout=20)
   tools[tool]={'path':exe,'version_output':(p.stdout+p.stderr)[:2000]}
  except Exception as e:tools[tool]={'path':exe,'error':str(e)}
assets={}
for name in ('1UBQ.pdb','1UBQ.cif','4AKE.cif','1AKE.cif','4ZG4.cif','8H9T-assembly1.cif','1C3W.cif'):
 f=P/'assets'/name
 if f.exists():assets[name]={'bytes':f.stat().st_size,'sha256':sha(f),
   'source':'https://files.rcsb.org/download/'+name,'terms':'RCSB/wwPDB data CC0; cite original authors'}
out={'python_distributions':envs,'repository_license_files':repos,'utilities':tools,'structure_files':assets,
 'references':{'RCSB':'https://www.rcsb.org/pages/policies','folding':'https://zenodo.org/records/6349893',
 'ChimeraX':'https://github.com/RBVI/ChimeraX/blob/develop/License.md',
 'BioScape':'https://github.com/sldyns/bioscape/blob/main/LICENSE'},
 'notes':['Metadata is a discovery aid. Missing or ambiguous fields require review of the distribution license.',
 'ChimeraX installed with user approval for personal/academic noncommercial use; review terms before redistribution.',
 'F03 MDAnalysisTests data is distributed with the matching package; review the package and upstream dataset attribution.',
 'The Chignolin Zenodo deposit specifies CC BY 4.0; preserve attribution and identify transformations.']}
(P/'manifests/license-register.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print('Captured',len(envs),'environments and',len(repos),'repository license files')
