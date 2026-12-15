# Pass 1 coverage and capability matrix

The [final catalogue](test-catalogue.json) records the exact commands, outputs and status for run 20261215-165840-629601. IDs below are the catalogue's check names. The [targeted repeat](targeted-repeat-run.json) supplies the corrected scene and rig checks. Historical logs remain in the baseline and external evidence directory.

| Plan ID | Result | Final evidence and scope |
|---|---|---|
| T01 | Passed | blender_workbench, saved_scene_rotation and saved_scene_inventory. Headless rotating object and saved scene. |
| T02 | Passed | workbench_encode, workbench_probe, workbench_decode and benchmark_workbench_encode. Geometry-first output. |
| T03 | Passed | molecular_benchmark, benchmark_eevee_encode and benchmark_eevee_decode. Lighting and material preview. |
| T04 | Passed | molecular_benchmark, production_segment, production_segment_review and benchmark_cycles_decode. RTX 3060 OptiX, denoising and 24 consecutive 1080p EXRs. |
| T05 | Passed | molecular_nodes_ubiquitin, molecular_nodes_mmcif, adk_deposited_md and openmm_trajectory_playback. Targeted F02 replay adds a 47-frame external trajectory and saved-scene verification. |
| T06 | Passed with limits | proteinblender_domain, saved_scene_domains and targeted controller-check. Independent controls and saved poses verified. Linker geometry remains unconstrained. |
| T07 | Passed with limits | proteinblender_morphsets and proteinblender_morphset_decode. Compatible NMR models demonstrate the native morphset. The F02 path is independently modeled. |
| T08 | Passed with limits | gala_scene, gala_annotated and gala_membrane. The membrane is schematic and protein orientation is inferred. |
| T09 | Passed with limits | amadeus_doctor, amadeus_lint, amadeus_smoke, amadeus_build, amadeus_preview, amadeus_motion, amadeus_render and amadeus_challenges_render. Targeted smoke passed. The earlier full upstream smoke lacked an ART model. |
| T10 | Passed with limits | proteinmotion, proteinmotion_conformational_motion, proteinmotion_f03, proteinmotion_hinge and proteinmotion_cycle. The hinge uses a custom selection and does not constrain linker geometry. |
| T10a | Passed with limits | mechanical_repeating_cycle and mechanical_cycle_decode. Two 48-frame schematic periods and contact/phase checks. No molecular forces are modeled. |
| T11 | Passed | science_trajectory_alignment, trajectory_csv and f03_prepare. Same F03 topology and 24 ordered samples, with 98 readable frames. |
| T12 | Passed | science_trajectory_alignment and trajectory_csv. Matched aligned Cα RMSD cross-check with MDAnalysis. |
| T13 | Passed with limits | prody_modes. Five ANM modes from 76 Cα sites. Amplitude and timing are illustrative. |
| T14 | Passed with limits | openmm_cpu, openmm_cuda_ubiquitin and openmm_platform_check. Actual platforms recorded. Short simulation only. |
| T15 | Passed | biopython_and_adk_morph and fixture_inventory. Local PDB/mmCIF and chain mapping. |
| T16 | Passed | science_trajectory_alignment, adk_relaxed_validate and targeted science-validation. Synthetic alignment and independent coordinate checks. |
| T17 | Passed | chimerax_alignment and chimerax_comparison_image. Local noncommercial installation and headless comparison. |
| T18 | Passed with limits | cellpack_spheres and cellpack_geometry_check. 585 centers in the original box, zero overlapping pairs, 155 surface crossings. Padding by 20 nm per side contained the displayed spheres. |
| T19a | Passed | molviewspec_serialization. Valid serialized molecular specification. |
| T19b | Passed with limits | molstories_author and molstories_viewer. Two camera states and annotation in the locally served viewer. |
| T20a | Passed | simularium_conversion. Synthetic 24-point trajectory and coordinate checks. |
| T20b | Passed with limits | simularium_viewer and simularium_viewer_decode. Hosted viewer requires network access. |
| T21 | Passed | workbench_encode, workbench_probe, workbench_decode, lossless_encode and video_audit. Audio-free video and lossless intermediate checks. |
| T22 | Passed | pytest_utilities and targeted unit-check and sampling-check. |
| T23 | Excluded by scope | BioExplorer deployment was reviewed and deferred. Revisit for a concrete multiscale limitation. No runtime pass claimed. |
| T24 | Excluded by scope | Goo would address cell mechanics. It is outside the initial molecular test scope. |
| T25 | Excluded by scope | MCell/CellBlender would address mechanistic reaction–diffusion. No such test was selected. |
| T26 | Passed | nodebpy_databpy and nodebpy_databpy_reopen_animation. Saved node tree and 24-frame parameter animation. |
| T27 | Passed | nodebpy_databpy and databpy_reopen. Position/attribute round trip checked at 1e-6 Blender units. |

## Motion capabilities

| Candidate | Domain hinge | State transition | Trajectory playback | Repeat/contact |
|---|---|---|---|---|
| Molecular Nodes | Custom selection or external coordinates | F02 custom constrained path displayed and exported | Tested F03, OpenMM and F02 | No native contact controller established |
| ProteinBlender | Two measured independent controllers | Native compatible NMR morphset | Nested Molecular Nodes capability requires separate profile assessment | Independent rotations demonstrated, linker constraints absent |
| AmadeusBio | Custom 212-heavy-atom challenge | Scripted morph helper | F03 challenge | Repeating challenge, contact not established |
| ProteinMotion | Scripted pivot and selection | Scripted mapped morph | F03 challenge | Repeated rotation, contact not established |
| Gala | Scene setup and annotations | Not evaluated as a morph solver | Not evaluated as a trajectory engine | Membrane context only |
| Standalone Blender rotor | Schematic arm | Not applicable | Not applicable | Two 48-frame periods, seam and 0.48-unit tangent contact checked |

The strongest F02 path was prepared by the custom constrained scripts. Molecular Nodes loaded, displayed and exported it. The standalone rotor's contact result does not transfer to the other candidates.

## Outstanding review

All 41 unique video hashes received first, middle and last frame inspection. All 188 frames of the four corrected clips were inspected in sequence sheets. Continuous normal-speed human review and artistic approval remain unrecorded. The [corrected frame mapping](corrected-frames/mapping.json) and [sampled review mapping](visual-review/mapping.json) identify the exact media reviewed.
