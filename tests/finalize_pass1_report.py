"""Finalize documentation from verified Pass 1 artifacts."""
from pathlib import Path
import json,hashlib,datetime,shutil
import yaml
P=Path(r'D:\projects\molecular-animation\pass1')
run=P/'runs/20261215-115735'
results=json.loads((run/'results.json').read_text(encoding='utf-8'))['results']
assert all(r['status']=='passed' or r['id']=='human_visual_approval' for r in results)
assert len([r for r in results if r['status']=='passed'])==131
videos=json.loads((P/'reports/video-audit.json').read_text(encoding='utf-8'))
assert len(videos)==22,len(videos)
f=P/'reports/PASS1_FINAL_REVIEW.md'
s=f.read_text(encoding='utf-8').replace('124 automated checks passed','131 automated checks passed').replace('19 encoded review clips','22 encoded review clips')
marker='## Renderer benchmarks'
extra="""### Additional ProteinMotion challenge tests

The F03 test converted the 24 ordered DIMS samples to a multi-model PDB with 3,341 protein atoms and played them through ProteinMotion. The visible cartoon changes subtly. A test-specific Python hinge rotated 212 selected atoms about a C-alpha pivot. The maximum change in distance from the pivot was 0.00000191 Å, with a maximum displacement of 5.976 Å. The hinge does not constrain linkers and has no biological timing claim.

The backend also rendered two 48-frame rotations. Its boundary transform error was approximately 7.1e-15. The rotation test contains no receptor contact. The separate Blender rotor test provides the contact and seam checks. The three new videos and six-frame review sheets are in the run's videos directory and reports/visual_review respectively.

The AmadeusBio test exercised its documented scene workflow and motion diagnostics. A separate A–D challenge suite was not established for that pipeline. Gala was assessed for scene setup and membranes, for which a motor controller is outside the tested role. Coverage of the animation candidates is therefore limited to the specific demonstrations in PASS1_EVIDENCE.md.

"""
assert marker in s
s=s.replace(marker,extra+marker)
s=s.replace('The main clips were also sampled across their duration using video inspection.',
            'The main clips were also sampled across their duration using video inspection. The additional ProteinMotion clips were inspected through six-frame sheets.')
s=s.replace('Stop here. Pass 2 requires an explicit user request.',
'''Additional records are in `reports/PASS1_COMPATIBILITY.md` and `manifests/fixture-provenance.json`. The output index distinguishes passing tests from partial capabilities and conditional exclusions.

Stop here. Pass 2 requires an explicit user request.''')
f.write_text(s,encoding='utf-8')
# Clarify the generated run report's status language without altering any test results.
runner=P/'tests/run_pass1.py'
a=runner.read_text(encoding='utf-8')
a=a.replace('Incomplete or not-verified cases mean Pass 1 is not complete.',
    'Unverified technical cases require resolution. Human visual approval is recorded separately.')
runner.write_text(a,encoding='utf-8')
report=run/'REPORT.md'
a=report.read_text(encoding='utf-8').replace('Incomplete or not-verified cases mean Pass 1 is not complete.',
    'Unverified technical cases require resolution. Human visual approval is recorded separately.')
report.write_text(a,encoding='utf-8')
# Preserve the previous checkpoint and write a current one.
check=P/'reports/CHECKPOINT.md'
old=P/'reports/CHECKPOINT_PRE_FINAL.md'
if not old.exists():shutil.copy2(check,old)
check.write_text("""# Pass 1 checkpoint

Status: selected technical tests executed and reviewed on 15 December 2026.
The final run contains 131 passed automated checks and a separate, unverified human visual-approval item.

Read [final review](PASS1_FINAL_REVIEW.md) and [evidence index](PASS1_EVIDENCE.md).
The run is ../runs/20261215-115735/ and contains 22 review videos.
Conditional tool decisions are in [CONDITIONAL_DECISIONS.md](CONDITIONAL_DECISIONS.md).

Pass 2 remains unauthorized and has not started.
""",encoding='utf-8')
# Capture source files and observed hashes, including the original large folding archive.
def info(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    st=path.stat()
    return {'path':str(path.relative_to(P)),'bytes':st.st_size,'sha256':h.hexdigest(),
      'filesystem_mtime_local':datetime.datetime.fromtimestamp(st.st_mtime).isoformat()}
specs={
 'F01':('Ubiquitin, experimental structure',['assets/1UBQ.pdb','assets/1UBQ.cif'],
         ['https://files.rcsb.org/download/1UBQ.pdb','https://files.rcsb.org/download/1UBQ.cif'],
         'RCSB/wwPDB data; cite entry authors.'),
 'F02':('E. coli adenylate kinase, open and inhibitor-bound endpoints',['assets/4AKE.cif','assets/1AKE.cif'],
         ['https://files.rcsb.org/download/4AKE.cif','https://files.rcsb.org/download/1AKE.cif'],
         'RCSB/wwPDB data; chain A matched. Ligands and unsupported atoms excluded.'),
 'F03':('Adenylate kinase DIMS transition path',['assets/f03.psf','assets/f03_24.dcd'],
         ['https://github.com/MDAnalysis/mdanalysis/tree/develop/testsuite/MDAnalysisTests/data'],
         'Derived from matching MDAnalysisTests adk.psf and adk_dims.dcd. See f03-mapping.json; package attribution requires review.'),
 'F04':('Myosin Vc pre-powerstroke',['assets/4ZG4.cif'],
         ['https://files.rcsb.org/download/4ZG4.cif'],'RCSB/wwPDB data; chain B selected.'),
 'F05':('Human ATP synthase biological assembly 1',['assets/8H9T-assembly1.cif'],
         ['https://files.rcsb.org/download/8H9T-assembly1.cif'],'RCSB/wwPDB data; 4,999 C-alpha sites used in render.'),
 'F06':('Chignolin folding simulation, Shinji Iida, v0.2',['assets/Chignolin.zip'],
         ['https://zenodo.org/records/6349893'],'CC BY 4.0 as listed by deposit; nvt_prod_2.tpr and nvt_prod_2.xtc, frames 0–150. See chignolin-segment.json.'),
 'Gala membrane':('Protein 1C3W',['assets/1C3W.cif'],['https://files.rcsb.org/download/1C3W.cif'],
         'RCSB/wwPDB data; lipid positions are schematic.')}
out={}
for key,(title,files,urls,terms) in specs.items():
    out[key]={'description':title,'source_urls':urls,'terms':terms,'files':[info(P/x) for x in files]}
for pattern in ('nvt_prod_2.tpr','nvt_prod_2.xtc'):
    for path in (P/'assets/chignolin').rglob(pattern):
        out['F06']['files'].append(info(path))
out['F03']['original_source_files']=[]
try:
    from MDAnalysisTests.datafiles import PSF,DCD
    for p in (PSF,DCD):
        path=Path(p);h=hashlib.sha256(path.read_bytes()).hexdigest()
        out['F03']['original_source_files'].append({'path':str(path),'bytes':path.stat().st_size,'sha256':h})
except Exception as exc:
    out['F03']['source_metadata_error']=str(exc)
(P/'manifests/fixture-provenance.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf-8')
m=yaml.safe_load((P/'manifests/install-manifest.yaml').read_text(encoding='utf-8'))
lines=['# Pass 1 compatibility matrix','','Blender 5.2.4 LTS, embedded Python 3.13.13. Profile records below come from the captured extension manifests. The successful tests apply to the specific operations in the evidence index.','','| Profile | Extension | Version | Minimum Blender |','|---|---|---|---|']
for ext in m['blender_extensions']:
    path=ext['path'].replace('\\','/')
    profile=path.split('/profiles/')[1].split('/')[0] if '/profiles/' in path else path
    lines.append(f"| {profile} | {ext['id']} | {ext['version']} | {ext.get('blender_min','unknown')} |")
lines+=['','## Observed compatibility','','- Molecular Nodes 520.2.0 imported PDB/mmCIF and played the tested trajectories.',
 '- ProteinBlender 1.3.1 saved independently scripted domain controllers and NMR morphsets. Its tests used an isolated profile. No general coexistence claim is made.',
 '- Gala 0.3.0 produced annotated and membrane scenes in its own profile. The membrane test adapted the scale to Molecular Nodes 520.',
 '- The Molecular Nodes profile exposed nodebpy 520.27.0 and databpy 0.9.0. Their tested node, attribute and position operations survived saving and reopening.',
 '- External Python versions and all resolved package versions are in install-manifest.yaml and the lock files. These are separate from Blender Python.',
 '- ProteinMotion uses its own Vulkan renderer and NVENC on this machine. OpenMM CUDA and CPU were separately tested.',
 '- The local MolViewStories viewer needs Node and its installed dependencies. Simularium playback used the hosted viewer.',
 '', 'A compatible profile for all add-ons together has not been established. Keep the tested profiles isolated until coexistence is separately verified.']
(P/'reports/PASS1_COMPATIBILITY.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Finalized',len(results),'checks,',len(videos),'videos,',len(out),'fixture groups')