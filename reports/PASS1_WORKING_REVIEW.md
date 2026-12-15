# Molecular Animation Lab — Pass 1 working review

Status: **INCOMPLETE**. This report records verified findings as of this run and is not the completed Pass 1 report. No Pass 2 integration was started.

## Machine and environments
Windows 11; RTX 3060 12 GiB; Blender 5.2.4 LTS; isolated tool profiles under software/profiles and Python environments under environments. Exact Python package locks and repository commit IDs are in manifests. Existing parent project was preserved. See PLAN.md and CHECKPOINT.md.

## Results and limitations

| Area | Observed result | Remaining work |
|---|---|---|
| Blender Workbench | 24 frame procedural test, ffmpeg encode; 640×360 H.264, 24 frames at 24 fps. | Inspect full animation and independent artifact checks. |
| Benchmark | Six-frame simple sphere, 640×360, warm medians: Workbench 0.0197 s, EEVEE 0.0978 s, Cycles/OptiX 0.661 s (16 samples). See benchmarks/renderer-results.json. | This is not a molecular scene, production resolution, 128-sample render, VRAM benchmark, or full production comparison. EEVEE and Cycles rendered white because test material lacked a shader node; do not infer color reproduction. |
| Molecular Nodes | Ubiquitin PDB imports and renders, and a 24-frame CA-only AdK interpolation renders to renders/adk_morph.mp4. Source 4AKE/1AKE, not measured intermediate motion. First and last frames inspected; first version clipped, retry framed better but spheres do not show bonds/linkers. | Verify mmCIF import, trajectory playback, visual motion across all consecutive frames, all-atom clashes and linkers, and render quality. |
| ProteinBlender | Add-on enables in its isolated profile. | No rig, domain or morphset motion test; cannot infer usability. |
| Blender Gala | Add-on enables in its isolated profile. | No scene, lighting or annotation output verified. |
| ProteinMotion | 24-frame ubiquitin rotation at 640×360; RTX 3060 Vulkan + h264_nvenc reported. Python UTF-8 mode required to avoid Windows cp1252 shader decode error. First frame inspected: centred green ribbon. | Rotation is not conformational motion. Review full clip and run domain/morph/trajectory tests. |
| nodebpy and databpy | Inside Molecular Nodes profile, created a Blender object from arrays; named ids round-tripped, and a node tree with two nodes and one link was saved. Initial is_modifier argument failed due to API mismatch; retry passed. | Independent animated output, position checks and save/reopen still outstanding. |
| MDAnalysis / MDTraj | Both loaded 98 AdK DCD frames and produced distance and RMSD results. DCD header claims 500 but file size contains 98; both tools yielded 98. | Determine original file/header provenance; avoid claiming 500 frames. |
| Biopython | 1UBQ PDB/mmCIF atom, residue and chain counts agree. | Independent verification of mappings. |
| NumPy/SciPy | Synthetic alignment error 3.33e-16. | Additional interpolation validation. |
| ProDy | Five ANM modes from 76 C-alpha atoms; mode vector and report saved. | Qualitative motion review. Normal modes are modelled motions. |
| OpenMM | CPU two-particle bond test; separate CUDA installation test computed forces within tolerance across Reference, CPU, CUDA, OpenCL. | Force-field molecular simulation and trajectory output remain. |
| cellPACK | After locking numcodecs<0.16 and numpy<2, spheres-in-a-box example exited 0 and wrote a .simularium file. | Check object count, spatial bounds, overlap and viewer playback. |
| AmadeusBio | Doctor checks passed, GPU recognized; full smoke exited 1 because an art-rna AlphaFold model file is absent. | Test a documented self-contained shot with preview, motion analysis and render; do not claim pipeline is incompatible based solely on missing data. |
| FFmpeg | 24-frame H.264 output and ffprobe metadata. | Explicit decoding, intermediate and complete playback inspection. |
| MolViewSpec, MolViewStories, Simularium viewer | Environments/repository are present where previously recorded. | No substantive independent test or visual playback confirmed. |
| ChimeraX | Not verified. | Establish installation, license and independent test. |
| BioExplorer, Goo, MCell, BioScape, Maya/Houdini | Conditional; not validated in this run. | Document scope/exclusion/installation findings. |

## Essential unresolved acceptance gates
- Inspect complete consecutive frames of real-protein transition; quantify linker, domain, and collision checks with matching all-atom topology. Current CA-only visual does not satisfy this.
- Test ProteinBlender puppets/morphsets, domain control and scriptability, Gala scene, ProteinMotion conformational movement, actual trajectory playback, and repeated mechanical motion.
- Perform molecular-scene preview and production benchmarks, including resource use, first/warm frame times and actual render device; assess render quality visually.
- Test every installed major tool independently, including package helpers, Simularium playback and web tools. Record all failure and exclusion reasons.
- Verify all requested assets and licensing, including a real verified folding-event segment.
- Deliver final report and stop; Pass 2 needs separate user request.

## Source and artifacts
PLAN.md contains the full test matrix and stop condition. Tests, detailed logs, clips, manifests and benchmark data live beneath D:\projects\molecular-animation\pass1. This document distinguishes an installed or enabled package from a verified functional and scientific result.

## Additional OpenMM result
A short ubiquitin simulation ran on CUDA using amber14-all.xml with implicit/gbn2.xml, 100 steps at 0.002 ps. The run saved ten frames to assets/1ubq_openmm_short.dcd and a matching topology PDB. Potential energy was finite (-12302.39 kJ/mol); reports/openmm-ubiquitin.json and logs/openmm-ubiquitin.log contain details. This is a functional force-field test, not a folding simulation; trajectory playback remains to be tested.

## Additional independent motion tests
- Molecular Nodes loaded assets/1ubq_openmm_topology.pdb and assets/1ubq_openmm_short.dcd and rendered ten frames to renders/openmm_trajectory. The first and tenth images differ in pixels (bounding box 228,49–416,275). The first frame was visually inspected: a small but visible atom-sphere molecule. This tests basic trajectory playback, not folding; ten frames are fewer than the general 24-frame goal because the source trajectory has ten.
- ProteinBlender imported the deposited 4AKE structure with its public import operator, split chain A into three residue domains including 30–59, created a single-domain puppet and scripted rotation across 24 frames; scene in tests/proteinblender_domain.blend. First render accidentally showed only Blender's default cube; after removing the cube, the 24-frame rerender displayed the protein. First and last frames were inspected; a local region changes (pixel-difference bounding box 272,200–343,259), but motion is subtle at 640x360 and domain colors, flexible linkers, structural deformation and all-atom clashes were not reviewed. The controller exercise animated a single domain; independent multi-domain control, pivot precision, morphsets and scientific mechanisms remain unverified. These are illustrative keyframes, not observed motor motion. Code: tests/proteinblender_domain.py and proteinblender_domain_render.py; logs: proteinblender-domain*.log.

## Gala scene test
Blender Gala enabled with Molecular Nodes in its isolated profile. Its publication_setup(m, preset='figure') ran on local 1UBQ, and produced tests/gala_ubiquitin.blend and renders/gala_ubiquitin.png using EEVEE; exit 0. Visual inspection shows a pink molecular cartoon on a dark/transparent background with the molecule clipped at the top and bottom; automatic framing requires adjustment for this scene. Annotation, measurements, membrane and animation were not tested. See tests/gala_test.py and logs/gala-test.log. A HIP library warning was logged; EEVEE render still completed and it does not establish a HIP failure relevant to this NVIDIA device.

## AdK additional peptide-bond screening
A separate numerical check matched 1,656 heavy atoms between 4AKE and 1AKE and screened 213 backbone C–N peptide bonds over 24 linearly interpolated states after core alignment. Maximum intermediate C–N distance was 1.362 Å; none exceeded 2.0 Å or increased over 20% from the starting distance. This does not inspect all covalent bonds, side chains, excluded atoms, domain clashes, or physical validity. This numerical heavy-atom interpolation is not the same as rendering the previously generated CA-only trajectory. Results: reports/adk_heavy_atom_metrics.json; script: tests/adk_heavy_atom_metrics.py.
