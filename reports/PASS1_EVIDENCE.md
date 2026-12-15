> Historical baseline. See [the closure review](PASS1_CLOSURE_REVIEW.md) for current evidence and limitations.

# Pass 1 evidence index

Run: 20261215-115735. Each linked log corresponds to a recorded check in the run report.

| Plan ID | Tool | Recorded result | Evidence and limitations |
|---|---|---|---|
| T01 | Blender procedural animation | passed | Headless scene and 24 numbered frames; Workbench rotation also exercised here. [blender_workbench](../runs/20261215-115735/logs/blender_workbench.log) |
| T02 | Workbench | passed | Geometry-first sequence and video; limited shader appearance. [blender_workbench](../runs/20261215-115735/logs/blender_workbench.log) [workbench_encode](../runs/20261215-115735/logs/workbench_encode.log) [workbench_probe](../runs/20261215-115735/logs/workbench_probe.log) [workbench_decode](../runs/20261215-115735/logs/workbench_decode.log) |
| T03 | EEVEE | passed | Materials and lights; molecular 48-frame preview. [render_benchmark](../runs/20261215-115735/logs/render_benchmark.log) [molecular_benchmark](../runs/20261215-115735/logs/molecular_benchmark.log) [benchmark_eevee_encode](../runs/20261215-115735/logs/benchmark_eevee_encode.log) [benchmark_eevee_probe](../runs/20261215-115735/logs/benchmark_eevee_probe.log) [benchmark_eevee_decode](../runs/20261215-115735/logs/benchmark_eevee_decode.log) |
| T04 | Cycles / OptiX | passed | Explicit OptiX device; 24 consecutive 1080p EXR frames. [render_benchmark](../runs/20261215-115735/logs/render_benchmark.log) [production_segment](../runs/20261215-115735/logs/production_segment.log) [production_segment_review](../runs/20261215-115735/logs/production_segment_review.log) [benchmark_cycles_encode](../runs/20261215-115735/logs/benchmark_cycles_encode.log) [benchmark_cycles_probe](../runs/20261215-115735/logs/benchmark_cycles_probe.log) [benchmark_cycles_decode](../runs/20261215-115735/logs/benchmark_cycles_decode.log) |
| T05 | Molecular Nodes | passed | PDB/mmCIF, scripted transitions and ordered trajectory playback. [molecular_nodes_ubiquitin](../runs/20261215-115735/logs/molecular_nodes_ubiquitin.log) [molecular_nodes_mmcif](../runs/20261215-115735/logs/molecular_nodes_mmcif.log) [adk_relaxed_motion](../runs/20261215-115735/logs/adk_relaxed_motion.log) [adk_deposited_md](../runs/20261215-115735/logs/adk_deposited_md.log) [openmm_trajectory_playback](../runs/20261215-115735/logs/openmm_trajectory_playback.log) |
| T06 | ProteinBlender puppets | passed | Two domain controllers, saved keyframes and reopen check. [proteinblender_domain](../runs/20261215-115735/logs/proteinblender_domain.log) [proteinblender_domain_render](../runs/20261215-115735/logs/proteinblender_domain_render.log) [saved_scene_domains](../runs/20261215-115735/logs/saved_scene_domains.log) |
| T07 | ProteinBlender morphsets | passed | Mapped NMR model example. Small gray beads limit visual interpretation. [proteinblender_morphsets](../runs/20261215-115735/logs/proteinblender_morphsets.log) [proteinblender_morphset_render](../runs/20261215-115735/logs/proteinblender_morphset_render.log) [proteinblender_morphset_decode](../runs/20261215-115735/logs/proteinblender_morphset_decode.log) |
| T08 | Blender Gala | passed | Lighting, labels and schematic membrane in isolated profile; scale adapted. [gala_scene](../runs/20261215-115735/logs/gala_scene.log) [gala_annotated](../runs/20261215-115735/logs/gala_annotated.log) [gala_membrane](../runs/20261215-115735/logs/gala_membrane.log) |
| T09 | AmadeusBio | passed | Targeted channelrhodopsin run plus upstream morph, timeline and mesh helper challenges. Full upstream smoke previously lacked an ART model. [amadeus_doctor](../runs/20261215-115735/logs/amadeus_doctor.log) [amadeus_lint](../runs/20261215-115735/logs/amadeus_lint.log) [amadeus_smoke](../runs/20261215-115735/logs/amadeus_smoke.log) [amadeus_build](../runs/20261215-115735/logs/amadeus_build.log) [amadeus_preview](../runs/20261215-115735/logs/amadeus_preview.log) [amadeus_motion](../runs/20261215-115735/logs/amadeus_motion.log) [amadeus_render](../runs/20261215-115735/logs/amadeus_render.log) [amadeus_channelrhodopsin_decode](../runs/20261215-115735/logs/amadeus_channelrhodopsin_decode.log) [amadeus_challenges_prepare](../runs/20261215-115735/logs/amadeus_challenges_prepare.log) [amadeus_challenges_render](../runs/20261215-115735/logs/amadeus_challenges_render.log) [amadeus_hinge_decode](../runs/20261215-115735/logs/amadeus_hinge_decode.log) [amadeus_morph_decode](../runs/20261215-115735/logs/amadeus_morph_decode.log) [amadeus_f03_decode](../runs/20261215-115735/logs/amadeus_f03_decode.log) [amadeus_cycle_decode](../runs/20261215-115735/logs/amadeus_cycle_decode.log) |
| T10 | ProteinMotion | passed | Rotation and mapped AdK morph, plus independent F03 playback, test-specific hinge and repeated rotation. [proteinmotion](../runs/20261215-115735/logs/proteinmotion.log) [proteinmotion_conformational_motion](../runs/20261215-115735/logs/proteinmotion_conformational_motion.log) [proteinmotion_morph_decode](../runs/20261215-115735/logs/proteinmotion_morph_decode.log) [proteinmotion_f03_prepare](../runs/20261215-115735/logs/proteinmotion_f03_prepare.log) [proteinmotion_f03](../runs/20261215-115735/logs/proteinmotion_f03.log) [proteinmotion_hinge](../runs/20261215-115735/logs/proteinmotion_hinge.log) [proteinmotion_cycle](../runs/20261215-115735/logs/proteinmotion_cycle.log) |
| T10a | Repeating mechanism | passed | 96 frames, two 48-frame periods, four phases and a contact check. Illustrative rotor. [mechanical_repeating_cycle](../runs/20261215-115735/logs/mechanical_repeating_cycle.log) [mechanical_cycle_encode](../runs/20261215-115735/logs/mechanical_cycle_encode.log) [mechanical_cycle_probe](../runs/20261215-115735/logs/mechanical_cycle_probe.log) [mechanical_cycle_decode](../runs/20261215-115735/logs/mechanical_cycle_decode.log) |
| T11 | MDAnalysis | passed | 98 readable DIMS frames, indexed distance output and 24-frame mapping. [science_trajectory_alignment](../runs/20261215-115735/logs/science_trajectory_alignment.log) [trajectory_csv](../runs/20261215-115735/logs/trajectory_csv.log) [f03_prepare](../runs/20261215-115735/logs/f03_prepare.log) |
| T12 | MDTraj | passed | Aligned C-alpha RMSD on the same input; agreement with MDAnalysis checked. [science_trajectory_alignment](../runs/20261215-115735/logs/science_trajectory_alignment.log) [trajectory_csv](../runs/20261215-115735/logs/trajectory_csv.log) |
| T13 | ProDy | passed | Five ANM modes from 76 C-alpha positions; displacement vector exported. [prody_modes](../runs/20261215-115735/logs/prody_modes.log) |
| T14 | OpenMM | passed | CPU and CUDA separately exercised; CUDA ubiquitin run wrote ten frames. [openmm_cpu](../runs/20261215-115735/logs/openmm_cpu.log) [openmm_cuda_ubiquitin](../runs/20261215-115735/logs/openmm_cuda_ubiquitin.log) [openmm_platform_check](../runs/20261215-115735/logs/openmm_platform_check.log) [openmm_trajectory_playback](../runs/20261215-115735/logs/openmm_trajectory_playback.log) |
| T15 | Biopython | passed | PDB/mmCIF parsing and chain/residue mapping. [biopython_and_adk_morph](../runs/20261215-115735/logs/biopython_and_adk_morph.log) |
| T16 | NumPy / SciPy | passed | Known synthetic rigid alignment, plus numerical checks used in the transition. [science_trajectory_alignment](../runs/20261215-115735/logs/science_trajectory_alignment.log) [adk_relaxed_validate](../runs/20261215-115735/logs/adk_relaxed_validate.log) |
| T17 | ChimeraX | passed | Headless alignment and labelled image from aligned coordinates. [chimerax_alignment](../runs/20261215-115735/logs/chimerax_alignment.log) [chimerax_comparison_image](../runs/20261215-115735/logs/chimerax_comparison_image.log) |
| T18 | cellPACK | passed | 585 centers inside box, no overlapping pairs; 155 spheres cross original faces. Surface containment is partial. [cellpack_spheres](../runs/20261215-115735/logs/cellpack_spheres.log) [cellpack_geometry_check](../runs/20261215-115735/logs/cellpack_geometry_check.log) |
| T19a | MolViewSpec | passed | Local specification serialized and parsed; presentation checked with MolViewStories. [molviewspec_serialization](../runs/20261215-115735/logs/molviewspec_serialization.log) |
| T19b | MolViewStories | passed | Two camera states and annotation; local viewer advanced successfully. [molstories_author](../runs/20261215-115735/logs/molstories_author.log) [molstories_viewer](../runs/20261215-115735/logs/molstories_viewer.log) [molstories_viewer_decode](../runs/20261215-115735/logs/molstories_viewer_decode.log) |
| T20a | SimulariumIO | passed | Synthetic trajectory exported with 24 time points. [simularium_conversion](../runs/20261215-115735/logs/simularium_conversion.log) |
| T20b | Simularium viewer | passed | Hosted viewer advanced through the synthetic trajectory; network required. [simularium_viewer](../runs/20261215-115735/logs/simularium_viewer.log) [simularium_viewer_decode](../runs/20261215-115735/logs/simularium_viewer_decode.log) |
| T21 | FFmpeg / ffprobe | passed | H.264 review copies, audio-free checks, decode audit and lossless FFV1 frame comparison. [workbench_encode](../runs/20261215-115735/logs/workbench_encode.log) [workbench_probe](../runs/20261215-115735/logs/workbench_probe.log) [workbench_decode](../runs/20261215-115735/logs/workbench_decode.log) [lossless_encode](../runs/20261215-115735/logs/lossless_encode.log) [video_audit](../runs/20261215-115735/logs/video_audit.log) |
| T22 | Python tooling | passed | Unit and configuration tests, environment inventory and numerical utility checks. [pytest_utilities](../runs/20261215-115735/logs/pytest_utilities.log) [installation_manifest](../runs/20261215-115735/logs/installation_manifest.log) [science_trajectory_alignment](../runs/20261215-115735/logs/science_trajectory_alignment.log) |
| T23 | BioExplorer | Deferred / excluded | Deferred after deployment review. No installation or runtime test; see CONDITIONAL_DECISIONS.md.  |
| T24 | Goo | Deferred / excluded | Excluded from selected molecular-motion tests. No runtime test.  |
| T25 | MCell / CellBlender | Deferred / excluded | Excluded from current reaction–diffusion scope. No runtime test.  |
| T26 | nodebpy | passed | Saved node tree and 24-frame parameter animation. [nodebpy_databpy](../runs/20261215-115735/logs/nodebpy_databpy.log) [nodebpy_databpy_reopen_animation](../runs/20261215-115735/logs/nodebpy_databpy_reopen_animation.log) [nodebpy_animation_decode](../runs/20261215-115735/logs/nodebpy_animation_decode.log) |
| T27 | databpy | passed | Named attributes and position round trip, tolerance 1e-6, save/reopen and diagnostic image. [nodebpy_databpy](../runs/20261215-115735/logs/nodebpy_databpy.log) [databpy_reopen](../runs/20261215-115735/logs/databpy_reopen.log) |

## Additional required checks

| Check | Result |
|---|---|
| fixture_inventory | passed |
| fixture_scale | passed |
| large_molecular_benchmark | passed |
| molecular_benchmark | passed |
| production_segment | passed |
| adk_relaxed_prepare | passed |
| adk_relaxed_validate | passed |
| folding_geometry_check | passed |
| chignolin_segment | passed |
| cellpack_geometry_check | passed |
| capture_licenses | passed |
| visual_review_montage | passed |
| visual_contact_sheets | passed |
| video_audit | passed |
| human_visual_approval | not_verified |

## Interpretation

Passed means the recorded execution and artifact checks passed. It does not certify a biological mechanism or imply human artistic approval. Conditional exclusions and partial capability findings remain as documented. See PASS1_FINAL_REVIEW.md for visual observations, performance and recommendations.

Index checks missing: 0.
