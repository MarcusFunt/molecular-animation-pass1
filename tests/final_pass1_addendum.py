from pathlib import Path
import json
P=Path(r'D:\projects\molecular-animation\pass1')
run=P/'runs/20261215-115735'
records=json.loads((run/'results.json').read_text(encoding='utf-8'))['results']
assert sum(r['status']=='passed' for r in records)==145
assert [r['id'] for r in records if r['status']!='passed']==['human_visual_approval']
assert len(json.loads((P/'reports/video-audit.json').read_text(encoding='utf-8')))==26
f=P/'reports/PASS1_FINAL_REVIEW.md'
s=f.read_text(encoding='utf-8').replace('131 automated checks passed','145 automated checks passed').replace('22 encoded review clips','26 encoded review clips')
old='The AmadeusBio test exercised its documented scene workflow and motion diagnostics. A separate A–D challenge suite was not established for that pipeline. Gala was assessed for scene setup and membranes, for which a motor controller is outside the tested role. Coverage of the animation candidates is therefore limited to the specific demonstrations in PASS1_EVIDENCE.md.'
new='''### Additional AmadeusBio module challenges

The upstream structure and morph modules matched a 212-heavy-atom domain of F02. The 24-frame constrained morph had a maximum bond deviation of 0.114 Å from the mean endpoint bond lengths under the upstream metric. This is an isolated domain test. Linkers and the full protein were not validated by this particular test.

A test-specific pivot rotation and two repeated rotations used the upstream timeline interpolation and Blender mesh helpers. The cycle boundary error was about 3.6e-15 Å. The cycle has no receptor contact. The separate Blender rotor supplies the contact check. F03 playback used 24 ordered samples and 214 C-alpha sites through the upstream absolute-shape-key helper. The bead views show motion clearly enough for diagnostics but lack molecular detail. These are module-level exercises and are separate from the documented channelrhodopsin pipeline run.

All four consecutive-frame sheets were inspected. The hinge and morph are subtle at the review scale. The F03 trajectory shows a larger shape change. The periodic test visibly repeats. Gala was assessed for scene setup and membranes, for which a motor controller is outside the tested role. Coverage remains limited to the specific demonstrations in PASS1_EVIDENCE.md.'''
assert old in s
s=s.replace(old,new)
f.write_text(s,encoding='utf-8')
f=P/'tests/write_pass1_evidence.py'
s=f.read_text(encoding='utf-8')
old="'amadeus_render','amadeus_channelrhodopsin_decode']"
new="'amadeus_render','amadeus_channelrhodopsin_decode','amadeus_challenges_prepare','amadeus_challenges_render','amadeus_hinge_decode','amadeus_morph_decode','amadeus_f03_decode','amadeus_cycle_decode']"
assert old in s
s=s.replace(old,new).replace('Targeted channelrhodopsin run. Full upstream smoke previously lacked an ART model.',
 'Targeted channelrhodopsin run plus upstream morph, timeline and mesh helper challenges. Full upstream smoke previously lacked an ART model.')
f.write_text(s,encoding='utf-8')
f=P/'reports/CHECKPOINT.md'
s=f.read_text(encoding='utf-8').replace('131 passed automated checks','145 passed automated checks').replace('131 passed','145 passed').replace('22 review videos','26 review videos')
f.write_text(s,encoding='utf-8')
f=P/'reports/PASS1_COMPATIBILITY.md'
s=f.read_text(encoding='utf-8').replace('| Profile | Extension | Version | Minimum Blender |','| Profile | Extension | Version | Minimum Blender |')
s=s.replace('A compatible profile for all add-ons together has not been established.',
 'The 4.2.10 Molecular Nodes entry is nested inside ProteinBlender under utils/molecularnodes. The 520.2.0 entry is the separate profile extension. This inventory does not imply both versions were active at once.\n\nA compatible profile for all add-ons together has not been established.')
f.write_text(s,encoding='utf-8')
print('Updated documentation for 145 passed checks and 26 videos')
