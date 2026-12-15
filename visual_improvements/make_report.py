"""Generate the evidence summary and a full-pixel EXR review crop sheet."""
import argparse,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);a=p.parse_args()
b=a.base;out=b/'deliverables'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
v=read(out/'validation.json');bench=read(b/'benchmark/benchmark.json')
ref=read(b/'data/refinement.json');screen=v['geometry_screen']['metrics']
exr=read(b/'exr_review/exr-inspection.json')
try:font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
except OSError:font=ImageFont.load_default(size=22)
sheet=Image.new('RGB',(1920,850),'#101b28');d=ImageDraw.Draw(sheet)
for col,f in enumerate((1,12,24)):
 im=Image.open(b/'exr_review'/f'frame_{f:04d}.png').convert('RGB')
 sheet.paste(im.crop((640,150,1280,950)),(col*640,50))
 d.text((col*640+16,10),f'Original 1080p EXR · frame {f} · 640 × 800 crop',font=font,fill='#f2f5fa')
sheet.save(out/'original_exr_crops.png')
eng=bench['engines']
lines=['# Pass 1 visual improvements','',
 'These are independent diagnostic extensions to the recorded Pass 1 tests. Original test outputs remain available. No Pass 2 framework was built.','',
 '## Results','',
 f"- {len(v['videos'])} encoded videos decoded and checked at 1280 × 720, 24 fps.",
 '- Eleven videos include fixed-view AdK comparisons, two orthogonal views, Chignolin, ProteinBlender controller diagnostics, the schematic rotor, ProDy, OpenMM and the assembly orbit.',
 '- Membrane context and cutaway stills, matched renderer comparisons and original EXR crops are included.',
 f"- The linear AdK display has {screen['linear']['flagged_backbone_bond_frames']} flagged backbone bond-frames. The refined display has {screen['constrained']['flagged_backbone_bond_frames']}.",
 f"- Maximum relative backbone bond change is {screen['linear']['max_backbone_relative_change']:.1%} for linear and {screen['constrained']['max_backbone_relative_change']:.1%} for refined display samples.",
 f"- {sum(any(x['before']) for x in ref['records'])} inserted midpoint required restraint optimization. All 24 original samples are preserved.",
 '- The tested nonlocal heavy-atom screen found no pairs below 2 Å in the refined display frames.','',
 '## Renderer comparison','',
 '| Engine | First frame | Warm median | Settings |','|---|---:|---:|---|']
for name in ('BLENDER_WORKBENCH','BLENDER_EEVEE','CYCLES'):
 x=eng[name];lines.append(f"| {name} | {x['first_s']:.3f} s | {x['warm_median_s']:.3f} s | "+('32 samples, OptiX, denoising' if name=='CYCLES' else '16 samples' if name=='BLENDER_EEVEE' else 'Studio shading')+' |')
lines += ['', 'Same 960 × 540 scene, camera and four frames. Workbench uses studio shading. EEVEE and Cycles use scene lighting. Timings are local measurements and include a small sample of warm frames.',
 f"Peak observed system-wide GPU memory was {bench['peak_system_gpu_mib_observed']} MiB. Other processes may contribute.",'',
 '## Review decisions','',
 '| Review finding | Change | Remaining limit |','|---|---|---|',
 '| Motion hard to distinguish | Fixed camera, colored domains and linker boundaries, orthogonal views | Cα display splines omit side chains and secondary-structure assignment |',
 '| Smooth morph conceals geometry problems | Plot of a selected backbone bond and restrained display midpoints | Interpolation is a model, and the screen excludes hydrogens, ligands, disulfides and nonstandard bonds |',
 '| Folding time and contacts unclear | Source-time labels, sequence-colored Cα sites and reference contact map | One selected trajectory segment does not establish a folding rate |',
 '| Controller regions hard to identify | Saved ProteinBlender controller transforms applied to a color-coded Cα trace with pivot markers | Display reconstruction does not validate linker mechanics |',
 '| Rotor phase unclear | Fixed axis, phase ticks and distance graph | Schematic tangency only, no forces or chemistry |',
 '| Membrane obscures protein | Muted lipids and a foreground instance cutaway | Orientation is inferred and lipids are schematic |',
 '| Renderer profiles confounded | Matched scene and resolution, original EXR pixel checks and crops | Engine lighting differs and camera motion prevents direct noise estimation |',
 '| ProDy and OpenMM motion difficult to see | Mode animation with stated amplitude and 5× OpenMM displacement display | Mode timing is illustrative and OpenMM spans only 0.2 ps |',
 '| Large assembly framing | Wider camera envelope and chain colors | Static 4,999-site selection, camera motion only |','',
 '## Evidence and limits','',
 '- `data/geometry-screen.json` and `data/refinement.json` record the display screen and midpoint decisions.',
 '- `benchmark/benchmark.json` records timing and system-wide GPU sampling.',
 f"- `exr_review/exr-inspection.json` records finite-value checks for {len(exr['frames'])} original 1920 × 1080 linear EXRs. The crop sheet uses AgX display conversion.",
 '- `deliverables/validation.json` records video decoding, dimensions, frame count and nonblank checks.',
 '- Screens are diagnostic. The modeled AdK path has no demonstrated biological kinetics or energetic validation.',
 '- Visual sampling covers selected frames. Human artistic approval and full scientific validation remain open.',
 '- Myosin stepping, ATP synthesis, transcription and translation remain outside these Pass 1 improvements.',
 '', '## Sources','',
 '4AKE and 1AKE chain A provide AdK endpoints. DIMS samples use the existing F03 fixture. Chignolin uses the attributed Iida dataset and 5AWL reference. Ubiquitin uses 1UBQ and the saved OpenMM trajectory. The assembly uses the existing 8H9T selection. See the parent repository DATA_SOURCES.md and release attachments for attribution and original data.','']
(b/'VISUAL_IMPROVEMENTS.md').write_text('\n'.join(lines),encoding='utf-8')
print('Wrote report and EXR crop sheet')
