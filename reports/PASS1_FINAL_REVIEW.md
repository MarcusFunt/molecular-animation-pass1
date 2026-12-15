> Historical baseline. See [the closure review](PASS1_CLOSURE_REVIEW.md) for current evidence and limitations.

# Molecular Machinery Animation Framework — Pass 1 final review



**Date:** 15 December 2026

**Workspace:** `D:\projects\molecular-animation\pass1`

**Scope:** Independent tool installation, testing, inspection and recommendations. Pass 2 has not started.

**Run:** `runs\20261215-115735`

**Result:** 145 automated checks passed. Human visual approval remains unverified. Conditional tools were reviewed for scope and are documented separately.



## Executive summary



The installed toolchain can produce scripted molecular scenes, render and encode motion, inspect structures and trajectories, and run short GPU molecular dynamics. The strongest candidate for the future scene and rendering environment is Blender with Molecular Nodes. ProteinBlender provides useful domain puppets and morphsets in an isolated compatible profile. Its saved controllers can be driven from Python, although visual clarity and chemically coherent linkers need further work. nodebpy and databpy work for the tested node and array operations inside the installed Molecular Nodes profile.



The most important finding is that a straight interpolation of two real protein structures can produce serious bond distortion. The initial adenylate-kinase interpolation flagged 1,879 bond-frames. A separate constrained test reduced the screened standard heavy-atom bond flags to zero across 24 frames. This is a useful engineering example of endpoint-informed motion, with no evidence that the computed path is the biological pathway.



Workbench is the fastest tested geometry preview. EEVEE provides a useful lighting and material preview. Cycles with OptiX completed a 24-frame 1080p production segment on the RTX 3060. The benchmark scenes are deliberately limited, so their times should be measured again on future shots.



The test clips are diagnostic examples. They do not constitute finished myosin, ATP synthase, transcription, translation or mitochondrial animations. The real motor structure and a simplified periodic mechanism were tested separately. The user's own artistic approval has not been recorded.



## Evidence and location guide



| Artifact | Contents |

|---|---|

| `runs\20261215-115735\REPORT.md` | Automated test-by-test outcomes |

| `runs\20261215-115735\results.json` | Commands, status and per-check evidence |

| `runs\20261215-115735\logs` | Test logs |

| `runs\20261215-115735\videos` | 26 encoded review clips |

| `reports\PASS1_EVIDENCE.md` | Coverage by plan test ID and run status |

| `reports\visual_review` and `reports\review_sheets` | Representative and consecutive-frame inspection sheets |

| `reports\video-audit.json` | Decoded video dimensions, duration, frame counts and motion checks |

| `benchmarks\molecular-benchmark.json` | Small molecular scene timings |

| `benchmarks\molecular-production-segment.json` | 24 consecutive production frames |

| `benchmarks\large-molecular-benchmark.json` | Larger assembly timings and resource observations |

| `manifests\install-manifest.yaml` | Versions, profile paths, sources, commits and environment inventory |

| `manifests\*.lock.txt` | Resolved dependency versions |

| `manifests\license-register.json` | License metadata and repository license evidence |

| `reports\CONDITIONAL_DECISIONS.md` | Scope decisions and deferred tools |



The workspace follows the user's requested project location. Test scenes and generated sequences remain separate. Earlier working reviews and run snapshots are retained for diagnosis.



## Installation and compatibility



Blender 5.2.4 LTS was tested with its bundled Python 3.13.13. The existing Blender executable at `D:\Apps\Blender-5.2.4\blender-5.2.4-windows-x64\blender.exe` was preserved. Blender extension configurations are isolated under `software\profiles`. Separate scientific environments and lock files are under `environments` and `manifests`. Git, uv, Node, FFmpeg and ffprobe were verified using the paths in the manifest.



| Profile or tool | Observed result |

|---|---|

| Molecular Nodes 520.2.0 | PDB and mmCIF import, geometry, animation and trajectory playback worked in the tested profile. The installed package API differs from some newer source examples. |

| ProteinBlender 1.3.1 | Two scripted domain controllers and an NMR-model morphset saved and reopened. Tested with the isolated extension profile and its Molecular Nodes dependency. Bundled older Molecular Nodes material is retained separately. |

| Blender Gala 0.3.0 | Molecular scene, lighting, labels and a schematic membrane test passed in its own profile. The test required a scale adjustment for Molecular Nodes 520. |

| nodebpy 520.27.0 and databpy 0.9.0 | Used the copies exposed by the installed Molecular Nodes profile. Saved node tree and 24-frame parameter animation; array position round-trip error was zero at tolerance 1e-6 after reopening. Newer upstream manifests may require newer versions. |

| AmadeusBio | Doctor, lint, targeted smoke, build, preview, motion and render checks passed for the selected channelrhodopsin example. The full upstream smoke previously encountered a missing ART model. |

| ProteinMotion | Scripted rotation, highlighting/camera motion and a conformational example exported successfully using its own rendering backend. Vulkan/NVENC were reported on this machine. |

| ChimeraX 1.13 | Official Windows installer was extracted into the lab's user-space directory after the installer prompt cleared. The headless alignment CLI worked. Personal/academic noncommercial license acceptance was explicitly authorized. |

| Scientific and web environments | Separate environments and lock files record the tested Python packages. OpenMM CUDA and CPU were exercised separately. MolViewStories used a local development server; Simularium playback used the hosted viewer. |



Compatibility applies to the recorded builds and tested operations. A successful isolated profile does not establish that all extensions can coexist in one production profile. The tested Molecular Nodes scale convention required explicit conversion in the Gala membrane vignette. No system Python or graphics driver upgrade was required.



## Scientific fixtures and provenance



| Fixture | Source and use | Evidence and limits |

|---|---|---|

| F01 | Ubiquitin, PDB 1UBQ, local PDB and mmCIF | Experimental structure, used for import, rendering, numerical analysis and a short OpenMM test. Structure files contain components such as waters that need separate handling. |

| F02 | E. coli adenylate kinase, 4AKE open and 1AKE inhibitor-bound | Matched chain A endpoints. Core alignment, scripted interpolations and constrained optimization were tested. Ligands and unsupported atoms are excluded from the heavy-atom screen. |

| F03 | MDAnalysisTests `adk.psf` and `adk_dims.dcd` | 98 readable DIMS frames. The DCD header reports more frames than the file contains. This is a transition-path simulation and should not be interpreted as unbiased equilibrium dynamics. |

| F04 | Myosin Vc, 4ZG4, chain B | 712 C-alpha sites used for an illustrative local rotation. A single structure does not establish a walking cycle. |

| F05 | Human ATP synthase, 8H9T biological assembly 1 | 38,255 atom rows and 4,999 C-alpha sites in the reduced rendering. Used for scaling. The benchmark is a camera orbit, without simulated ATP chemistry or rotor mechanics. |

| F06 | Shinji Iida, Chignolin.zip, Zenodo v0.2, DOI 10.5281/zenodo.6349893 | Published archive MD5 8db494d229df84635853811c2fb1d0be; source lists CC BY 4.0. Used matching `nvt_prod_2.tpr` and `nvt_prod_2.xtc`, sampled chronologically from frames 0–150. |



Structure hashes are in `manifests\fixture-sha256.csv` and `manifests\8h9t-assembly-sha256.txt`. The folding archive checksum is in `manifests\chignolin-md5.txt`. The source and frame selection are recorded in `reports\chignolin-segment.json`. Check the source records and the license register before redistributing assets.



## Motion and structural review



### Adenylate kinase



The initial straight-line heavy-atom interpolation produced 1,879 flagged bond-frames under the 20% bond-change or 2 Å screen. It is retained as a cautionary example. The constrained test uses domain rotation targets and numerical bond, angle and short-distance restraints. Its 24 frames contain 1,651 matched heavy atoms and 1,675 screened standard bonds. The maximum relative bond change was 7.67%, with zero flagged bond-frames and zero screened nonlocal pairs under 2 Å. The largest adjacent C-alpha displacement was 3.077 Å and the largest selected adjacent linker displacement was 1.309 Å. The endpoint linker displacement reached 10.042 Å.



The screen excludes hydrogens, ligands, disulfides and other nonstandard bonds. The nonlocal screen excludes nearby residues. These thresholds do not test all possible steric, energetic or biological constraints. The rendered C-alpha view is sparse and the motion is subtle. The constrained pathway is modelled, with experimentally determined endpoints.



See `reports\adk-covalent-screen.json`, `reports\adk-relaxed-validation.json` and `runs\20261215-115735\videos\adk_relaxed_motion.mp4`.



### Folding trajectory



The chignolin segment uses genuine simulation coordinates in chronological order. A triclinic minimum-image reconstruction and alignment to 5AWL chain A were applied. The sampled interval spans approximately 0–15 ns and is compressed into one second of review video. C-alpha RMSD to the reference changed from about 8.35 Å to 1.54 Å, and the fraction of reference C-alpha contacts under 8 Å rose from 0 to about 0.83. Reference contacts exclude near sequence neighbors.



The visible chain compacts into a native-like arrangement. The diagnostic uses ten C-alpha beads, so side-chain packing and chemical detail are absent. This is one sampled event, not a folding-rate estimate or evidence of a universal pathway. No reverse playback or stitched intermediate was used.



### Domain motion and mechanical repetition



ProteinBlender's two controller transforms changed independently and survived scene reopening. The morphset test uses compatible NMR models of ubiquitin from 1D3Z. In the rendered clips the small gray beads make articulation difficult to see. Use domain colors, a larger subject and explicit linker representations in any future production shot. The morphset interpolates between models and does not establish a measured pathway.



A separate illustrative rotor test rendered two 48-frame cycles at 24 fps. The boundary pose matrix error was approximately 3.5e-7, and the contact distance was 0.48 Blender units, matching the sum of the contact radii. Contact, departure, opposite and approach phases are identified. The endpoint is evaluated for the seam and omitted from the rendered loop to avoid a held duplicate. The clip shows a simple rotary contact, with no claim of myosin or ATP synthase chemistry.



The 4ZG4 test shows a small local rotation in a real myosin Vc structure. The motion is visually subtle and arbitrary. It cannot establish coordinated stepping, and myosin II was not independently animated in Pass 1.



### Trajectories, modes and simulation



MDAnalysis and MDTraj loaded the same 98 DIMS frames. Their aligned C-alpha RMSD values agreed to approximately 4.23e-5 Å. The trajectory playback retains ordered source frames. ProDy exported five ANM modes from 76 C-alpha positions. These modes are modelled collective displacements and provide no independent mechanistic validation.



OpenMM ran 100 CUDA steps at 0.002 ps using `amber14-all.xml` and `implicit/gbn2.xml` for ubiquitin. It wrote ten frames and a finite potential energy of about -12140.35 kJ/mol. The short trajectory tests initialization, integration, output and playback. It is not a folding experiment. A separate CPU test also passed.



## Visual review



Representative frames and consecutive-frame sheets were inspected for framing, legibility, motion, contacts and visible artifacts. The main clips were also sampled across their duration using video inspection. The additional ProteinMotion clips were inspected through six-frame sheets. The automated audit decoded every encoded review clip and verified nonconstant frames, frame rates, dimensions and absence of audio. Pixel differences alone cannot establish motion quality.



| Output | Observed visual result |

|---|---|

| `adk_relaxed_motion.mp4` | Centered gray C-alpha view, subtle transition. Domain identity and linkers are hard to read at review size. |

| `adk_morph.mp4` | Visually smooth bead transition, but the original linear heavy-atom screen exposed substantial distortion. Do not use it as a physical path. |

| `chignolin_folding.mp4` | Colored bead chain moves from extended to compact. It communicates shape change clearly at the cost of atomic detail. |

| `mechanical_cycle.mp4` | Clear simple contact and separation over two cycles. It tests periodic control and seam behavior only. |

| `proteinblender_domain.mp4`, `proteinblender_morphset.mp4` | Motion is present but small and low contrast. Better domain styling is needed. |

| `proteinmotion.mp4`, `proteinmotion_morph.mp4` | Distinct rotation and conformational examples exported. Selection and rendering work through the independent backend. |

| `amadeus_channelrhodopsin.mp4` | Richer membrane scene with a central blue protein and surrounding particles. Subtle movement is difficult to separate from camera and scene effects. |

| `benchmark_workbench.mp4` | Fast readable geometry with limited material appearance. |

| `benchmark_eevee.mp4` | Lighting and material preview is more informative for scene composition. |

| `benchmark_cycles.mp4` | 1080p production segment has smoother shading and more detailed appearance. Review MP4 is tone-mapped from the EXR workflow. |

| `nodebpy_animation.mp4` | Clear procedural geometry size change. This tests node control, not a biological mechanism. |

| `molstories_viewer.mp4`, `simularium_viewer.mp4` | Browser playback advanced. MolViewStories displayed distinct camera states and annotations; Simularium displayed small moving synthetic agents. |

| `F04_illustrative.mp4`, `openmm_trajectory.mp4` | Real structure or simulated coordinates are visible, with small motion. No complete motor or folding mechanism is demonstrated. |



Gala's saved stills show a legible annotation and a schematic membrane around an experimental protein. The membrane test used 1C3W and 364 schematic lipid instances with inferred orientation. The ChimeraX comparison image labels aligned C-alpha traces; it was generated from actual ChimeraX alignment coordinates because the headless CLI lacked a graphics context. The cellPACK example placed 585 nonoverlapping spheres, with 430 fully contained in the original box and 155 crossing a face. All centers were inside the box. A 20-unit display margin contains the spheres. This example does not guarantee surface containment in the unpadded box.



**Human review:** Not verified. The user's approval of artistic quality and full-speed playback is outstanding. The available review used sampled video frames and sequential sheets. It does not substitute for a human watching every clip at normal speed. The scientific limitations above remain relevant even if the visuals are approved.



### Additional ProteinMotion challenge tests



The F03 test converted the 24 ordered DIMS samples to a multi-model PDB with 3,341 protein atoms and played them through ProteinMotion. The visible cartoon changes subtly. A test-specific Python hinge rotated 212 selected atoms about a C-alpha pivot. The maximum change in distance from the pivot was 0.00000191 Å, with a maximum displacement of 5.976 Å. The hinge does not constrain linkers and has no biological timing claim.



The backend also rendered two 48-frame rotations. Its boundary transform error was approximately 7.1e-15. The rotation test contains no receptor contact. The separate Blender rotor test provides the contact and seam checks. The three new videos and six-frame review sheets are in the run's videos directory and reports/visual_review respectively.



### Additional AmadeusBio module challenges



The upstream structure and morph modules matched a 212-heavy-atom domain of F02. The 24-frame constrained morph had a maximum bond deviation of 0.114 Å from the mean endpoint bond lengths under the upstream metric. This is an isolated domain test. Linkers and the full protein were not validated by this particular test.



A test-specific pivot rotation and two repeated rotations used the upstream timeline interpolation and Blender mesh helpers. The cycle boundary error was about 3.6e-15 Å. The cycle has no receptor contact. The separate Blender rotor supplies the contact check. F03 playback used 24 ordered samples and 214 C-alpha sites through the upstream absolute-shape-key helper. The bead views show motion clearly enough for diagnostics but lack molecular detail. These are module-level exercises and are separate from the documented channelrhodopsin pipeline run.



All four consecutive-frame sheets were inspected. The hinge and morph are subtle at the review scale. The F03 trajectory shows a larger shape change. The periodic test visibly repeats. Gala was assessed for scene setup and membranes, for which a motor controller is outside the tested role. Coverage remains limited to the specific demonstrations in PASS1_EVIDENCE.md.



## Renderer benchmarks



All timings are on the RTX 3060 workstation at 24 fps output. The small scene uses 1UBQ cartoon geometry and a camera orbit. Engine resolutions differ by design. Times include individual render calls, with the first frame separated from the warm median. Build times are recorded in the JSON files.



| Scene and engine | Resolution | Frames | First frame | Warm median | Total render |

|---|---:|---:|---:|---:|---:|

| 1UBQ Workbench | 640 × 360 | 48 | 0.665 s | 0.0365 s | 2.392 s |

| 1UBQ EEVEE | 960 × 540 | 48 | 0.312 s | 0.1685 s | 8.376 s |

| 1UBQ Cycles OptiX | 1920 × 1080 | 3 | 4.718 s | 4.955 s | 14.627 s |

| 1UBQ Cycles production segment | 1920 × 1080 | 24 | 4.884 s | 5.018 s | 120.309 s |

| 8H9T Workbench | 640 × 360 | 3 | 0.697 s | 0.0734 s | 0.844 s |

| 8H9T EEVEE | 960 × 540 | 3 | 0.301 s | 0.2308 s | 0.763 s |

| 8H9T Cycles OptiX | 1920 × 1080 | 3 | 5.490 s | 5.568 s | 16.626 s |



Cycles used 128 maximum samples, adaptive sampling, denoising and RGB half-float EXR, with AgX for the review transform. EEVEE used 32 render samples. Workbench used solid geometry shading. The OptiX device was enabled and CPU/CUDA alternatives disabled for the Cycles measurement. The 24-frame segment observed 2,123 MiB system-wide GPU use and 2,964 MiB Blender working set. The larger assembly run observed 2,203 MiB and 3,487 MiB respectively. GPU use was sampled with nvidia-smi every 0.5 seconds and includes other processes. Short spikes can be missed.



The large assembly used reduced C-alpha geometry. The figures do not predict performance of full-atom surfaces, dense membranes, depth of field, volumes or complex lighting. Cache state affects first-frame timings. The production segment's EXR masters and the review MP4 were retained. No full-length production shot was rendered.



## Tool recommendations for a separately authorized Pass 2



| Role | Recommendation | Remaining work |

|---|---|---|

| Scene construction and rendering | Blender plus Molecular Nodes | Freeze a compatible profile, test high-density scenes and confirm unit conversion. |

| Procedural node authoring | nodebpy and databpy where exposed by the selected Molecular Nodes release | Verify actual bundled versions before upgrading. Keep reusable scripts version-specific. |

| Domain rigging | ProteinBlender as a focused candidate | Improve visual selection, pivot and linker handling. Validate real mechanisms independently. |

| Scientific data | MDAnalysis and MDTraj for trajectory cross-checks, Biopython for structure parsing | Store mapping, units and frame provenance. ProDy is useful for exploratory modes. |

| Short simulation | OpenMM with explicit CUDA selection | Longer or more complex simulations need scientific setup, resources and validation. |

| Independent structure inspection | ChimeraX | Confirm license terms for future distribution or commercial use. |

| Look development | Gala as an optional source of scene techniques | Preserve compatible profiles and scale conventions. Review annotation and membrane styling per shot. |

| Alternative animation | ProteinMotion and AmadeusBio | Retain as independent references. Assess shot-specific workflow and dependencies before selecting a backend. |

| Web presentation | MolViewSpec and MolViewStories | Suitable for lightweight interactive explanation; local authoring and hosting need maintenance. |

| Simulation playback and packing | SimulariumIO and cellPACK when a shot needs them | Test real molecular trajectories and packing constraints at the required scale. |

| Encoding and diagnostics | FFmpeg, ffprobe and isolated Python test utilities | Keep image masters, checksums and command logs with every delivery. |



No integrated scene engine, shared renderer or reusable motor controller was built. The recommendations do not authorize Pass 2.



## Licensing and reuse



The license register records package metadata and repository license evidence where available. Metadata can be missing or ambiguous and should be checked against the exact release before reuse. Repository code, bundled example assets, third-party structures, and generated outputs can have different terms. The ChimeraX license was accepted for personal/academic noncommercial use with the user's authorization. The Chignolin source specifies attribution under CC BY 4.0. Retain the source citation with any derived presentation. BioScape's noncommercial restrictions were reviewed and its assets were not reused.



Conditional T23–T25 were not installed or tested. BioExplorer was deferred because the documented server/SDK deployment adds a separate service and its native Windows GPU behavior was unverified. Goo's cell mechanics and MCell/CellBlender's reaction-diffusion modeling were outside the selected molecular-motion tests. Molecular Maya and Houdini remain deferred pending a demonstrated need. See `reports\CONDITIONAL_DECISIONS.md`.



## Reproduction and recovery



Run from PowerShell on WORKSTATION with the existing isolated environments and installed tools:



~~~powershell

Set-Location 'D:\projects\molecular-animation\pass1'

.\environments\science\Scripts\python.exe -u .\tests\run_pass1.py

~~~



For a specific check in the recorded run, use the runner's resume option and the exact check ID from `results.json`:



~~~powershell

.\environments\science\Scripts\python.exe -u .\tests\run_pass1.py --resume 20261215-115735 --rerun databpy_reopen

~~~



A fresh run writes a new run directory. Resume preserves successful records and archives a snapshot before replacing selected results. Check the runner lock and process state before restarting. Avoid concurrent GPU-heavy tasks. The production benchmark writes EXR frames and requires sufficient disk space. Local web tests require their development servers and browser dependencies. The hosted Simularium viewer requires network access. Exact dependencies and source paths are in the manifest and lock files.



The runner exercises the installed toolchain. It does not reinstall packages from scratch. To rebuild an environment, use its recorded interpreter, source and lock file, and consult the installation logs before changing the isolated profile. Retain failure logs and any partial image sequences. The prior working review is preserved in `reports\PASS1_WORKING_REVIEW.md`.



## Completion and remaining limits



Pass 1's selected automated checks and artifact reviews have been executed. The recorded human visual-approval item remains unverified. Real biological motor stepping, chemical ATP formation, full transcription and translation cycles, and polished production shots remain future work. The initial linear interpolation failed its structural screen and is documented alongside the constrained replacement. The 8H9T benchmark uses a reduced representation and the cellPACK example has boundary crossings. These findings are part of the review.



Additional records are in `reports/PASS1_COMPATIBILITY.md` and `manifests/fixture-provenance.json`. The output index distinguishes passing tests from partial capabilities and conditional exclusions.



Stop here. Pass 2 requires an explicit user request.
