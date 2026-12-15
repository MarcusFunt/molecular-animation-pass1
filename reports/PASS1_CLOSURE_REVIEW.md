# Pass 1 closure review

## Decision and scope

**Decision — Complete with documented limitations.** The evaluation covers independent tools and diagnostic scenes. It does not certify the physical accuracy of a future molecular motor animation. Pass 2 was not started.

The preserved baseline is `41eb8731e5348d553ad8cec5c228871b38692045`. Corrections were developed in a separate local worktree on branch `pass1-closure-20261215`. The first correction commit was `d400322beb1dd833c71d57b83853b925d3500313`. The final documentation and evidence commit contains this review. The full independent catalogue ran in a separate staged workspace under run `20261215-165840-629601`. Its recorded input fingerprints describe the exact staged inputs. The targeted closure runner separately verified the corrected scenes and numerical checks. The final staged source snapshot matched all 126 candidate Python and JavaScript/TypeScript source files after line-ending normalization. The earlier staged run is retained under initial-staged.

The original `pass1` workspace and its historical runs were preserved. All changes remain local. The detailed logs, saved scenes, numbered frames and full fingerprints are in `D:\projects\molecular-animation\pass1-closure-runs\20261215-closure-1533` on Marcus Computer. Paths in the catalogue use symbolic roots to avoid exposing account names. The original evidence is retained in that directory.

## Evidence map

| Evidence | Contents |
|---|---|
| [Test catalogue](closure-20261215/test-catalogue.json) | Fresh staged run IDs, commands, results, log hashes, output hashes and limitations |
| [Coverage and capabilities](closure-20261215/coverage-and-capabilities.md) | T01–T27 and cross-candidate motion roles |
| [Benchmark review](closure-20261215/benchmark-review.md) | Matched scene settings, production and larger assembly measurements |
| [Run summary](closure-20261215/run-summary.json) | Counts, source-snapshot differences and resource observations |
| [Scientific checks](closure-20261215/scientific-validation.json) | Independent source-to-display and geometry checks |
| [Source audit](closure-20261215/scientific-source-audit.json) | F01–F06 hashes and F02/F06 source recomputation |
| [Camera replay](closure-20261215/assembly-reopen.json) | Evaluated saved camera transforms |
| [Controller replay](closure-20261215/control-check.json) | Controller isolation, keyed poses and boundary distances |
| [Rig extraction check](closure-20261215/rig-display-validation.json) | Display distances compared with independently evaluated geometry |
| [Targeted repeat](closure-20261215/targeted-repeat-run.json) | End-to-end closure runner, including corrected extraction |
| [Visual inventory](closure-20261215/visual-inventory.json) | Video hashes, historical dispositions and review scope |
| [Sampled video review](closure-20261215/visual-review/mapping.json) | First, middle and last frames for all 41 unique videos, with sheet hashes |
| [Corrected frame review](closure-20261215/corrected-frames/mapping.json) | All 188 decoded frames across the four corrected clips |
| [Final source snapshot](closure-20261215/final-source-snapshot.json) | Normalized source hashes for the final catalogue |
| [Distribution review](closure-20261215/license-and-distribution.md) | Attribution and unresolved redistribution questions |
| [Distribution scan](closure-20261215/distribution-audit.json) | Local text-pattern and license-file inventory |
| [Molecular Nodes replay](closure-20261215/f02-reopen-check.json) | Saved trajectory replay over 47 frames |
| [Media checks](closure-20261215/output-verification.json) | Additional controller and F02 video decode and frame checks |
| [Media checks](closure-20261215/media-validation.json) | OpenMM and assembly native frames, stream data and hashes |
| [Benchmarks](closure-20261215/) | Fresh renderer measurements, reproduction records and their limitations |
| [Installation lock](../manifests/portable-install-lock.json) | Recorded package versions, lock hashes, repository commits and profile versions |
| [Fixture provenance](../manifests/fixture-provenance.json) | Source identities, hashes, mapping and terms |
| [Previous evidence](PASS1_EVIDENCE.md) | Historical run and conditional decisions |
| [Visual outputs](../visual_improvements/deliverables/) | Corrected review videos and endpoint sheets |

The fresh full catalogue contains 1 not_verified, 143 passed. A passing process is evidence for its listed operation and checks only. Human artistic approval remains unrecorded. The fresh catalogue is complemented by the targeted correction tests below.

## Corrections and regression evidence

### OpenMM display

The previous display interpolation added the penultimate coordinate array to the final endpoint. This created a large final jump. The replacement resampler preserves endpoints and handles translation consistently. The independent validator reloads the DCD and topology, aligns with a separate SciPy implementation, verifies atom identity and units, and reconstructs every displayed coordinate.

The source contains 10 frames and 76 Cα sites. The display has 47 frames and uses 5× displacement for visibility. Maximum coordinate disagreement was 1.28 × 10⁻¹³ Å. The largest display step was 0.09296 Å and the final step was 0.08597 Å. The underlying simulation covers 100 steps or 0.2 ps. Display timing is stretched. This is a short simulation example and cannot establish folding or a reaction mechanism.

The corrected [video](../visual_improvements/deliverables/openmm_amplified.mp4) and [sheet](../visual_improvements/deliverables/openmm_amplified_sheet.png) were encoded at 1280 × 720, 24 fps and 47 frames. The native sequence is 960 × 540. The complete encoded stream decoded successfully.

### Saved assembly orbit

The old saved scene had a static camera despite a moving rendered sequence. The corrected scene keys both position and orientation across 47 frames. A fresh Blender process reopened the file and evaluated every frame. Maximum position and angle errors were zero at the recorded precision, and endpoint separation was 68.27 Blender units. A static-camera negative control failed the intended orbit check.

The [assembly video](../visual_improvements/deliverables/assembly_orbit.mp4) shows a camera orbit around 4,999 selected Cα sites from ATP synthase assembly 8H9T. The structure is static. No proton transfer, rotor dynamics or ATP synthesis is simulated.

### F02 and ProteinBlender

F02 uses chain A of experimental 4AKE and 1AKE. The source audit matched 1,651 shared heavy atoms and aligned 146 core Cα sites. Core RMSD was 1.975 Å. The measured NMP and LID displacements after alignment were approximately 11.23 Å and 15.58 Å. The display preserves 24 modeled source samples and inserts 23 intermediate samples. A 47-frame Molecular Nodes trajectory was loaded, rendered and reopened. Reopened coordinate error stayed below 2 × 10⁻⁵ Blender units.

The independent screen covered 855 backbone bonds and nonlocal heavy pairs below 2 Å. Maximum relative backbone change was 4.87%, with zero flagged bond frames and zero screened nonlocal pairs below 2 Å. The maximum adjacent Cα displacement was 1.565 Å. Four linker peptide boundaries were inspected in the source audit. The screen omits hydrogens, ligands and nonstandard bonds. Two inserted midpoints reached the 600-iteration optimizer limit. Their post-screen passed, and optimizer convergence is not established. This is a constrained illustrative path between experimental endpoints. It is not a measured transition trajectory or a validated kinetic model.

The [F02 Molecular Nodes video](../visual_improvements/deliverables/f02_molecularnodes.mp4) uses coordinates modeled outside Molecular Nodes. Molecular Nodes performed trajectory playback and rendering. Its native morph solver was not tested. Cα spheres carry no reliable secondary-structure assignment. The source scene and DCD remain together in the external evidence directory and can be regenerated by the runbook.

ProteinBlender controller tests evaluated actual geometry-node point clouds. Moving controller 1 affected only domain 1, and moving controller 2 affected only domain 2. Saved keyframes and pivots survived reopening. Across the 24 source frames, Cα distances at boundaries 29–30 and 59–60 ranged approximately 3.735–3.959 Å and 3.226–3.765 Å. These boundaries were unconstrained, and Cα distances alone do not establish peptide integrity. The [controller video](../visual_improvements/deliverables/proteinblender_controllers.mp4) labels the pivots and plots the boundary distances. Independent rigging is useful for focused art direction, with geometry validation still required.

### Validation and restart behavior

The regression tests cover old endpoint summation, translation equivariance, nonfinite coordinates, atom order, empty viewports, abrupt seams, misleading summary metrics, invalid video metadata and altered evidence. The runner fingerprints source files, fixtures, relevant profiles, executables, environment values and output expectations. Reuse requires an unchanged fingerprint plus valid log and output hashes. Unknown older schemas rerun. `--rerun` forces selected tests to run again. A new run directory preserves prior evidence.

Source inventory is deliberately broad. Changes to an unrelated fixture can invalidate more tests than necessary. This costs time and protects against accidental reuse. It is still necessary to review external services, GPU drivers and any untracked inputs when interpreting repeatability.

## Installation and compatibility

| Component | Observed scope |
|---|---|
| Blender 5.2.4 LTS | Python 3.13.13, headless Workbench, EEVEE and Cycles with OptiX on RTX 3060 |
| Molecular Nodes 520.2.0 | PDB, mmCIF, trajectories and saved F02 playback |
| ProteinBlender 1.3.1 | Separate profile, independent controllers and morphsets |
| Gala 0.3.0 | Separate profile with Molecular Nodes, annotation and schematic membrane |
| nodebpy 520.27.0 and databpy 0.9.0 | Supplied in Molecular Nodes profile, node animation and attribute round trip |
| Python scientific environments | Pinned Windows x64 environments, external to Blender |
| ProteinMotion | Independent Vulkan rendering and video export |
| AmadeusBio | Independent pipeline commands and challenge cases in the fresh catalogue |
| ChimeraX 1.13 | Headless alignment in a separately installed, noncommercial profile |
| MolViewSpec and MolViewStories | Serialized scene and locally served viewer |
| Simularium | Synthetic conversion and hosted viewer, dependent on network access |
| cellPACK | Small packing example and geometry check |
| FFmpeg and ffprobe | Encode, probe, decode and lossless intermediate check |

The ProteinBlender profile also contains a nested older Molecular Nodes copy. The test does not establish that all extensions can safely coexist in one profile. Preserve separate profiles until coexistence is explicitly tested. The Blender extension reconstruction used a deterministic snapshot of the installed Molecular Nodes extension. That is not an independently verified official release archive. A fresh Python science environment passed `uv pip check` after online synchronization. The initial offline attempt lacked cached wheels. The isolated pnpm install used the frozen lock and disabled install scripts. No system Python or GPU driver was upgraded.

## Scientific fixtures and reuse

| Fixture | Source and interpretation |
|---|---|
| F01 | 1UBQ experimental ubiquitin, PDB and mmCIF parsing and normal-mode tests |
| F02 | 4AKE and 1AKE chain A, experimental endpoints and modeled intermediate path |
| F03 | MDAnalysisTests AdK DIMS trajectory and matching topology, 98 readable frames and 24 ordered samples |
| F04 | 4ZG4 myosin Vc chain B, single structural state and illustrative motion only |
| F05 | 8H9T assembly 1, static ATP synthase structure and camera orbit |
| F06 | Shinji Iida Chignolin v0.2, one selected 0–15 ns event from frames 0–150, sampled at 24 points |
| Gala | 1C3W protein in a schematic membrane |

F06 contains ten Cα sites. The selected event goes from 8.35 Å to 1.54 Å aligned RMSD and from 0 to 10 of 12 reference contacts. These metrics describe one selected event. They do not establish a general folding rate. The source audit recomputed the stored values and verified the source hashes, including the large archive.

The fixture register records sources and attribution. Chignolin is listed under CC BY 4.0 at its [Zenodo deposit](https://zenodo.org/records/6349893). Keep the citation and attribution with derived outputs. Review the MDAnalysisTests fixture terms before public redistribution. ChimeraX is subject to the [UCSF license](https://github.com/RBVI/ChimeraX/blob/develop/License.md), including noncommercial restrictions. Acceptance for personal use does not authorize redistribution. No ChimeraX installer or large scientific archive is included in this worktree. BioScape remains excluded pending a reuse decision. Review the applicable license for each extension, video and dataset before any public release.

## Visual review

The corrected OpenMM, assembly and controller clips and the F02 playback were inspected using endpoint and intermediate frame views, contact sheets and decoded samples. The sequential corrected-frame sheets cover all 47 decoded frames of each corrected clip. The sampled video inventory covers 41 unique hashes across 55 paths. The display subject remains visible in the checked native frames. The orbit changes the view of the static assembly. The controller pivots are displayed with labels and the boundary plot is explicitly unconstrained. F02 uses a sparse Cα representation, which is suitable for checking motion and less informative for surface appearance.

The review was performed by the assistant using first, middle and last frames of all unique videos and sequential decoded sheets for every corrected clip. The final targeted runner completed successfully after the rig extraction correction. The video sheets in the inventory distinguish historical evidence from freshly inspected outputs. Continuous normal-speed human review and artistic sign-off have not been recorded. The automated nonempty-viewport test cannot judge aesthetic quality or verify a biological mechanism. Historical linear interpolation and static-camera outputs must not be used as evidence for the corrected claims. Historical JSON records were redacted for account-home paths. Original hashes and redacted hashes are recorded in [the redaction register](closure-20261215/historical-redaction.json), with unredacted copies kept outside Git.

## Renderer measurements

| Profile | Resolution | Frames | First frame | Warm median |
|---|---:|---:|---:|---:|
| BLENDER_WORKBENCH | 640 × 360 | 48 | 0.726 s | 0.039 s |
| BLENDER_EEVEE | 960 × 540 | 48 | 0.343 s | 0.177 s |
| CYCLES | 1920 × 1080 | 3 | 5.004 s | 4.843 s |

Observed system-wide GPU peak 11460 MiB. Blender working-set peak 3200 MiB. The production segment has separate measurements in the evidence directory.

The molecular benchmark used a 1UBQ cartoon and camera orbit. The engines used different resolutions and sample counts, so the results compare operational profiles rather than equal-quality renders. First-frame setup and shader compilation matter. GPU memory is sampled system-wide using nvidia-smi, and includes other applications. Blender working set is a separate process measurement. Results are provisional for this machine and scene. The tested Cycles device was RTX 3060 OptiX, with CPU and CUDA disabled in that profile.

## Reproduction and recovery

Use a fresh output directory and keep the original workspace intact. The portable closure runner requires the existing data root, a compatible Blender executable, isolated profiles containing the `pass1local` extensions, a science Python with the pinned packages, and FFmpeg and ffprobe on PATH. The saved ProteinBlender domain scene must come from the independent test. Verify available disk and GPU headroom first.

```powershell
$code = 'D:\projects\molecular-animation\pass1-closure-20261215'
$data = 'D:\projects\molecular-animation\pass1'
$python = 'D:\projects\molecular-animation\pass1-closure-runs\20261215-closure-1533\reproduction-science-online\venv\Scripts\python.exe'
$blender = 'D:\Apps\Blender-5.2.4\blender-5.2.4-windows-x64\blender.exe'
$out = 'D:\projects\molecular-animation\pass1-closure-runs\new-closure-run'
& $python -B "$code\tests\run_closure_checks.py" --data-root $data --output $out --blender $blender --science-python $python --mn-profile "$data\software\profiles\molecularnodes" --pb-profile "$data\software\profiles\proteinblender" --pb-scene "$data\tests\proteinblender_domain.blend" --dry-run
# Remove --dry-run after checking the printed paths.
```

The runner writes new evidence, logs each command, runs serially and stops its own test tree if the resource reserve is breached. Review `closure-run.json` and the output validators after a failure. Preserve the interrupted directory and use a new output directory for another closure run. The independent catalogue supports `--resume RUN_NAME` and repeated `--rerun TEST_ID` in a fully staged workspace. The runner validates prior fingerprints, logs and outputs before reusing a pass.

Recreate a Python environment with `tests/reproduce_python.py` using the matching interpreter and a lock in `manifests`. Recreate an isolated Molecular Nodes profile with `tests/reproduce_blender_profile.py` and a verified archive or a local installed snapshot. Version locks do not pin wheel hashes. Do not copy a pnpm junction tree into a new workspace. Install the pinned pnpm version and use `pnpm install --frozen-lockfile --ignore-scripts` in an isolated checkout of MolViewStories. Keep the installation logs. The final staged run used this procedure with the pinned pnpm version and frozen lock.

## Conditional decisions and remaining risks

BioExplorer, Goo and MCell/CellBlender were deferred or excluded in the original scope. No runtime pass is claimed for them. Revisit BioExplorer for a specific multiscale limitation, Goo for cell deformation and MCell for mechanistic reaction–diffusion. Molecular Maya and Houdini remain outside the selected toolchain.

cellPACK's center-based example can place spheres across the bounding faces. The final check found 585 centers inside the original box and zero overlapping pairs. A total of 155 spheres crossed the original faces. Padding by 20 nm per side contained the displayed spheres. Use radius-aware bounds for strict containment. See [the geometry record](closure-20261215/cellpack-geometry.json).

The user still needs to make any artistic approval decision. The text-pattern distribution scan found no remaining credential-pattern or account-home matches after historical redaction. Binary metadata and unresolved rights still require review before publication. A publication audit is required before distributing third-party material whose reuse terms are unresolved. The local snapshot is adequate for the demonstrated reproduction scope, with official archive verification still desirable. The final catalogue ran against a source snapshot matching the candidate. The targeted runner passed end to end using the corrected extraction and new helpers. The run summary records the matched source snapshot and the earlier staged differences remain under initial-staged.

## Gate decisions

| Gate | Result | Rationale |
|---|---|---|
| G01 Baseline | Passed | Baseline revision, isolated branch and preserved evidence are recorded. |
| G02 OpenMM | Passed | Independent coordinate, endpoint, translation and continuity checks plus corrected video. |
| G03 Scene replay | Passed | Reopened orbit matches the saved specification at all 47 frames. |
| G04 Validation | Passed | Independent recomputation and negative controls detect the known defects. |
| G05 Resume | Passed | Changed inputs, logs and outputs invalidate reuse in regression tests. |
| G06 Real motion | Passed with limits | F02 experimental endpoints, modeled path, geometry screen and Molecular Nodes replay verified. Kinetics and optimizer convergence are unproven. |
| G07 Repetition | Passed with limits | Two-cycle illustrative rotor with phase and seam checks. |
| G08 Tool coverage | Passed with limits | Every selected tool has a fresh result or a documented limitation. Conditional exclusions remain explicit. |
| G09 Scientific data | Passed with limits | F01–F06 provenance, mapping, units and exclusions are recorded. |
| G10 Rendering | Passed with limits | Workbench, EEVEE and OptiX measured with scene and device details. |
| G11 Visual review | Partial | Sequential technical frame review recorded. Continuous normal-speed human review and artistic approval remain open. |
| G12 Reproduction | Passed with limits | Isolated science, Molecular Nodes and pnpm reproduction demonstrated for the stated scope. |
| G13 Licensing | Passed with limits | Distribution inventory, redaction and known restrictions recorded. Redistribution questions remain open. |
| G14 Report | Passed | Fresh catalogue, compatibility, benchmarks and this decision are linked. |
| G15 Boundary | Passed | No Pass 2 integration or biological production shots were started. |

## Recommended roles for a future pass

Use Blender and Molecular Nodes for structure import and scene construction. Consider ProteinBlender for independently controlled domains with explicit linker checks. Use MDAnalysis and MDTraj for trajectory analysis, SciPy for numerical checks, OpenMM for short simulations and ProDy for illustrative collective modes. Evaluate the specialized viewers for communication and AmadeusBio and ProteinMotion for reference workflows. Choose Workbench for rapid geometry checks, EEVEE for visual previews and Cycles with verified OptiX for quality-first renders. Any shared architecture, reusable motor system and the requested biological previews require a separate explicit request.

**Stop boundary** — this report ends the current evaluation. Pass 2 remains unstarted.
