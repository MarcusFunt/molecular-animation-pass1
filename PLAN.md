# Molecular Machinery Animation Framework

## Detailed engineering, installation, testing and production plan

**Version:** 3.0  
**Date:** 15 December 2026  
**Status:** Proposed implementation plan; not executed as part of this document  
**Target computer:** WORKSTATION, Windows, NVIDIA RTX 3060 12 GB, Intel Core i5-13600K, 32 GB RAM  
**Proposed workspace:** `D:\MolecularAnimationLab`

This revision incorporates the detailed plan review and the execution-ready additions in sections 12–17: representative molecular-motion tests, explicit compatibility profiles, scientific provenance, fixture selection, comparable rendering benchmarks, resource controls, and a clear definition of completion. It preserves the original two-pass structure and its hard stop. The source text supplied for review ended partway through section 7.1; this document completes the plan without claiming to reproduce any unseen material.

---

## 1. Vision and scope

Build a scientifically grounded, highly automated, code-driven biological animation framework capable of producing visually compelling molecular machinery. The highest priority is **convincing, controllable molecular motion**, not simply rendering static protein structures or orbiting a camera around them.

The long-term ambition is the visual clarity, richness and production quality associated with polished molecular animation such as Clockwork, while honestly identifying which molecular structures and movements are observed, simulated, reconstructed or illustrative. This is a quality target, not a guarantee of matching a particular studio or work.

The eventual framework should support experimentally determined structures, molecular rigging, domain motion, transitions between states, repeating mechanical cycles, MD trajectories, folding datasets, molecular interactions, cellular environments, reusable Python scripts, and both fast previews and high-quality final rendering.

No single existing package is assumed to provide all these capabilities. Pass 1 evaluates tools; Pass 2, only if separately requested, selects and integrates them.

### 1.1 Intended biological subjects

1. **Myosin V:** coordinated movement of two motor heads along actin; separately identify binding, release, lever-arm motion and reconstructed transitions.
2. **Myosin II:** motor power stroke and its role in muscle contraction. Do not equate its mechanism with a myosin V walking cycle.
3. **ATP synthase:** proton-gradient-driven rotation, membrane-embedded and catalytic components, central rotor, stationary elements, and production of ATP from ADP and inorganic phosphate. Avoid suggesting that every depicted intermediate is experimentally observed.
4. **Protein folding:** show a folding event from a documented trajectory when available. Distinguish it from motion around an already folded state and from an illustrative interpolation.
5. **Transcription:** RNA polymerase, DNA, RNA production and appropriately sourced intermediate states.
6. **Translation:** ribosome, mRNA, tRNA movements and growing polypeptide.
7. **DNA and chromosomes:** DNA, nucleosomes, replication and higher-order organization, with scale and uncertainty made clear.
8. **Mitochondria:** inner membrane, cristae, electron transport, proton gradients and ATP synthesis.
9. **General interactions:** binding, unbinding, domain movement and membrane-associated machinery.

Sperm swimming and navigation are outside the initial scope. Fertilization or membrane fusion may be considered later without requiring a navigation simulation.

---

## 2. Authorization and development boundaries

### 2.1 Pass 1: install, test, review, stop

Pass 1 is the only pass authorized by this plan for initial execution. Creating or approving this document does not itself constitute an instruction to start installing software.

Sequence:

1. Inspect the machine and prepare isolated locations.
2. Attempt installation of all selected mandatory tools and dependencies. Carry out only minimal installation smoke checks during this stage.
3. Record any tools that cannot be installed; continue with the remaining tools rather than allowing one failure to block the rest.
4. Select and document test fixtures and create an independent test for each installed major tool.
5. Execute tests; inspect both outputs and diagnostics.
6. Evaluate motion quality, scientific provenance, automation, compatibility, visual quality, performance and practical limitations.
7. Deliver the report and outputs. **Stop.**

Dependency-level combinations necessary to test a tool are permitted, for example Molecular Nodes within Blender or ProteinBlender with its required Molecular Nodes version. Common source files and shared benchmark criteria are permitted. Independent tests may use small local scripts, fixtures and test-specific settings.

Pass 1 must not create a common application, shared animation engine, common scene specification, integrated molecular motor framework or shared preview/production rendering system. It may benchmark individual renderers and recommend a future architecture.

### 2.2 Pass 2: integrate and produce — separately authorized

A complete Pass 1 report, including architecture recommendations, does **not** authorize Pass 2. Begin only when the user explicitly requests it after Pass 1. Then select tools, design a common architecture, develop reusable molecular-motion controllers, integrate data and rendering, and produce the requested initial biological previews. Any test-specific prototype from Pass 1 requires review before reuse.

---

## 3. Machine inspection, resource controls and isolation

### 3.1 Preflight

Before installation, inspect and record:

- Windows version, GPU model, installed NVIDIA driver, current GPU use and available RAM.
- Available disk space on the workspace volume and any temporary/download volume.
- Existing Blender versions, profiles and extensions; existing Python, Git, FFmpeg and Node installations.
- Existing relevant project environments and any running workloads that could be disrupted.
- Whether relevant official distributions, source repositories, data repositories and required package registries are reachable.
- Whether administrative privileges, WSL, Docker, external services or GPU driver changes would be required.

Prefer portable or per-user isolated installations. Preserve existing software, personal projects, configuration, files and running processes. Never automatically upgrade GPU drivers, unrelated packages or system Python. Use exact executable paths; do not rely on an arbitrary version on `PATH`. Do not change global environment variables persistently unless explicitly authorized and justified.

### 3.2 Resource budget

Before downloading or running heavy work, establish and record a configurable budget using actual free disk, available RAM, existing workloads and expected download sizes:

- Maximum downloads, cached assets and retained render outputs.
- Minimum free-space reserve on each affected volume.
- Per-installation and per-test time limits; allow an explicitly documented longer run when justified.
- Maximum concurrent GPU-heavy tasks: default **one**.
- Memory and VRAM observations and thresholds for pausing when reliable telemetry is available.
- Conditions for pausing if the desktop becomes unresponsive, free space approaches its reserve, or an active workload is affected.

Do not invent disk availability. Keep checkpoints and logs; stop or pause gracefully when a limit is reached. Never remove unrelated caches or files automatically. A crash or insufficient VRAM is an observed limitation of the tested scene and configuration, not proof the software is generally unusable. If exact peak memory cannot be measured, record the measurement method and limitation.

### 3.3 Isolation and reproducibility

- Separate Blender test profiles must isolate user settings, extension repositories and scripts as well as executable versions. Verify the supported isolation mechanism on the installed Blender build.
- Keep Blender's bundled Python separate from external interpreters. Query and log its actual version; do not assume it matches any other environment.
- Use each tool's documented, compatible Python version: Python 3.13 is a candidate for some environments, not a universal requirement. cellPACK documentation identifies Python 3.11 for its documented installation; verify the selected revision.
- Use per-tool virtual or conda environments as appropriate. Record environment manager, channels/indexes, interpreter build, package versions, lock or explicit dependency listing, and platform-specific constraints. An environment directory may use conda rather than `venv` where appropriate.
- Pin releases or commit hashes and record provenance, URLs, download hashes where feasible, licenses, and installation logs. Record both direct and resolved dependencies as practical.
- Prefer official release artifacts and documented sources; inspect third-party setup scripts before execution. Keep scientific datasets out of Git.
- Do not use the existing Python 3.14 project environment to force incompatible dependencies. Do not duplicate Blender extension libraries unnecessarily.
- Investigate WSL, Docker or commercial tools only if their requirement and benefits are documented. Do not force them as a workaround for every Windows incompatibility.

### 3.4 Proposed workspace

```text
D:\MolecularAnimationLab\
  software\blender\              # isolated releases and profiles
  software\python\               # isolated interpreters where needed
  software\utilities\
  repositories\                  # pinned independent checkouts
  environments\science\
  environments\openmm\
  environments\prody\
  environments\cellpack\
  environments\proteinmotion\
  environments\web-tools\
  environments\experimental\
  tests\                          # independent tool-specific tests
  assets\pdb\
  assets\trajectories\
  assets\test_models\
  renders\preview\
  renders\production\
  renders\comparisons\
  benchmarks\
  logs\
  reports\
  manifests\
```

These are independent test locations, not modules of a unified application. Adjust interpreter and profile layout to actual tool requirements; document deviations.

---

## 4. Selected tools and installation decisions

Record installation source, exact version or commit, operating-system requirements, license, environment, disk footprint and outcome for each tool. A tool is not considered compatible merely because it imports or launches.

### 4.1 Primary animation and rendering

1. **Blender 5.2 LTS** — main procedural geometry, animation and rendering candidate. Prefer a compatible 5.2 maintenance release; preserve existing installs. Query embedded Python. Verify headless operation and Workbench, EEVEE and Cycles rendering; verify whether the RTX 3060 can actually use OptiX. Source: https://www.blender.org/releases/5-2/
2. **Molecular Nodes** — molecular structures, representations, geometry nodes and trajectory playback. Select a 520.x release intended for Blender 5.2, pin it and test its actual API. Test local PDB/mmCIF, trajectories, materials, surfaces, Python and headless rendering. https://github.com/BradyAJohnston/MolecularNodes
3. **ProteinBlender** — primary candidate for puppets, domain animation, poses, morphsets, linkers and keyframes. Determine the version it expects, whether it bundles Molecular Nodes and whether it works headlessly. Use a separate compatible Blender profile if necessary. Test membrane features as documented. https://github.com/Animation-Lab/ProteinBlender
4. **Blender Gala** — evaluate scientific scene setup, lighting, materials, annotations, measurements and camera utilities. Verify any membrane-related capability instead of assuming it exists. Test separately in a documented compatible profile before any optional coexistence test. https://github.com/maomlab/blender_gala
5. **AmadeusBio Molecular Animation** — independently run documented example workflow and inspect the existing `doctor`, `lint`, `smoke`, `preview`, `motion`, rendering and output-check tools when available in the pinned revision. Distinguish documentation claims from verified results. Identify whether each motion comes from MD, interpolation, procedural rules or another source. https://github.com/AmadeusBio-ai/Molecular_Animation
6. **ProteinMotion** — test Python-defined molecular animation, selection, motion and export, using the rendering backend supported by the selected version. Record whether Blender is involved and which features belong to ProteinMotion versus its backend. https://github.com/pdpppd/proteinmotion

### 4.2 Scientific computation

7. **MDAnalysis** — trajectory loading, selection, alignment, frame extraction and analysis. https://github.com/MDAnalysis/mdanalysis
8. **MDTraj** — independent trajectory processing and RMSD comparison on the same input. https://github.com/mdtraj/mdtraj
9. **ProDy** — elastic-network and low-frequency normal-mode analysis in a compatible interpreter. Modes are modelled collective displacements, not proof of mechanism. https://github.com/prody/ProDy
10. **OpenMM** — short MD example, force-field and integrator checks; explicitly select and report the active platform. Install a supported CUDA backend separately if the selected distribution requires it; an import or installed NVIDIA GPU is not evidence of CUDA execution. Record fallback and any incompatibility. https://github.com/openmm/openmm
11. **Biopython** — PDB/mmCIF parsing and chain, model and residue inspection. https://github.com/biopython/biopython
12. **NumPy and SciPy** — numerical operations, alignment and interpolation. Supporting packages as required: PyYAML, Pydantic, pytest, Pillow or imageio, psutil, and a supported NVIDIA telemetry library if available. Pin compatible versions per environment.

### 4.3 Scientific inspection, scenes and supporting tools

13. **UCSF ChimeraX** — independent structure inspection, superposition and structural comparison. Verify platform, license and CLI capabilities for the intended use. https://www.rbvi.ucsf.edu/chimerax/
14. **cellPACK** — small bounded molecular packing test in its own supported environment; use a documented minimal example where feasible. https://github.com/mesoscope/cellpack
15. **MolViewSpec** — test authoring and validating a declarative molecular view specification. https://github.com/molstar/mol-view-spec
16. **MolViewStories** — separately test creation and playback of a small story, including camera states and annotations. Inspect frontend, CLI and backend requirements separately; record if Docker, Deno or a service is actually necessary. Do not install them blindly. https://github.com/molstar/mol-view-stories
17. **SimulariumIO and Simularium viewer** — separately test conversion and playback of a small synthetic trajectory; record whether playback uses the official online viewer or a local viewer and any connectivity constraints. https://github.com/simularium/simulariumio
18. **FFmpeg** — encode and inspect video and lossless or high-quality intermediates. https://ffmpeg.org/
19. **Git, uv, Python, pytest, Node.js and other environment tooling** — use verified existing installations or isolated versions where appropriate. Git LFS, build tools and Node tooling are conditional on genuine dependency needs.

### 4.4 Conditional candidates

- **Blue Brain BioExplorer:** investigate supported operating systems, build, GPU and API; install only if practical in isolation. If feasible, create a small multiscale demonstration. https://github.com/BlueBrain/BioExplorer
- **Goo:** test cell mechanics only if relevant to an approved scope. https://github.com/megasonlab/goo
- **MCell / CellBlender:** test only if reaction–diffusion simulation is needed. https://github.com/mcellteam/mcell and https://github.com/mcellteam/cellblender
- **BioScape:** investigate educational scene design and actual license restrictions before reuse. https://github.com/sldyns/bioscape
- **Molecular Maya and Houdini:** optional future investigation if a specific demonstrated gap warrants their added dependencies or cost.

Record each conditional candidate as selected, excluded by scope, incompatible, deferred or not yet verified, with a reason. Every tool actually selected for testing needs an installation record and independent test. A mandatory candidate that cannot be installed remains a documented failed or blocked attempt, not a silently omitted tool.

---

## 5. Compatibility matrix and fixture register

### 5.1 Blender and extensions

Before test execution, record exact builds and results in a matrix such as:

| Profile | Blender | Bundled Python | Molecular Nodes | ProteinBlender | Gala | Result |
|---|---|---|---|---|---|---|
| A | 5.2 LTS selected build | Measured | 520.x pinned | Off | Off | Test |
| B | Version required by ProteinBlender | Measured | Bundled/required version | Pinned | Off | Test |
| C | 5.2 or another documented compatible build | Measured | Compatible pinned release | Off | Pinned | Test |
| D | A documented combination | Measured | Pinned | Pinned | Optional | Test only if justified |

For each profile, verify executable and configuration paths, extension origin, namespace and dependency clashes, startup, headless behavior, saved-file reopen, and molecular scale. The Molecular Nodes 520 generation changed its scale convention; check actual behavior and record any conversion needed. Do not import content across profiles and assume consistent units. An optional coexistence test is a compatibility check, not a shared framework.

### 5.2 Fixture register

Use the specific preselected datasets in section 12; the table below describes their roles. Verify availability and terms at execution. Do not assume two structures can be morphed without mapping.

| Fixture | Purpose | Selection requirements |
|---|---|---|
| F01: static protein | Basic import | 1UBQ is a candidate; keep local PDB and mmCIF copies. |
| F02: compatible conformational states | Rigging and morphing | Two documented states of the same or demonstrably compatible protein; verify chain/residue mapping, missing regions and coordinates. |
| F03: small multi-frame trajectory | Playback and analysis | Real, documented trajectory plus matching topology; enough distinct frames to expose temporal changes; modest size. |
| F04: motor-like assembly | Repeating mechanical motion | Small documented protein-based assembly or clearly labelled simplified test rig with head, lever and track or rotary analogues. |
| F05: larger molecular assembly | Rendering and memory scaling | Documented assembly suitable for the machine's resource budget. |
| F06: folding event | Conditional folding assessment | Use only a documented trajectory containing a folding event; do not relabel an equilibrium trajectory or morph as folding. |

For every asset record accession or URL, source, citation, biological species and assembly when relevant, download date, file names, sizes, cryptographic hashes, license or reuse terms, topology, units, atom/frame counts, known limitations and reason for selection. If offline or licensing restrictions prevent acquisition, mark affected tests blocked and retain the evidence. Use the same input files for comparable tests wherever practical. Formats outside a tool's intended scope are not failures of that tool.

---

## 6. Pass 1 independent test cases

Each test produces a tangible output: animation, images, trajectory, structure, numerical result, specification or diagnostic report. An import alone is not a pass. Use pinned data and local files where possible. Record commands, environment, elapsed time, outputs and failures. GUI interaction is allowed if required, but measure and document manual steps separately from automated steps.

### 6.1 Four molecular-motion challenges

Apply each challenge to every animation candidate for which it is meaningful. Outcomes include supported, unsupported, partial, manual-only, blocked and not verified. Do not label an unattempted or out-of-scope feature as a failure.

- **A — Domain hinge:** animate identifiable domains around an explicit controllable pivot. Inspect structural coherence, attachment, pivot control and scripting.
- **B — State transition:** match and align compatible structures; show endpoints and consecutive intermediate frames. Document the interpolation method, correspondence and unsupported regions. Inspect distortions and collisions.
- **C — Trajectory playback:** load the actual frames of F03 with matching topology; show the same atoms/residues through time and verify frame ordering and motion. Identify any preprocessing.
- **D — Repeating mechanical motion:** create a small, independent test-specific head/lever/track or rotary cycle with controllable phases and a repeatable loop. This is a simplified mechanism test, not a reusable motor controller or a complete myosin or ATP synthase production. Label it illustrative unless supported by evidence.

### 6.2 Rendering and animation matrix

| ID | Tool | Independent test and tangible output |
|---|---|---|
| T01 | Blender | Script a rotating procedural object; save scene and headless image sequence. |
| T02 | Workbench | Render the T01 sequence using fast geometry-first settings; verify output and record limitations. |
| T03 | EEVEE | Render a small animated scene with materials, shadows and lights. |
| T04 | Cycles / OptiX | Render comparable scene with GPU path tracing and denoising; explicitly verify actual device. Report CPU fallback separately. |
| T05 | Molecular Nodes | Import local PDB and mmCIF, create geometry, render and test scripted selection/domain motion and trajectory playback where supported; save scripts, scene and clips. |
| T06 | ProteinBlender puppets | On a suitable protein or clearly labelled simplified assembly, animate two independently controlled domains; test pivots, keyframes, save/reopen and scripting. |
| T07 | ProteinBlender morphsets | Use mapped compatible states; show endpoints and intermediate frames; inspect structural and visual artifacts. |
| T08 | Blender Gala | Using its documented dependency profile, create a molecular scene with lighting, materials, camera and annotations; verify claimed membrane capability separately. |
| T09 | AmadeusBio | Run a documented example and available doctor, lint, smoke, preview, motion and rendering checks; review motion source, clips, diagnostics and manual steps. |
| T10 | ProteinMotion | Run a Python-defined animation with structure, selection, camera and actual geometry motion or trajectory if supported; identify rendering backend and save output. |
| T10a | Mechanical challenge | Independently exercise challenge D in a suitable candidate without building a shared engine; report cycle control and seam quality. |

For T06–T07 prioritize domain control, pivot scripting, reusable keyframes within the tool, conformational coherence, linker behavior, morph artifacts, automation and GUI dependence. A demonstration that only works after substantial manual preparation must say so.

### 6.3 Scientific computation matrix

| ID | Tool | Required result |
|---|---|---|
| T11 | MDAnalysis | Load F03, select atoms, report a time-dependent distance and verify frame count. |
| T12 | MDTraj | Load the same F03 topology and trajectory; calculate and export RMSD, specifying alignment and units. |
| T13 | ProDy | Calculate small-protein anisotropic-network modes, export displacement vectors and inspect whether displacements are qualitatively collective. Do not call them a validated mechanism. |
| T14 | OpenMM | Build and run a short example; output coordinates and finite-energy/force sanity checks. List platforms and record the selected one, device and fallback. |
| T15 | Biopython | Parse local PDB and mmCIF; compare chain, residue and model information with documented expectations. |
| T16 | NumPy / SciPy | Rigid-body alignment and interpolation on synthetic coordinates with known expected output. |
| T17 | ChimeraX | Align two compatible structures and produce a visual and numerical comparison. |

Record the force field, integrator, seed when applicable, timestep, temperature and simulation length in T14. A short test is not a full folding simulation.

### 6.4 Additional tool matrix

| ID | Tool | Required result |
|---|---|---|
| T18 | cellPACK | Pack a small collection of objects into a bounded volume; save the recipe and inspect placement. |
| T19a | MolViewSpec | Create and validate a local molecular view specification; inspect it in a compatible viewer. |
| T19b | MolViewStories | Make and play a small story with camera states and annotations; record frontend/backend and service requirements. |
| T20a | SimulariumIO | Convert a synthetic trajectory to a valid output file. |
| T20b | Simularium viewer | Open and play that output; record viewer location and any connectivity requirement. |
| T21 | FFmpeg / ffprobe | Encode PNG sequence, verify frame rate/duration, decode frames, and test a lossless or high-quality intermediate and audio-free output. |
| T22 | Python tooling | Run meaningful unit tests for test utilities and configuration validation; capture environment and version diagnostics. |
| T23 | BioExplorer | If selected and feasible, render an assembly and exercise its documented scripting API. |
| T24 | Goo | If selected, animate a simple deformable cell. |
| T25 | MCell | If selected, run a small diffusion/reaction example and inspect numerical output. |

For additional major installed tools add a test and installation record. Low-level transitive dependencies do not each require a separate biological demonstration; verify them through relevant tool tests and record them in the environment manifest.

---

## 7. Scientific integrity and provenance

### 7.1 Evidence classification

Record evidence **per component and per motion segment**, since one shot may combine several classes:

| Class | Meaning | Permitted interpretation |
|---|---|---|
| Experimental structure | Deposited structure from experiment | Supports the represented configuration within the source's resolution and limitations; it is not a movie. |
| Experimental endpoints with interpolation | Documented states connected by a morph | Endpoints have structural support; intermediate pathway is illustrative or modelled unless independently validated. |
| Molecular dynamics | Coordinates generated by a documented simulation | A simulation under stated conditions, not direct footage; record method and sampling limits. |
| Normal-mode model | Collective displacement from a model | An approximate model of possible motion, not proof of biological mechanism. |
| Mechanistic reconstruction | Animation assembled from research and modelled states | The depicted sequence can be evidence-informed while specific poses, timing and transitions remain uncertain. |
| Artistic motion | Exaggeration, secondary vibration or invented transition for clarity | Illustrative; identify the change and avoid claiming direct measurement. |

Capture structure IDs, sources and citations; species and assembly; experimental method and resolution or predicted-model confidence if applicable; missing atoms, residues, regions, chains and ligands; trajectory source and simulation conditions; mapping and alignment; motion method; manual edits; exaggeration; temporal scaling; looping; and reuse conditions. Cite relevant research for biological claims in later production work. Record unknowns explicitly.

### 7.2 Motion and structure checks

Review atom and residue mapping, chain identity, discontinuities, missing regions, bond and linker distortions, domain intersections, rigid-domain stability, loop seams and animation speed. Numerical geometry checks are screening tools, not proof of physical or biological correctness. Record the person or process reviewing each output, what was inspected, observations and uncertainty.

Distinguish a trajectory that contains an actual simulated folding event from ordinary dynamics of a folded protein and from an artistic transition. Never present normal modes as validated biological pathways or a rendered interpolation as a measured sequence.

---

## 8. Preview, production and performance evaluation

Pass 1 benchmarks the individual renderers; it does not implement a shared rendering system. Use a modest representative molecular scene and, separately, a larger assembly if resources allow. Keep camera, geometry, animation, frame range and output resolution consistent where practical; document unavoidable differences and unsupported settings. Retain the scene and settings used for each measurement.

| Profile | Candidate | Purpose |
|---|---|---|
| Motion preview | Workbench at reduced resolution | Rapid inspection of silhouette, camera, timing, contacts and loop seams. |
| Look-development preview | EEVEE at reduced resolution | Faster assessment of materials, lighting and composition where supported. |
| Production candidate | Cycles with OptiX and appropriate sampling/denoising | Quality-focused output and realistic per-frame resource estimate. |

Workbench does not reproduce the full shader-based appearance of the final render. Determine actual performance on this computer rather than promising a preset frame rate or choosing a winner in advance.

For each run record: Blender build and profile; renderer; scene complexity and representation; geometry/texture counts where available; resolution; frames and FPS; sampling, denoising and lighting; scene load and build time; first-frame compilation/warm-up time; per-frame times and median after warm-up; total run time; peak VRAM and RAM with measurement method; device actually used; output paths; fallback, artifacts or crashes. Use repeated runs where variability matters and distinguish warm from cold runs. If GPU use cannot be independently verified, mark it unverified.

Render numbered image sequences before encoding so interrupted jobs can resume. Verify expected frame count, continuity, readability, resolution, absence of empty files and actual motion. Encode and inspect video with FFmpeg/ffprobe; check codec, dimensions, FPS, duration, decoded frames and playback. Inspect a consecutive full-speed segment, not only sparse frames, to reveal jerks, flicker and loop seams. Review representative stills and moving sequences visually. Do not imply that automated image checks establish artistic or scientific quality.

Candidate Pass 2 renderer architecture may be recommended in the report but must not be built during Pass 1.

---

## 9. Review procedure and results

For each test, combine programmatic checks with visual or numerical inspection appropriate to the output:

- Process exit code and exceptions; for Blender use `--python-exit-code` where supported and still validate actual outputs.
- File existence, readability, expected counts, valid numerical values and reasonable sizes.
- Actual selected compute device, memory telemetry availability and elapsed time.
- Reproducibility using recorded input and pinned environment; compare numerically with stated tolerances where appropriate rather than requiring identical GPU pixels.
- Representative frames and motion; domain coherence, atom identity, collisions, contacts and loop continuity where relevant.
- Manual versus automated actions, reproducibility steps, warnings and scientific limitations.

Status vocabulary:

- **Passed:** stated checks and expected tangible outputs completed.
- **Partial:** some stated capabilities worked but one or more did not; identify each.
- **Installation failed:** attempted installation did not complete.
- **Incompatible:** evidence shows a version, OS, hardware or dependency incompatibility; state scope.
- **Test failed:** installed tool ran but the specified test did not meet its acceptance criteria.
- **Blocked:** a prerequisite, data source, permission or resource was unavailable.
- **Not yet verified:** not attempted or evidence insufficient.
- **Excluded by scope:** deliberately not selected, with reason.
- **Not supported / not applicable:** feature is absent or not part of the tool's intended purpose; do not confuse with test failure.

A documented failure, exclusion or blocker is a valid Pass 1 finding. Required biological-transition evidence is a separate completion gate as specified in section 15; if it is blocked, report the pass as completed with that requirement blocked, not as fully validated. Never silently omit a selected tool or mark a manual-only feature automated.

### 9.1 Evaluation criteria

Assess each tool according to its purpose: installation and stability; molecular motion support and quality; scientific traceability; automation and manual effort; compatibility; runtime and resource use; export and portability; maintenance; licenses and data reuse; limitations and practical role. Avoid a single score that treats all tools as if they perform the same job. Explain strengths, tradeoffs, evidence and confidence.

### 9.2 Licensing and reuse register

Record the applicable license and relevant reuse restrictions for software, dependencies, examples, textures, structures, trajectories and assets. Record source and exact version. Flag questions around code modification, redistribution, commercial use, asset attribution and future integration without making unsupported legal conclusions. Verify the actual terms at the pinned release or data source; do not assume generated outputs and code carry identical obligations.

---

## 10. Required Pass 1 deliverables

Produce a readable comprehensive report plus linked local artifacts under the proposed workspace:

1. **Executive summary:** the most promising tools for molecular machinery motion and why.
2. **Installation register:** versions, sources, commits, paths, interpreters, licenses, logs and status.
3. **Compatibility matrix:** Blender builds, embedded Python, Molecular Nodes, ProteinBlender and Gala profiles; scale and coexistence results.
4. **Fixture and provenance register:** identifiers, citations, files, hashes, conditions and reuse terms.
5. **Test catalogue:** input, commands or GUI steps, expected output, observed result, status, limitations and links for every test.
6. **Visual and motion review:** contact sheets, consecutive clips, observations about coherence, timing, loop seams and scientific plausibility; separate automated findings from human visual judgment.
7. **Performance report:** renderer settings, first and subsequent frame timing, GPU/CPU use, VRAM and RAM, limitations and reproducibility.
8. **Scientific evidence review:** classification and uncertainties for each motion tested.
9. **Licensing register and unresolved questions.**
10. **Recommendations for Pass 2:** preferred roles, alternatives, integration challenges and rationale; explicitly marked as recommendations only.
11. **Recovery information:** test rerun instructions, output locations and any incomplete or blocked work.

Preserve failure logs and partial outputs. Do not report a screenshot, animation or scientific finding as visually verified if it was not inspected.

### 10.1 Completion and mandatory stop

Pass 1 is complete when every selected tool has an installation record; every installed major tool has an independent tangible-output test or a documented blocker; actual molecular motion has been assessed for the major animation candidates; representative renderer benchmarks have been run or their blockers recorded; outputs have appropriate programmatic and visual review; versions, data, licenses and reproduction steps are recorded; and the report identifies recommendations and unresolved issues.

A failure or incompatibility does not prevent completion if properly documented. Once the report is delivered, **stop and wait for an explicit request before beginning Pass 2**.

---

## 11. Reference material to verify against pinned releases

- Blender 5.2 LTS: https://www.blender.org/releases/5-2/
- Molecular Nodes and supported Blender versions: https://github.com/BradyAJohnston/MolecularNodes
- ProteinBlender documentation: https://animation-lab.github.io/ProteinBlender/
- Molecular Nodes changes discussed by ProteinBlender contributors: https://github.com/Animation-Lab/ProteinBlender/issues/18
- Blender Gala: https://github.com/maomlab/blender_gala
- Molecular Animation pipeline: https://github.com/AmadeusBio-ai/Molecular_Animation
- ProteinMotion rendering: https://pdpppd.github.io/proteinmotion/docs/rendering/
- OpenMM installation and platform guidance: https://docs.openmm.org/8.2.0/userguide/application/01_getting_started.html
- cellPACK installation: https://github.com/mesoscope/cellpack
- MolViewStories local development: https://github.com/molstar/mol-view-stories
- SimulariumIO and viewer documentation: https://simularium.github.io/simulariumio/

These are starting points, not substitutes for checking the selected release and actual machine during execution.

---

## 12. Preselected datasets and exact fixture choices

These are the initial selections, not claims that local downloads or compatibility have been tested. Record source versions and hashes after download. Check disk reserve, file sizes, permissions and licenses first. If an asset is unavailable, choose a documented equivalent, explain the substitution and retain both the original selection and the reason. Never substitute simulated or illustrative frames for experimentally determined states without labelling the difference.

| Fixture | Initial selection and source | Intended use and limitations |
|---|---|---|
| F01 | Ubiquitin **1UBQ**, [PDB](https://files.rcsb.org/download/1UBQ.pdb), [mmCIF](https://files.rcsb.org/download/1UBQ.cif), [entry](https://www.rcsb.org/structure/1UBQ) | Static import, representations and basic scripting. Not a motion dataset. |
| F02 | *E. coli* adenylate kinase **4AKE** (unliganded/open) and **1AKE** (inhibitor-bound/closed); [4AKE CIF](https://files.rcsb.org/download/4AKE.cif), [1AKE CIF](https://files.rcsb.org/download/1AKE.cif); [4AKE](https://www.rcsb.org/structure/4AKE), [1AKE](https://www.rcsb.org/structure/1AKE) | Experimentally determined endpoint structures for a real-protein transition. Select corresponding protein chain A initially; verify sequence, residues, missing atoms, alternate locations, ligand handling and core alignment first. Exclude incompatible or unmatched atoms with a recorded mapping. Intervening frames are a model, not an observed trajectory. |
| F03 | MDAnalysis test data **`PSF` and `DCD`**, corresponding to adenylate kinase `adk.psf` and `adk_dims.dcd`: [datafile definitions](https://github.com/MDAnalysis/mdanalysis/blob/develop/testsuite/MDAnalysisTests/datafiles.py), [dataset documentation](https://userguide.mdanalysis.org/stable/datasets.html) | Preselected topology and closed-to-open **DIMS simulation** trajectory. Resolve the files from the exact pinned `MDAnalysisTests` release with `from MDAnalysisTests.datafiles import PSF, DCD`; record paths and verify. DIMS is a transition-path simulation, not experimental footage or automatically unbiased equilibrium dynamics. |
| F04 | **4ZG4**, [Myosin Vc pre-powerstroke](https://www.rcsb.org/structure/4ZG4), [mmCIF](https://files.rcsb.org/download/4ZG4.cif) | Real motor structure for import, selection and exploratory articulation. A single structure does not establish a stepping cycle. Inspect assembly, chain completeness and paper; a test-specific simplified track or rig is explicitly illustrative. Do not claim a matching second myosin state until it is independently verified. |
| F05 | **8H9T**, [human ATP synthase state 2](https://www.rcsb.org/structure/8H9T), [mmCIF](https://files.rcsb.org/download/8H9T.cif) | Larger biologically relevant assembly for import and preview performance. Select the specified biological assembly, distinguish it from the asymmetric unit and record exclusions. Use reduced representations if resources demand. |
| F06 | Shinji Iida, **Chignolin.zip**, [Zenodo v0.2, DOI 10.5281/zenodo.6349893](https://zenodo.org/records/6349893/files/Chignolin.zip?download=1); [dataset description](https://zenodo.org/records/6349893) | Candidate real folding MD: five NVT simulations; XTC and matching TPR/GRO files in an approximately 2.3 GB archive, published MD5 `8db494d229df84635853811c2fb1d0be`, CC BY 4.0 as listed. First inspect archive manifest and source documentation. Choose and record **one named matching topology/trajectory pair and its frame interval after inspection**; no precise pair or folding event is claimed verified in this plan. Confirm an unfolded-to-folded event using structural metrics and source context before labelling the clip a folding event. Record resource usage and time scaling. |

For F03, `MDAnalysisTests` must match the pinned MDAnalysis release. For F06, check the archive checksum before extraction, preserve the original, obtain the source's allowed use and calculate SHA-256 locally. If no folding event can be verified in the selected frames, report the finding and select a documented substitute; do not manufacture one by reversing or stitching frames without disclosing it.

---

## 13. nodebpy and databpy

Add to the mandatory candidate register:

- **nodebpy**, https://github.com/BradyAJohnston/nodebpy: a Python interface for authoring Blender Geometry, Shader and Compositor node trees. In an isolated compatible Blender profile, script a small Geometry Nodes tree, modify a parameter at two frames, render a short sequence, save/reopen the scene and verify the nodes and links. Record version and origin. This is a standalone tool test, not a shared engine.
- **databpy**, https://github.com/BradyAJohnston/databpy: a NumPy-oriented Blender geometry and attribute API. In an isolated compatible profile, create a small mesh or point cloud from known arrays, write/read a named attribute, modify positions, verify numerical equality within `1e-6` Blender units for this synthetic case, save/reopen and render a diagnostic still.

The inspected Molecular Nodes `pyproject.toml` identifies itself as **520.3.0** and declares both `databpy>=0.13.0` and `nodebpy>=520.41.0` as dependencies: https://github.com/BradyAJohnston/MolecularNodes/blob/main/pyproject.toml. That is evidence about the inspected project manifest, not proof of what any particular installed extension exposes. Inspect the selected release's extension archive, package metadata and Blender import paths, and record the actual resolved versions. Test the supplied copies first; install separately only in an isolated compatible profile if necessary. Never overwrite an extension's dependencies to force a test. Record a meaningful runtime capability check even if a package is already bundled.

**T26 nodebpy:** scripted creation, saved tree and 24-frame animation, with node/link inspection and output validation. **T27 databpy:** array round trip, attribute check and saved diagnostic scene/image. Use version-specific documented APIs; record exact code, environment and compatibility.

---

## 14. Installation manifest and Windows execution runbook

### 14.1 Manifest and locking

During preflight, select supported releases and record **exact** values before substantive tests. Do not invent versions or hashes in advance. Save `manifests/install-manifest.yaml` and the lock/export files beside it. Each record must include: tool, role, mandatory/conditional decision, OS/architecture, source URL, exact version/tag and commit or artifact SHA-256, license, interpreter and manager, install/profile path, dependencies and lock file, install command, test IDs, status, logs and rollback instructions. Record a pinned manifest per Blender profile and Python environment. For pip use resolved, pinned requirements plus package hashes where feasible; for conda use explicit platform exports and pinned channels; for Node use the repository lock file and pinned runtime. Preserve original downloaded artifacts or hashes as permitted.

An intentionally unfilled entry such as `version: TO_BE_RESOLVED_DURING_PREFLIGHT` is **not a lock**. Do not start substantive tests until attempted tools have resolved versions or explicitly documented installation failure/blocked status and remaining tools have locked environments. An unavailable package does not prevent tests of the other installed tools.

### 14.2 Command templates and prerequisites

The examples below are **PowerShell templates for future execution**, not claims they have already been run. Verify documented flags and paths for selected releases. Replace every `<...>` placeholder from the locked manifest; do not execute a placeholder literally. Run only after the user separately directs Pass 1. Installation first; substantive test construction and execution follow the installation stage. A setup command is not evidence that a tool passed.

```powershell
$Lab = 'D:\MolecularAnimationLab'
New-Item -ItemType Directory -Force -Path $Lab, "$Lab\logs", "$Lab\manifests", "$Lab\tests", "$Lab\assets", "$Lab\renders", "$Lab\benchmarks", "$Lab\reports" | Out-Null
Get-Volume | Select-Object DriveLetter, SizeRemaining, Size | Format-Table
Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, FreePhysicalMemory
nvidia-smi --query-gpu=name,driver_version,memory.total,memory.used --format=csv
```

Create separate environments using a verified interpreter and a pre-resolved requirements lock. These templates assume those inputs have been created first; use a conda explicit lock instead where appropriate, including the supported OpenMM CUDA platform package.

```powershell
$Python = '<absolute-path-to-supported-python.exe>'
& $Python -m venv "$Lab\environments\science"
$SciencePy = "$Lab\environments\science\Scripts\python.exe"
& $SciencePy -m pip install -r "$Lab\manifests\science-requirements.lock.txt"
& $SciencePy -m pip freeze --all | Out-File -Encoding utf8 "$Lab\manifests\science-resolved.txt"
& $SciencePy -c "import sys; print(sys.executable); print(sys.version)"
```

For a **Blender profile**, use a verified portable executable and isolated user configuration, scripts and extension directories supported by the selected release. Set the relevant documented Blender environment variables in the process environment, not persistently; inspect the actual resolved directories and `bpy.app.version_string` and `sys.version` in a background run. Install the exact official extension archive through the selected Blender version's documented extension mechanism into that isolated profile. Verify extension registration and package paths; do not assume `--factory-startup` by itself fully isolates extension storage. Record the full command and environment in the manifest.

A Blender smoke invocation after a test-specific script is created:

```powershell
$Blender = '<absolute-path-to-isolated-blender.exe>'
& $Blender --background --python-exit-code 1 --python "$Lab\tests\blender\test_t01.py"
if ($LASTEXITCODE -ne 0) { throw "Blender test T01 failed: $LASTEXITCODE" }
```

The script must write its documented image sequence and result manifest. Check image counts, expected dimensions and nonempty readable files in a separate verification step. `test_t01.py` and other test scripts are to be authored in Pass 1; they do not yet exist. Use the same structure for each tool's documented CLI, without assuming all tools use pytest or a common runner. Capture stdout/stderr and the return code for each test in `logs`, and append a structured result record; never convert a nonzero exit to a pass merely because a file exists.

For OpenMM, first install the pinned compatible distribution and its CUDA backend using its release-specific official instructions, then run `& $OpenMMPy -m openmm.testInstallation`. The separate short simulation must explicitly select and print its actual platform and device settings; GPU availability alone is not a GPU execution result. For F03, obtain matching `MDAnalysisTests` in the science environment and query its documented constants. For FFmpeg, verify both `ffmpeg -version` and `ffprobe -version`, then encode a completed image sequence using the chosen profile and check it with ffprobe.

### 14.3 Recovery and logging

- Save logs and a status record after each attempt. Keep exact commands, paths, exception text and relevant version details.
- On interruption, inventory completed outputs, verify locks, then rerun the specific incomplete test; do not blindly repeat all installations. Keep successful numbered frames only if settings and input hashes still match.
- For a broken environment, move or recreate only its isolated test environment after preserving logs; never delete existing user installations or unrelated projects. Record any substitutions or version changes and regenerate that environment's lock before testing.
- Tool-specific commands, extension installer syntax and exact fixture filenames must be filled in and validated from the pinned release documentation at execution. If they cannot be established, mark the item blocked; do not pretend this template is a completed installer.

---

## 15. Measurable acceptance criteria

These are initial engineering thresholds for consistency, not claims of physical accuracy. Record adaptations **before** running a test; do not weaken thresholds after seeing results without recording the rationale and original failure. A tool may be tested with a documented equivalent output when its intended scope differs.

### 15.1 Common rules

- A headless test passes its execution check only if the intended executable reports success, the script executes without uncaught errors, and the expected artifacts exist, open, and meet the test-specific conditions. Record process exit code and stderr.
- For animation tests, target **24 consecutive frames at 24 fps** unless a source has fewer frames; for trajectory playback record the mapping from source frames to output frames. A two-second loop uses **48 frames at 24 fps**; define whether the duplicate endpoint is omitted to avoid a held frame.
- Image sequences must have exactly the declared number of numbered, decodable frames at the declared resolution; no missing, zero-length or duplicate-numbered files. A separate motion check must show at least one intended object's transform, evaluated geometry or measured feature changes by more than numerical noise. Motion being present does not establish biological correctness.
- Scene saving and reopening must preserve specified objects and their relevant animation or attributes. Record any test that cannot be reopened headlessly.
- Repeated deterministic synthetic tests must agree within `1e-6` units for array round trips and `1e-5` units for alignment coordinates unless the pinned tool's precision requires a predeclared alternative. GPU renders may differ; compare valid outputs and measured properties instead of requiring byte-identical images.
- Human visual assessment is recorded separately as **approved, needs work, not inspected**; lack of inspection does not turn an automated pass into a visual pass. Seek the user's judgment where an aesthetic decision matters; do not claim their approval without it.

### 15.2 Real protein and repeated motion

**Required real transition, distinct from the toy test:** use F02's 1AKE and 4AKE with documented mapping. At least one suitable animation tool must generate and export a 24-frame or longer transition and inspect both endpoints and consecutive intermediate frames. Quantify matched-atom count, core-aligned endpoint RMSD, domain displacement, worst adjacent-frame displacement and selected linker bond distances. Report clashes using a clearly defined nonbonded-distance rule with exclusions for bonded/near-bonded pairs, model and units. For matched atoms with a known covalent topology, flag any bond that increases by more than **20%** relative to the relevant aligned starting bond length, or crosses **2.0 Å** for a typical single covalent protein bond; exclude missing atoms and nonstandard bonds explicitly. These are screening thresholds, not universal chemical validation: report source endpoint outliers separately and investigate interpolation-introduced outliers rather than silently accepting or mechanically rejecting them. No unexplained discontinuity, severe new collision or broken linker should pass visual review. Record any failure and whether the tool or input mapping caused it. No successful tool means **real-transition requirement blocked/failed**, not overall visual success.

**Toy cycle:** two consecutive 48-frame cycles, with a defined cycle boundary, identical starting/ending pose within `1e-4` Blender units and `0.1°` for controlled transforms, continuous periodic motion, and no unexplained jump at the seam in consecutive frames. Show distinct, named phases and verify at least one intended interaction/contact. Inspect the cycle in motion. This test establishes procedural repeatability only; it does not prove a real motor's mechanism.

### 15.3 Test-specific checks

| Tests | Minimum independent output and acceptance |
|---|---|
| T01–T04 | Each: 24 readable frames; T01 rotation verified from transforms; render profiles use declared comparable scene. T04 reports actual device or explicitly CPU fallback; GPU-specific criterion fails or is unverified without device evidence. |
| T05 | PDB and mmCIF import reports expected nonzero atom/residue counts; 24 frames for molecular animation; trajectory feature passes only if at least 24 ordered source-derived frames are verified. |
| T06–T07 | Domain selection and transform or mapped state transition saved and reopened; 24 frames; use real F02 acceptance for at least one suitable tool. Manual steps logged. |
| T08 | Saved scene and readable still with geometry, camera/light and at least one legible annotation; report optional features separately. |
| T09–T10 | At least 24 consecutive frames, valid video and motion check; record upstream command outcomes and source/backend. Unsupported motion is identified explicitly. |
| T10a | Two-cycle test above plus saved test-specific script and scene. |
| T11 | F03 matched topology, >=24 distinct frames, finite time-dependent distance and CSV with frame index and units. |
| T12 | Same F03, >=24 RMSD values, finite values and units; compare selection and alignment settings against T11 where comparable. |
| T13 | At least one finite nonzero mode vector of expected dimension and a report of interpretation limits. |
| T14 | Completed short simulation, finite energy, >=2 distinct coordinate frames; print actual platform; GPU claim requires actual CUDA/OpenCL platform selection evidence. |
| T15 | Both formats parsed; expected nonzero matching chain and residue counts for the selected 1UBQ structure, with differences explained. |
| T16 | Known synthetic transform recovered to `1e-5` units and interpolated endpoints match inputs within tolerance. |
| T17 | Saved aligned structures or session, finite RMSD and a labelled comparison image. |
| T18 | At least 10 placements within defined bounds, with overlap criteria specified and checked; save packing recipe and output. |
| T19a–b | Spec parses/validates and renders; story contains at least two distinguishable camera states and one annotation, and is actually played. |
| T20a–b | File has at least 24 time points; viewer displays and advances it with a changing position. Conversion and viewer are assessed separately. |
| T21 | 24-frame video encodes and decodes; `ffprobe` confirms declared FPS, dimensions, duration within one frame and expected no-audio setting. |
| T22 | Configuration valid/invalid examples and test utility checks yield expected pass/fail outcomes with recorded environment. |
| T23–T25 | If selected: saved scene or numerical output; animation >=24 frames or >=24 simulation time points when meaningful; tool-specific expected changes and finite values documented. |
| T26–T27 | As section 13: node/link structure plus 24 frames; array/attribute round trip plus saved diagnostic image and reopen. |

---

## 16. Baseline renderer settings

The following are comparable **initial test settings**, not promised performance or a final visual style. The operator may adjust for actual GPU limits and selected Blender features, but must record every change. Measure on the RTX 3060 before setting speed targets.

| Profile | Engine and purpose | Resolution / timing | Baseline output and quality |
|---|---|---|---|
| Motion preview | Workbench; geometry, contacts, timing | 640 × 360; 24 fps; 48 frames for two-second sample | 8-bit RGB PNG sequence; solid colors; simple lighting; no motion blur, depth of field or denoising. |
| Visual preview | EEVEE; materials and lighting | 960 × 540; 24 fps; same frame range | 8-bit RGB PNG sequence; start at 32 render samples **where supported by the pinned release**, otherwise document equivalent setting; use representative shadows/materials, simplified effects. |
| Production candidate | Cycles / OptiX; final-look evaluation | 1920 × 1080; 24 fps; initially a few representative stills and a short consecutive segment | 16-bit half-float OpenEXR intermediate; begin with 128 samples, adaptive sampling and compatible denoising where supported; record settings, alpha, color management and denoiser. Full segment only within resource budget. |

Use the same scene, frame indices, camera and composition where engine features allow; record deviations. Export a separate H.264 MP4 review copy after verifying frames, while retaining the image sequence or EXR masters. EXR color management and display transforms must be recorded so visual comparisons are meaningful. Benchmarks report build, first frame, warm-frame median, total time, GPU/device and memory; no universal quality or timing guarantee follows from these starting values.

---

## 17. Pass 2 specification — planning only, not authorized for execution

**Hard boundary:** The following describes proposed future work. It does not authorize implementation, integration, or previews. Pass 1 ends with its report. Begin Pass 2 only on the user's explicit later request.

### 17.1 Candidate module architecture

Choose actual packages only after reviewing Pass 1 results. Do not build these modules in Pass 1.

1. **Project and shot configuration:** versioned shot settings, frame ranges, output formats, evidence and asset references; validate before starting.
2. **Asset and provenance catalog:** PDB/mmCIF, trajectories, licenses, structure metadata, checksums, citations, coordinate units and scientific confidence.
3. **Data preparation:** chain/residue mapping, structures, trajectory conversion, alignment, frame sampling and explicit time scaling. Preserve source files.
4. **Molecular scene builder:** import structures, representations, material choices, instancing, environment and level of detail; control asset identity and transforms.
5. **Motion layer:** documented structural interpolation, trajectory playback, hierarchical domain rigs, keyframes, motion constraints and reusable phase-based controllers. Keep experimentally supported motion distinct from illustrative procedural motion; never claim an interpolation is simulated or measured.
6. **Biological assemblies and environment:** actin, membranes, organelles and crowding with units, assembly provenance and resolution controls.
7. **Shot and camera layer:** timing, views, focus and annotations; allow frame-consistent review.
8. **Preview rendering:** fast motion and look-development profiles, image sequence validation and review encoding.
9. **Production rendering:** quality profile, output checkpoints, color management, compositing as justified, intermediate and delivery output.
10. **Diagnostics and review:** input validation, evidence reports, geometry and seam checks, reproducibility logs, visual review and benchmark capture.

Potential backend adapters are a design choice for Pass 2, not a requirement to integrate every tool. Determine whether each candidate supports reliable headless operation and compatible licensing before choosing it.

### 17.2 Future production workflow

1. Define one shot, evidence claims, structure/trajectory assets and intended learning outcome.
2. Resolve and verify assets; generate a provenance and uncertainty record.
3. Map molecular geometry and establish biological assembly and coordinate scale.
4. Build a minimal independent shot and motion, documenting each phase and interpolation.
5. Produce Workbench motion preview and consecutive-frame inspection; review positions, contacts and transitions.
6. Produce EEVEE look preview, then selected Cycles production stills and short sequence. Check resource use before a full output.
7. Run numerical checks and review video and stills; revise as needed.
8. Deliver editable scene, reproducible scripts/configuration, verified video, source references and an evidence/limitations note.

Initial minimum deliverable for each shot is one **5–10 second, 24 fps preview**, an editable scene and reproducible script/configuration, plus source and evidence notes. These are planning targets; available scientific data and Pass 1 results may require an explicit reduction in detail or a documented blocked shot. A pretty but unsupported animation must not be presented as a verified biological mechanism.

### 17.3 Scene-by-scene implementation requirements

| Shot | Minimum preview behavior | Review and validation |
|---|---|---|
| Myosin V | Show actin track and two distinguishable heads with at least one coordinated, readable attachment/release and stepping sequence. Show ATP-related states only where sourced. | Check contact, polarity, head coordination, linker distortion, cycle continuity and source-specific state mapping. State which intermediate poses are illustrative. |
| Myosin II | Show an actin-bound head, lever-arm power stroke and a clear reset or release phase relevant to muscle contraction. | Review separately from myosin V; identify structural states, direction, attachments and unsupported intermediates. |
| ATP synthase | Show inner membrane, proton-flow direction, a distinguishable rotor and stationary catalytic region, and ADP + phosphate to ATP as a schematic, evidence-labelled event. | Check rotor/stator relationships, membrane orientation, energy source, timing and uncertainty; do not claim an atomistic reaction simulation. |
| Protein folding | Show a verified continuous segment from the selected genuine folding MD trajectory, with source frame/time mapping and sufficient visual clarity. | Confirm topology/frame match, endpoint characterization, time scaling and folding-event evidence. If unavailable, mark blocked; do not label a morph as MD. |
| Transcription | Show RNA polymerase with DNA and a growing RNA strand as the assembly advances, using documented structure(s). | Verify strand identity, direction as supported by sources, exit path, continuity and reconstructed movements. |
| Translation | Show ribosome, mRNA, at least one tRNA movement and an emerging polypeptide, with readable progression. | Verify site labels/direction and source states, avoid claiming a full mechanistic cycle from one structure, note omitted steps. |
| Mitochondria | Show an inner membrane/crista segment, ATP synthase and a schematic proton gradient and electron transport context. | Verify membrane orientation and compartment labels; distinguish schematic particles, relative quantities and spatial arrangements from measured values. |
| DNA/chromatin, optional follow-on | Show DNA with a nucleosome and a scale-aware transition toward higher organization if requested. | Cite structures, annotate simplified scale, avoid implying a single universally observed chromosome geometry. |

For each shot, record output duration, exact dataset version, what is directly supported, animation technique, visible limitations and review decisions. Use separate biological review and visual review outcomes; a pass in one is not automatically a pass in the other.
