"""Build the plan-to-evidence index from the recorded Pass 1 run."""
from pathlib import Path
import json
P=Path(r'D:\projects\molecular-animation\pass1')
run=P/'runs/20261215-115735'
data=json.loads((run/'results.json').read_text(encoding='utf-8'))
records={x['id']:x for x in data['results']}
rows=[
('T01','Blender procedural animation',['blender_workbench'],'Headless scene and 24 numbered frames; Workbench rotation also exercised here.'),
('T02','Workbench',['blender_workbench','workbench_encode','workbench_probe','workbench_decode'],'Geometry-first sequence and video; limited shader appearance.'),
('T03','EEVEE',['render_benchmark','molecular_benchmark','benchmark_eevee_encode','benchmark_eevee_probe','benchmark_eevee_decode'],'Materials and lights; molecular 48-frame preview.'),
('T04','Cycles / OptiX',['render_benchmark','production_segment','production_segment_review','benchmark_cycles_encode','benchmark_cycles_probe','benchmark_cycles_decode'],'Explicit OptiX device; 24 consecutive 1080p EXR frames.'),
('T05','Molecular Nodes',['molecular_nodes_ubiquitin','molecular_nodes_mmcif','adk_relaxed_motion','adk_deposited_md','openmm_trajectory_playback'],'PDB/mmCIF, scripted transitions and ordered trajectory playback.'),
('T06','ProteinBlender puppets',['proteinblender_domain','proteinblender_domain_render','saved_scene_domains'],'Two domain controllers, saved keyframes and reopen check.'),
('T07','ProteinBlender morphsets',['proteinblender_morphsets','proteinblender_morphset_render','proteinblender_morphset_decode'],'Mapped NMR model example. Small gray beads limit visual interpretation.'),
('T08','Blender Gala',['gala_scene','gala_annotated','gala_membrane'],'Lighting, labels and schematic membrane in isolated profile; scale adapted.'),
('T09','AmadeusBio',['amadeus_doctor','amadeus_lint','amadeus_smoke','amadeus_build','amadeus_preview','amadeus_motion','amadeus_render','amadeus_channelrhodopsin_decode','amadeus_challenges_prepare','amadeus_challenges_render','amadeus_hinge_decode','amadeus_morph_decode','amadeus_f03_decode','amadeus_cycle_decode'],'Targeted channelrhodopsin run plus upstream morph, timeline and mesh helper challenges. Full upstream smoke previously lacked an ART model.'),
('T10','ProteinMotion',['proteinmotion','proteinmotion_conformational_motion','proteinmotion_morph_decode','proteinmotion_f03_prepare','proteinmotion_f03','proteinmotion_hinge','proteinmotion_cycle'],'Rotation and mapped AdK morph, plus independent F03 playback, test-specific hinge and repeated rotation.'),
('T10a','Repeating mechanism',['mechanical_repeating_cycle','mechanical_cycle_encode','mechanical_cycle_probe','mechanical_cycle_decode'],'96 frames, two 48-frame periods, four phases and a contact check. Illustrative rotor.'),
('T11','MDAnalysis',['science_trajectory_alignment','trajectory_csv','f03_prepare'],'98 readable DIMS frames, indexed distance output and 24-frame mapping.'),
('T12','MDTraj',['science_trajectory_alignment','trajectory_csv'],'Aligned C-alpha RMSD on the same input; agreement with MDAnalysis checked.'),
('T13','ProDy',['prody_modes'],'Five ANM modes from 76 C-alpha positions; displacement vector exported.'),
('T14','OpenMM',['openmm_cpu','openmm_cuda_ubiquitin','openmm_platform_check','openmm_trajectory_playback'],'CPU and CUDA separately exercised; CUDA ubiquitin run wrote ten frames.'),
('T15','Biopython',['biopython_and_adk_morph'],'PDB/mmCIF parsing and chain/residue mapping.'),
('T16','NumPy / SciPy',['science_trajectory_alignment','adk_relaxed_validate'],'Known synthetic rigid alignment, plus numerical checks used in the transition.'),
('T17','ChimeraX',['chimerax_alignment','chimerax_comparison_image'],'Headless alignment and labelled image from aligned coordinates.'),
('T18','cellPACK',['cellpack_spheres','cellpack_geometry_check'],'585 centers inside box, no overlapping pairs; 155 spheres cross original faces. Surface containment is partial.'),
('T19a','MolViewSpec',['molviewspec_serialization'],'Local specification serialized and parsed; presentation checked with MolViewStories.'),
('T19b','MolViewStories',['molstories_author','molstories_viewer','molstories_viewer_decode'],'Two camera states and annotation; local viewer advanced successfully.'),
('T20a','SimulariumIO',['simularium_conversion'],'Synthetic trajectory exported with 24 time points.'),
('T20b','Simularium viewer',['simularium_viewer','simularium_viewer_decode'],'Hosted viewer advanced through the synthetic trajectory; network required.'),
('T21','FFmpeg / ffprobe',['workbench_encode','workbench_probe','workbench_decode','lossless_encode','video_audit'],'H.264 review copies, audio-free checks, decode audit and lossless FFV1 frame comparison.'),
('T22','Python tooling',['pytest_utilities','installation_manifest','science_trajectory_alignment'],'Unit and configuration tests, environment inventory and numerical utility checks.'),
('T23','BioExplorer',[],'Deferred after deployment review. No installation or runtime test; see CONDITIONAL_DECISIONS.md.'),
('T24','Goo',[],'Excluded from selected molecular-motion tests. No runtime test.'),
('T25','MCell / CellBlender',[],'Excluded from current reaction–diffusion scope. No runtime test.'),
('T26','nodebpy',['nodebpy_databpy','nodebpy_databpy_reopen_animation','nodebpy_animation_decode'],'Saved node tree and 24-frame parameter animation.'),
('T27','databpy',['nodebpy_databpy','databpy_reopen'],'Named attributes and position round trip, tolerance 1e-6, save/reopen and diagnostic image.')]
lines=['# Pass 1 evidence index','','Run: 20261215-115735. Each linked log corresponds to a recorded check in the run report.','',
       '| Plan ID | Tool | Recorded result | Evidence and limitations |',
       '|---|---|---|---|']
missing=[]
for key,tool,ids,note in rows:
    absent=[i for i in ids if i not in records]
    missing+=absent
    status=' / '.join(sorted({records[i]['status'] for i in ids if i in records})) if ids else 'Deferred / excluded'
    if absent:status+='; missing check'
    links=' '.join(f'[{i}](../runs/20261215-115735/logs/{i}.log)' for i in ids if i in records and records[i].get('log'))
    lines.append(f'| {key} | {tool} | {status} | {note} {links} |')
lines+=['','## Additional required checks','','| Check | Result |','|---|---|']
for i in ['fixture_inventory','fixture_scale','large_molecular_benchmark','molecular_benchmark',
          'production_segment','adk_relaxed_prepare','adk_relaxed_validate','folding_geometry_check',
          'chignolin_segment','cellpack_geometry_check','capture_licenses','visual_review_montage',
          'visual_contact_sheets','video_audit','human_visual_approval']:
    if i not in records:missing.append(i);continue
    lines.append(f"| {i} | {records[i]['status']} |")
lines+=['','## Interpretation','','Passed means the recorded execution and artifact checks passed. It does not certify a biological mechanism or imply human artistic approval. Conditional exclusions and partial capability findings remain as documented. See PASS1_FINAL_REVIEW.md for visual observations, performance and recommendations.',
        '',f"Index checks missing: {len(missing)}."]
(P/'reports/PASS1_EVIDENCE.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Evidence rows',len(rows),'missing IDs',missing)
if missing:raise SystemExit(1)
