"""Inventory local distribution candidates without printing secret values."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import subprocess

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root',type=Path,required=True)
parser.add_argument('--baseline',type=Path,required=True)
args=parser.parse_args()
root=args.root.resolve()
baseline=args.baseline.resolve()
out=root/'reports/closure-20261215'
out.mkdir(parents=True,exist_ok=True)
manifest=json.loads((root/'manifests/portable-install-lock.json').read_text(encoding='utf-8-sig'))
licenses={}
for name,entry in manifest['repositories'].items():
    repo=baseline/'repositories'/name
    if name=='MolecularNodes':repo=baseline/'repositories/MolecularNodes'
    files=[]
    if repo.is_dir():
        for p in repo.iterdir():
            if p.is_file() and p.name.lower().startswith(('license','licence','copying','notice')):
                raw=p.read_bytes()
                files.append({'file':p.name,'sha256':hashlib.sha256(raw).hexdigest(),
                    'first_lines':raw.decode('utf-8',errors='replace').splitlines()[:5]})
    licenses[name]={'source':entry['source'],'recorded_commit':entry['recorded_commit'],
                    'local_license_files':files,
                    'observed_head':subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip() if (repo/'.git').exists() else None}
raw=subprocess.check_output(['git','-C',str(root),'ls-files','-z','--cached','--others','--exclude-standard'])
names=[p.decode('utf-8') for p in raw.split(b'\0') if p]
secret=re.compile(r'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')
path=re.compile(r'(?i)C:[\\/]+Users[\\/]+[^\\/\s"\x60]+|' + '/' + r'Users/[^/\s"\x60]+')
findings=[]
counts=collections.Counter()
for name in names:
    p=root/name
    if not p.is_file():continue
    counts[p.suffix.lower()]+=1
    if p.suffix.lower() not in ('.py','.md','.json','.yaml','.yml','.txt','.csv','.ps1','.cjs','.ts','.js') or p.stat().st_size>6*1024**2:continue
    s=p.read_text(encoding='utf-8',errors='replace')
    hits={'credential_patterns':len(secret.findall(s)),'local_user_paths':len(path.findall(s))}
    if any(hits.values()):findings.append({'path':name,**hits})
report={'scope':'Tracked and nonignored untracked files. Text <= 6 MiB. Pattern scan only.',
        'file_counts':dict(counts),'findings':findings,'repository_license_file_inventory':licenses,
        'limitations':['Local license files may include uncommitted changes. Review against recorded releases.',
        'This scan does not inspect binary metadata or establish rights to redistribute derived assets.']}
(out/'distribution-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('files',len(names),'findings',len(findings))
for x in findings:print(x)
for name,v in licenses.items():print(name,[(f['file'],f['first_lines'][:2]) for f in v['local_license_files']])
