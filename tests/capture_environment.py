"""Capture actual local versions and provenance for the Pass 1 installation."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, tomllib
import yaml
if '--allow-local-capture' not in sys.argv:
    raise SystemExit('Local capture overwrites the manifest. Use only in a disposable workspace.')
P=Path(__file__).resolve().parents[1]
M=P/'manifests'
def command(args):
    try:
        p=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=45,
                         encoding='utf-8',errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return {'exit_code':p.returncode,'output':(p.stdout+p.stderr).strip()}
    except Exception as e:return {'error':str(e)}
sources={
 'MolecularNodes':'https://github.com/BradyAJohnston/MolecularNodes',
 'ProteinBlender':'https://github.com/Animation-Lab/ProteinBlender',
 'blender_gala':'https://github.com/maomlab/blender_gala',
 'Molecular_Animation':'https://github.com/AmadeusBio-ai/Molecular_Animation',
 'proteinmotion':'https://github.com/pdpppd/proteinmotion',
 'nodebpy':'https://github.com/BradyAJohnston/nodebpy',
 'databpy':'https://github.com/BradyAJohnston/databpy',
 'cellpack':'https://github.com/mesoscope/cellpack',
 'mol-view-spec':'https://github.com/molstar/mol-view-spec',
 'mol-view-stories':'https://github.com/molstar/mol-view-stories',
 'simulariumio':'https://github.com/simularium/simulariumio'}
pins={}
for name,url in sources.items():
    f=M/(name+'.commit.txt')
    pins[name]={'source':url,'recorded_commit':f.read_text(encoding='utf-8-sig').strip() if f.exists() else None}
profiles=[]
for f in (P/'software'/'profiles').rglob('blender_manifest.toml'):
    try:
        d=tomllib.loads(f.read_text(encoding='utf-8-sig'))
        profiles.append({'path':str(f.parent),'id':d.get('id'),'version':d.get('version'),
                         'license':d.get('license'),'blender_min':d.get('blender_version_min')})
    except Exception as e:profiles.append({'path':str(f),'error':str(e)})
envs={}
for d in sorted(Path(os.environ.get("PASS1_ENV_ROOT",P/"environments")).iterdir()):
    py=d/'Scripts'/'python.exe'
    if not py.exists():continue
    code="import sys,json,importlib.metadata as m;print(json.dumps({'python':sys.version,'executable':sys.executable,'packages':sorted([(x.metadata['Name'],x.version) for x in m.distributions() if x.metadata['Name']])}))"
    r=command([py,'-c',code])
    try:envs[d.name]=json.loads(r['output'])
    except Exception:envs[d.name]=r
tools={}
for name,flags in [('git',['--version']),('uv',['--version']),('node',['--version']),('ffmpeg',['-version']),('ffprobe',['-version'])]:
    exe=shutil.which(name);r=command([exe,*flags]) if exe else {'error':'not on PATH'}
    if 'output' in r:r['output']=r['output'].splitlines()[0]
    tools[name]={'path':exe,**r}
b=Path(os.environ.get('PASS1_BLENDER',shutil.which('blender') or 'blender'))
tools['blender']={'path':str(b),**command([b,'--version'])}
chx=list((P/'software'/'chimerax').rglob('ChimeraX.exe'))
tools['chimerax']={'path':str(chx[0]) if chx else None,'version':'1.13',
 'source':'https://www.rbvi.ucsf.edu/chimerax/','license':'UCSF noncommercial, personal/academic consent recorded',
 'installer_sha256':'f56f38e38327d21784a9d5e47cba40f2bc01b84ee47ced06065042661de7b0eb',
 'installation':'User-space extraction from verified official installer; no system registration',
 'extractor_source':'https://www.rathlev-home.de/tools/prog-e.html#unpack',
 'extractor_version':'2.72.0','extractor_zip_sha256':hashlib.sha256((P/'software/utilities/innounp-2.zip').read_bytes()).hexdigest()}
out={'scope':'Pass 1 independent tests','captured_by':'tests/capture_environment.py',
 'repositories':pins,'blender_extensions':profiles,'environments':envs,'utilities':tools,
 'locks':[str(f.relative_to(P)) for f in sorted(M.glob('*.lock.txt'))],
 'fixtures':'manifests/fixture-sha256.csv',
 'rollback':'Remove only this lab’s isolated environments, profiles and extracted software after reviewing outputs. Existing installations are untouched.'}
(M/'install-manifest.yaml').write_text(yaml.safe_dump(out,sort_keys=False,allow_unicode=True),encoding='utf-8')
print('Captured',len(envs),'environments and',len(profiles),'extension manifests')