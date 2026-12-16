# BioADK

## Pass 2 project specification and engineering roadmap

**Version:** 1.1  
**Date:** 15 December 2026  
**Project:** BioADK — Biological Animation Development Kit  
**Status:** Implementation-ready specification. Pass 2 work may begin when explicitly authorized by the project owner. This document does not record any Pass 2 implementation or acceptance.  
**Governing baseline:** Molecular Machinery Animation Framework V3, especially Section 17, and the Pass 1 closure evidence.

---

## 1. Executive brief

BioADK is a code-driven toolkit for creating scientifically grounded, visually compelling animations of molecular machinery. A person should be able to describe a biological process, identify the scientific claims that matter, and work with a programmer or coding agent to find suitable molecular assets, prepare them, animate them and produce a reviewable shot. The system should make the source, transformations and uncertainty of the result visible.

The central creative problem is motion. A static structure can establish what a molecule looks like. A useful animation must also communicate what moves, what stays fixed, what interacts, in what order, and which parts of the story are supported by evidence. A camera orbit around a complex can be useful for inspection, while a mechanistic shot needs a separately designed and validated motion sequence.

The intended quality ambition is the clarity and visual richness associated with polished molecular science films such as those produced by Clockwork. This is an artistic direction, not a promise of studio equivalence. BioADK should earn quality through reliable structure preparation, purposeful composition, readable motion, sensible lighting and iterative review.

The project has two passes. Pass 1 evaluated independent tools and is technically complete for its documented scope. Pass 2 selects useful components, builds a coherent toolkit and produces the first biological previews. The successful closure of Pass 1 does not authorize implementation of Pass 2. This document describes the work to do after an explicit request. Section 24 provides the startup checklist and the decisions incorporated in version 1.1.

The first useful release should let an agent and a human turn a small set of well-supported assets into an editable, reproducible molecular shot. It should grow through concrete biological examples, starting with a limited pilot and expanding only when the foundation works.

## 2. Project goals

### 2.1 Primary goals

1. **Animate molecular machinery convincingly.** Support domain articulation, binding and release, coordinated motors, conformational change, trajectories and repeated cycles. Make the limits of each motion model explicit.
2. **Make the workflow programmable.** Expose stable Python operations and versioned configuration so an agent can discover assets, prepare scenes, preview motion, inspect diagnostics and reproduce a result.
3. **Ground visual claims in evidence.** Track structures, trajectories, state mappings, inferred paths and illustrative choices through to the final shot.
4. **Make good assets discoverable.** Search relevant sources on demand, compare candidates, retrieve selected files and retain provenance and validation results locally.
5. **Produce useful previews quickly.** Separate geometry and timing review from material and lighting review. Reserve expensive quality settings for production evaluation and final output.
6. **Keep the result editable.** Deliver source configuration, scripts, scene files and render intermediates as well as review video. A future developer should be able to change a shot without rebuilding everything by hand.
7. **Support a growing range of scales.** Start with individual proteins and small assemblies, then add membrane context and crowded environments where the shot requires them.
8. **Work on the target workstation.** Design and benchmark for Windows, an RTX 3060 12 GB, an i5-13600K and 32 GB RAM. Record limits for each shot and make resource use visible.

### 2.2 What success looks like

A user asks for an ATP synthase preview. BioADK can identify the intended organism and membrane context, present candidate assemblies with their limitations, retrieve selected files and record their sources. A shot configuration describes the view, source states, motion phases, evidence labels and render profile. The system produces a quick preview showing a clearly distinguished rotor and stationary components in the intended orientation. A reviewer can inspect the scene, change a camera or timing choice and rerender the affected outputs.

The preview must say whether rotation and catalytic events were reconstructed or illustrated. A static assembly and a rotating camera cannot satisfy the mechanism requirement. Where a scientifically defensible state mapping is unavailable, the output records the gap and either uses a clearly labeled illustrative alternative or blocks the claim.

### 2.3 Secondary goals

- Reuse validated assets, mapping tables, material presets, camera rigs and motion components across shots.
- Provide useful diagnostics for scene loading, coordinate mapping, source continuity, render completion and video encoding.
- Make failures recoverable without repeating all downloads or expensive completed renders.
- Keep scientific computation separate enough that analysis can be run and tested without launching Blender.
- Leave room for future adapters and improved visual methods while keeping the initial system small enough to maintain.

## 3. Project philosophy and decision rules

### 3.1 Scientific honesty is a product feature

Every shot is a communication artifact. Viewers may reasonably infer that a smooth movement was observed directly. The toolkit must retain enough information to distinguish an experimental structure, an experimental endpoint pair, a simulated trajectory, a modeled transition and an illustrative motion. A shot can combine these categories if the relevant segments are labeled.

Use structural evidence to constrain a story. A static structure establishes a conformation and context under particular experimental conditions. It does not by itself establish the path, rate or sequence of events. A molecular dynamics trajectory has a force field, simulation conditions and time mapping. A retimed trajectory must retain its source timing. An interpolated path needs mapping and geometric checks and remains a model even if it looks smooth.

When evidence conflicts, record the alternatives and explain the choice. Avoid presenting a single speculative mechanism as settled. The system should be able to produce an attractive explanatory illustration while visibly labeling it as such.

### 3.2 Motion is the organizing principle

Design around phases, contacts, coordinates and transitions. Each mechanical shot should have an explicit account of the moving parts and their reference frames. A head can move relative to a track while a camera moves relative to both. Record those transforms separately so a reviewer can tell which movement communicates the biology.

Use the simplest model that supports the intended claim. A rigid domain transform is appropriate for some motions. A flexible linker may require a mapped path and additional validation. A real trajectory may be suitable for local fluctuations or folding. A physically based simulation is valuable when the question and data support it, and its cost and limitations should be recorded.

### 3.3 Code is the source of reproducibility

Interactive Blender work is useful for look development and artistic decisions. Capture the settings and edits that affect the shot in a reproducible script, configuration or versioned scene asset. The intended production path is headless where practical. If a manual step remains necessary, document it and preserve the resulting artifact and its provenance.

Prefer small explicit interfaces to a monolithic application. Use tested upstream libraries for parsing, numerical analysis and rendering. Keep adapter boundaries where versions or licenses differ. Avoid implementing an entire molecular simulator or rendering engine inside BioADK.

### 3.4 Design for an agent working with a human

An agent should receive structured results, stable identifiers and actionable diagnostics. It should be able to search, compare, request a preview and revise a plan without guessing file paths or parsing console prose. The human chooses the intended story and can inspect the evidence and visual result.

Automated checks may reject a broken asset or report uncertainty. They cannot establish that a scene is biologically authoritative or artistically successful. Require human review for important scientific interpretations and final visual approval. Preserve rejected candidates and reasons where useful so the next run does not repeat the same mistake.

### 3.5 Build for local use and measured resources

The initial target is one Windows workstation. Prefer local processing, cached scientific data and explicit downloads. Remote services may provide search and source files, but a resolved shot should be reproducible from its recorded local inputs when licenses permit. Network availability should be visible in the workflow.

Use the GPU for the work that benefits from it. Keep analysis, file preparation and other CPU tasks independent where possible. Render numbered frames and encode videos afterward. Measure actual memory and timing on representative shots before committing to a long production render.

### 3.6 Scope and boundaries

The initial focus is molecular machinery, protein motion, central-dogma processes and mitochondrial context. Myosin V and myosin II are separate biological models with different movement mechanisms. Sperm swimming and navigation remain outside the initial scope. Fertilization or membrane fusion may be considered later through a separately scoped request.

BioADK is not intended to predict arbitrary protein structures, discover unknown biological mechanisms or replace expert review. It does not need to replicate every capability of Blender, OpenMM, a database portal or a commercial studio pipeline. Integration should follow evidence from Pass 1 and actual shot needs.

## 4. Decision history and governing inputs

The earlier project name was Molecular Machinery Animation Framework. BioADK is the new project name for this specification. Existing Pass 1 reports, asset identifiers and historical commits retain their original names for traceability. A repository or workspace rename is a separate administrative action and is not assumed by this document.

The V3 plan established the two-pass boundary, selected tools, defined fixtures and established the initial shot requirements. Its Section 17 described the intended integration architecture and seven primary shots. This specification expands those requirements into a dedicated Pass 2 plan.

A later design decision added on-demand molecular asset discovery and agent-facing selection. The intended source roles are RCSB PDB for experimentally determined structures, NIH 3D for supplementary models and meshes, and cellPACK for recipes and molecular environments. A source's reputation alone does not establish suitability for a specific shot.

### 4.1 Source of truth and precedence

- This document defines the proposed Pass 2 product scope and acceptance criteria.
- The [V3 plan](https://github.com/MarcusFunt/molecular-animation-pass1/blob/main/PLAN.md) remains the historical governing baseline for Pass 1 and the original Pass 2 requirements.
- The [Pass 1 closure review](https://github.com/MarcusFunt/molecular-animation-pass1/blob/main/reports/PASS1_CLOSURE_REVIEW.md) and its linked evidence describe what was actually tested.
- The [Pass 1 coverage matrix](https://github.com/MarcusFunt/molecular-animation-pass1/blob/main/reports/closure-20261215/coverage-and-capabilities.md) records tool limitations. Recheck a capability before relying on it in production.
- The [Pass 1 benchmark review](https://github.com/MarcusFunt/molecular-animation-pass1/blob/main/reports/closure-20261215/benchmark-review.md) provides measured starting points.
- The [Space roadmap](https://chatgpt.com/space/page_e95d37160bf08191b17f07329fbf869d) is a summary. Update it when this specification is adopted.

If an implementation decision changes the requested product, record the decision and its rationale for review. Do not silently reinterpret a scientific requirement as a decorative effect or turn an optional feature into a mandatory dependency.

## 5. Scope and deliverables

### 5.1 Required product capabilities

- Versioned project and shot configuration with validation.
- A local asset catalog and source adapters for initial PDB discovery and retrieval, with staged support for NIH 3D and cellPACK.
- Deterministic asset checks, source attribution and candidate comparison reports.
- Scientific preparation for structure mapping, alignment, trajectory sampling and time scaling.
- Blender scene generation with molecular representations, materials, transforms and editable outputs.
- Motion primitives for trajectories, mapped transitions, domain rigs and phase-based mechanical motion.
- Scene context for actin, membranes, molecular assemblies and mitochondrial interiors as required by the shots.
- Cameras, annotations and shot timing that make the mechanism readable.
- Workbench and EEVEE previews, Cycles/OptiX production candidates, frame validation and FFmpeg encoding.
- Diagnostics, checkpoints, review records, tests and a reproducible command-line workflow.

### 5.2 Initial biological deliverables

The seven primary previews cover myosin V, myosin II, ATP synthase, protein folding, transcription, translation and mitochondria. Each targets a 5–10 second preview at 24 frames per second, an editable Blender scene, a reproducible configuration or script, a source manifest and a scientific and visual review record. A shorter or simplified shot is acceptable when the reason and missing claims are documented.

DNA, nucleosomes and higher-order chromatin remain a planned follow-on subject. General binding and membrane-associated interactions should be reusable capabilities where the primary scenes demonstrate a need. Sperm navigation remains excluded.

### 5.3 Explicit exclusions and deferrals

- Full-database mirroring of PDB or NIH 3D.
- Automatic claims of scientific correctness based solely on a database source or a visual score.
- A general-purpose molecular dynamics engine, protein-folding predictor or chemical reaction simulator.
- Mandatory integration of every tool tested in Pass 1.
- A mandatory graphical application, hosted service, commercial renderer or distributed render farm.
- Automatic public distribution of third-party assets whose terms have not been checked.
- Unrestricted autonomous changes to existing projects, source files or final approved shots.
- A complete cell simulation or navigation model in the initial deliverables.

## 6. Pass 1 evidence and integration constraints

Pass 1 demonstrated useful building blocks. Treat the results as evidence for specific operations and carry the limitations forward.

| Component | Evidence and intended role | Integration constraint |
|---|---|---|
| Blender 5.2.4 | Headless scenes and Workbench, EEVEE and Cycles/OptiX renders | Pin the build and embedded Python, use isolated profiles and recheck devices |
| Molecular Nodes 520.2 | PDB/mmCIF, geometry and trajectory display | External F02 path playback was verified; native F02 morph solving remains unverified |
| ProteinBlender 1.3.1 | Independent domain controls and compatible morphsets | Linkers were unconstrained; its nested Molecular Nodes version needs a separate profile |
| nodebpy and databpy | Programmatic node trees and data round trips | Use the tested Molecular Nodes profile where supplied; verify exact versions before adding dependencies |
| Blender Gala | Scene setup, annotations and schematic membrane | Membrane orientation was inferred and needs shot-specific review |
| MDAnalysis and MDTraj | Trajectory processing and RMSD comparisons | Preserve selection, alignment, units and topology identity |
| OpenMM | Short CPU and CUDA simulations | The short test does not demonstrate a folding event or reaction chemistry |
| ProDy | Elastic-network modes | Mode amplitude and timing are illustrative unless separately justified |
| cellPACK | Small packing test with 585 centers | Some spheres crossed the original box; validate geometry and boundaries for each recipe |
| AmadeusBio and ProteinMotion | Independent scripted motion examples | Useful references and optional adapters; linker and contact constraints need separate checks |
| ChimeraX | Structural comparison | Local noncommercial license applies; verify intended use and output terms |
| FFmpeg | Encoding and decoding | Keep frame masters and verify video streams after encoding |

The real F02 adenylate kinase transition used 4AKE and 1AKE endpoints with an externally modeled path. It supports a mapped transition workflow, with limits on topology screening and optimization convergence. The ATP synthase 8H9T test showed a static assembly with a moving camera. The procedural rotor test established repeatability for a toy mechanism. Neither establishes a validated ATP synthase cycle.

Pass 1 included an actual Chignolin folding event selected from a deposited trajectory. Preserve its source attribution, time mapping and evidence limits. The selected event is a useful pilot and cannot establish folding behavior for arbitrary proteins.

The final targeted run passed 25 steps and the Python regression suites passed 19 tests. The earlier full catalogue recorded 143 passes and one unverified human approval item. The final GPU catalogue was not rerun at the publication revision. The publication inventory and CPU workflow were subsequently updated, with hosted CPU checks passing at commit 43ebf63. Continuous human artistic approval remains open.

## 7. System architecture

### 7.1 Component boundaries

Use a Python package with a small command-line entry point. Separate domain records and validation from Blender-specific execution. Scientific preparation should run in an isolated external environment when it requires packages unavailable in Blender. Blender workers consume versioned files and write declared artifacts. Avoid depending on the user's global Python installation.

| Component | Responsibility | Main output |
|---|---|---|
| Configuration | Validate project and shot intent, units, timing and profiles | Validated shot record |
| Asset registry | Store identities, provenance, source versions, hashes and review status | Local catalog and manifests |
| Source adapters | Search and retrieve supported external assets | Candidate records and verified downloads |
| Assessment | Check structure quality and suitability for the shot | Validation and comparison reports |
| Preparation | Map chains, align structures, convert trajectories and preserve source timing | Prepared coordinates and mapping files |
| Scene builder | Construct molecular objects, materials, instances and context | Editable Blender scene |
| Motion | Evaluate trajectories, mapped transitions, rigs and phase controllers | Time-indexed transforms or coordinates |
| Shot layer | Place cameras, timing, annotations and visual cues | Versioned shot composition |
| Render worker | Render numbered frames with explicit profiles and device reporting | Image sequences and render logs |
| Delivery | Validate frames and encode review videos | Verified videos and delivery manifest |
| Review | Collect scientific and visual findings, approvals and limitations | Review record linked to exact outputs |

The dependency direction should keep source adapters and scientific data preparation independent of Blender. Scene and render workers consume prepared artifacts. A source outage should not prevent an already prepared, locally cached shot from rendering.

### 7.2 Proposed package layout

The names below are proposed interfaces. The implementation may adjust the layout while preserving the responsibilities.

~~~text
bioadk/
  config/           # schemas and validation
  assets/           # catalog, identity and provenance
  sources/          # PDB, NIH 3D and cellPACK adapters
  assessment/       # validation and candidate comparison
  preparation/      # mappings, alignment and trajectories
  motion/           # motion primitives and phase controllers
  blender/          # scene construction and headless workers
  shots/            # cameras, annotations and shot assembly
  rendering/        # profiles, jobs and frame verification
  review/           # reports and approvals
  cli/              # command-line entry points
examples/           # small reproducible shots
tests/              # unit, integration and acceptance tests
manifests/          # dependency locks and example asset records
docs/               # architecture, scientific conventions and runbooks
~~~

### 7.3 Data contracts

Define versioned schemas before connecting components. Each record should have a stable ID, schema version, creation or revision information and references to its inputs. Keep machine-readable data separate from human-readable reports while linking them by ID and hash.

| Record | Essential fields |
|---|---|
| Asset | Source, accession, version, original URL, citation, license status, file hashes, media type, biological identity, units |
| Candidate | Query, source, rank components, validation state, reasons, warnings, intended use |
| Prepared asset | Parent hashes, chain and residue mappings, coordinate units, transforms, selections, processing steps |
| Motion | Type, source state or trajectory, reference frames, phases, time mapping, evidence classification, checks |
| Shot | Learning goal, asset and motion IDs, camera, frame range, FPS, annotations, review requirements |
| Render job | Shot hash, profile, application versions, device, output path, frame list and status |
| Review | Reviewer or automated check, output hash, decision, observations, unresolved issues |

Use explicit coordinate and time units. Define where conversions occur, including the mapping between molecular coordinates in ångströms and Blender scene units. Store chain IDs alongside residue identifiers and insertion codes. Record biological assembly transforms separately from object transforms. Reject ambiguous mappings until a selection is made.

### 7.4 Artifact and cache policy

Keep original scientific files immutable. Store derived files under a key based on source hashes, processing parameters and tool versions. Changes to a selection, mapping, source revision or preparation algorithm must invalidate the affected derived outputs.

Separate the local cache from the repository. Retain manifests and small redistributable fixtures in version control. Record how large or restricted assets are obtained without bundling them. Cache records must distinguish incomplete downloads from verified files. Use temporary files and atomic replacement after validation.

Provide inspection and explicit cleanup commands. Do not delete user assets or unrelated caches automatically. A cached result should be reusable only when its input identity and validation state still match.

Track source, prepared data, motion, scene, render and review identities separately. Derive each identity from the inputs and tool versions that can affect it. A camera or lighting change normally reuses prepared coordinates and scientific motion checks, while invalidating the affected scene, renders and visual review. A chain mapping change invalidates dependent preparation, motion, scientific review and downstream outputs. Record dependencies explicitly, including any exceptions to these examples. An approval always names the exact artifacts and claims it covers.

## 8. Molecular asset discovery

### 8.1 Source roles

| Source | Intended role | Important limitation |
|---|---|---|
| [RCSB PDB](https://www.rcsb.org/) | Search for experimental macromolecular structures and obtain coordinates and assembly metadata | One structure may omit needed states, regions, partners or membrane context |
| [NIH 3D](https://3d.nih.gov/) | Supplementary biological models, meshes and visualization assets | Model provenance, scale and license vary by entry |
| [cellPACK](https://mesoscope.github.io/cellpack/) | Packing recipes and molecular environments | Recipes and constituent assets need separate validation and attribution |
| Local catalog | Reuse reviewed assets and prepared scenes | A prior approval may apply only to a particular use or revision |

RCSB provides documented Search and Data APIs. Use search results to identify candidates, then retrieve detailed entry, entity, assembly and chain information. Consult the [RCSB API overview](https://www.rcsb.org/docs/programmatic-access/web-apis-overview) and pinned API schemas during implementation.

NIH 3D provides a model portal with entry-specific terms. Verify the supported download and metadata access methods before implementing an adapter. If a stable documented API is unavailable for a needed operation, support explicit user-provided files or links with provenance and document the limitation. Avoid relying on undocumented page scraping as a core requirement.

cellPACK supports packing recipes. Pin the chosen recipe format and its referenced assets, then check bounds, overlaps and display scale. The first-pass packing result used padding to contain displayed spheres. Do not treat a packing layout as a measured cellular arrangement.

### 8.2 Search intent

Accept structured search criteria alongside natural-language input from an agent. The request should capture molecule name, organism or taxon when known, biological assembly, required partners, relevant ligands, desired conformational state, resolution or method preferences, and the intended use.

For example, a request for mitochondrial ATP synthase should distinguish a complete assembly from an isolated catalytic subcomplex. It should specify whether the task needs the membrane portion, rotor, stator and catalytic sites. Return candidate IDs and reasons for inclusion or exclusion. Ask for clarification when different species or mechanisms would materially change the story.

Represent search criteria as required constraints, preferences and items needing review. Keep required constraints distinct from ranking preferences. Bound requests, use service-aware retry and backoff, and preserve the query and returned candidate IDs. Retain assembly operators and both author and label chain identifiers where present in mmCIF. Do not equate an asymmetric unit with the biological assembly.

Search should support pagination, limits, cancellation and reproducible query records. Record the query and retrieval date. Cache metadata with an expiry policy and retain pinned records for a published shot. Handle empty results, rate limits and service failures with clear diagnostics.

### 8.3 Candidate comparison

Use separate assessment dimensions rather than a single unexplained quality score.

| Dimension | Example check | Result |
|---|---|---|
| Identity | Protein, organism and sequence match the requested subject | Match, mismatch or uncertain |
| Assembly | Required chains and biological assembly are present | Complete, partial or missing |
| State | Ligands and partners support the intended state | Supported, ambiguous or unsuitable |
| Geometry | Coordinates parse, mappings are consistent and missing regions are identified | Pass, warning or fail |
| Evidence | Experimental, predicted, modeled or illustrative origin is recorded | Classified with source |
| Motion | Candidate can be mapped to other required states | Supported, limited or unavailable |
| Rights | License and attribution fit the intended use | Confirmed, restricted or unresolved |
| Presentation | Required features can be seen at the planned scale | Preview and human judgment |

A candidate can be excellent for one shot and unsuitable for another. Hard failures such as mismatched identities must not be hidden by high visual scores. A lower-resolution structure may be preferable when it includes the assembly needed for the story. Record the reason for a selection and any remaining uncertainty.

### 8.4 Retrieval and validation

Download only selected assets and required dependencies. Check response status, expected file type, parseability and file size. Compute local hashes and retain source identifiers. Where the source provides a checksum, verify it. Use a retry policy with bounded attempts and respect service limits.

Validate content before marking a download usable. Detect truncated files, unexpected formats, missing chains, empty coordinate sets and incompatible units. Keep failed downloads out of the verified cache. Never silently substitute a different accession or assembly.

A selected asset should retain its original file, normalized metadata, attribution, preparation history and validation report. Where licenses or intended use are unresolved, mark the asset accordingly and block the affected distribution action. Local inspection may have different permissions from public or commercial distribution.

### 8.5 Preview and selection loop

Generate comparable thumbnails or short turntables for shortlisted candidates using consistent representations and scale. Add domain and chain colors when they help identify missing components. Show the source and uncertainty with each preview.

The agent may recommend a candidate using recorded evidence. A reviewer can approve, reject or request a new search. Store the decision and reason for the intended shot. Changing the source file, assembly choice or scientific claim invalidates the relevant approval.

## 9. Agent-facing workflow

### 9.1 Interface expectations

Expose stable, documented operations through Python and a CLI. The following names illustrate the intended interface and are not existing commands.

~~~python
candidates = search_assets(intent, sources=["pdb"])
comparison = compare_assets(candidates, intended_use=shot_intent)
asset = retrieve_asset(selected_id, version=selected_version)
report = validate_asset(asset.id, checks=required_checks)
preview = render_asset_preview(asset.id, profile="visual_preview")
shot = prepare_shot(shot_spec, approved_assets=[asset.id])
result = render_shot(shot.id, profile="motion_preview")
~~~

Return structured records with status, IDs, warnings, output paths and provenance. Distinguish selection needed, download complete, validation complete, review pending, paused, failed and blocked. Include the operation and stage, relevant IDs, diagnostic codes and a safe recovery action when available. Define stable exit codes and document which statuses require a human decision. Distinguish invalid input, network failure, missing data, unsupported capability and a review decision. CLI commands should offer JSON output for agents and readable summaries for people.

### 9.2 Example request

A person asks for a ten-second view of ATP synthase in a mitochondrial membrane. The agent records the desired organism and audience, searches for candidate assemblies and reports whether the rotor and catalytic region are present. It presents thumbnails and suggests an assembly with a reason.

After the user or reviewer chooses a candidate, the system downloads and validates the files, records the membrane orientation and maps subunits to roles. The shot specification identifies the reconstructed rotation, schematic proton flow and any supported catalytic states. The agent renders a fast preview, checks motion and reports unresolved assumptions. The reviewer can adjust the view or request another source.

### 9.3 Permissions and control

Allow routine read-only searches and local cache reuse within configured budgets. Make downloads, output locations, resource estimates and license restrictions visible. Keep destructive cleanup, changes to approved assets, external publication and expensive production renders subject to the user's authorization and configured limits.

Use explicit paths and bounded operations. Treat external metadata, filenames and annotations as untrusted input. Validate paths and schemas before passing them to a worker. Do not execute code embedded in downloaded assets. A worker should receive only the files and operations required for its task.

### 9.4 Acceptance criteria

- The same pinned query result and local inputs produce the same deterministic assessment and manifest.
- Each recommendation identifies its supporting evidence, warnings and alternatives.
- A failed download never becomes a verified asset.
- A cached shot can be prepared without network access when all required inputs are present.
- A changed source or mapping invalidates dependent preparation and review records.
- A human can replace a candidate and rerun only the affected steps.

## 10. Scientific preparation

### 10.1 Structure mapping

Read PDB/mmCIF metadata and preserve accession, assembly, model number, chain identity and residue identifiers. Distinguish asymmetric-unit coordinates from biological assemblies. Map corresponding residues and atoms across states using an explicit alignment, with missing residues, insertions, alternate locations and nonstandard atoms reported.

Choose an alignment reference appropriate to the mechanism. For a domain transition, align the stable core and measure moving domains relative to it. Save the transform, selection and units. Do not silently drop regions that would invalidate the requested motion.

### 10.2 Trajectories

Require a matching topology and coordinate trajectory. Verify atom count, ordering, units, finite coordinates and frame time metadata. Record any imaging, alignment, selection, frame sampling and time scaling. Preserve source frame indices and times for every displayed sample.

Interpolation between sampled frames is a display operation. Record the interpolation method and check that it does not introduce obvious discontinuities or severe geometric artifacts. For folding claims, require evidence of a folding event in the source trajectory. A short fluctuation of an already folded protein does not meet that requirement.

### 10.3 Modeled transitions

Map corresponding atoms between experimental states, select a stable core and define moving domains. Prefer constrained paths when simple interpolation distorts linkers. Record endpoint residuals, per-domain displacement, per-frame displacement and all excluded atoms.

Screen covalent geometry and nonbonded clashes using declared atom selections and exclusions. Compare source endpoint outliers separately from new interpolation artifacts. Report solver convergence and any iteration limits. A geometrically plausible path remains a modeled path unless independent evidence supports its timing and mechanism.

### 10.4 Validation thresholds

Set thresholds per check and source before running the test. The Pass 1 F02 screen used a 20 percent relative bond increase and 2 Å as flags for typical single protein bonds, with appropriate exclusions. These are screening thresholds and require chemical context. Record the actual maximum and all flagged cases.

Synthetic coordinate round trips should initially target 1e-6 in declared units and rigid alignment 1e-5 where numerical precision permits. Adjust tolerances only with a documented reason. GPU pixels can vary across drivers, so compare frame counts, dimensions, geometry and perceptual properties instead of assuming byte identity.

## 11. Motion system

### 11.1 Supported motion types

| Type | Input | Evidence label |
|---|---|---|
| Trajectory playback | Coordinates with topology and timestamps | Simulated or measured, according to source |
| Mapped transition | Corresponding structural states and modeled path | Modeled interpolation |
| Domain rig | Domain selections, pivots, transforms and constraints | Reconstructed or illustrative |
| Phase controller | Named phases, contacts, reference frames and timing | Illustrative unless independently supported |
| Normal modes | Mode vectors and chosen amplitude | Modeled collective displacement |

Each type should evaluate at a requested frame without depending on the prior frame. Store the motion parameters and source mapping so a saved scene can be reopened and checked.

Record construction method and evidence classification separately. For example, a rigid domain transform may match an experimentally observed endpoint difference while the intervening path is illustrative. For each phase record the affected components, reference frame, source, supported claim, timing and limitations. Distinguish experimental endpoints, simulated coordinates, modeled paths and illustrative timing. A simulated path also needs its conditions and source time mapping.

### 11.2 Domain and contact controls

Define parent and child reference frames, pivot positions, allowed rotations and translations, domain membership and linker boundaries. Keep the transform of a molecule independent from camera motion. Support a stable track frame for motors and a membrane frame for rotary systems.

Represent contact as a declared relationship with a distance or orientation check appropriate to the simplified model. Record intended binding, release and transition intervals. Check for unexpected overlap, detached linkers and implausible stretching. Geometry tests do not establish force or kinetics.

### 11.3 Repeated cycles

Define named phases and a period. State whether the terminal pose is duplicated in the frame sequence. Verify pose continuity across the seam and compare consecutive transforms at the boundary. Test at least two cycles for reusable motor controllers. For a walking motor, compare poses in the moving track-relative frame and verify the expected net displacement per cycle. The world-space object need not return to its starting position. Measure continuity and velocity across phase and cycle boundaries, including the translated seam. For rotary motion, compare equivalent angular phases and cumulative rotation. Contact checks must reflect the intended interaction.

For myosin V, coordinated heads and actin polarity are central. For myosin II, the power stroke and reset are a distinct model. For ATP synthase, rotor motion is relative to the stator and membrane. A generic rotating object can test the controller but cannot validate any of these biological claims.

### 11.4 Motion review

Produce a table of phases, evidence source, affected parts and expected relationships. Include intended contact intervals, reference-frame changes, linker distortion and collision findings where the representation supports measurement. Use a fixed-camera view to inspect mechanical motion independently of shot camera movement. Review continuous playback and consecutive frames at normal speed and frame by frame. Check for abrupt accelerations, flashing, geometry breaks and misleading timing. Report whether a problem belongs to mapping, the controller, visualization or the underlying data.

## 12. Blender scene construction

### 12.1 Scene organization

Use stable names and custom metadata to identify molecular instances, chain selections, source assets and motion controllers. Group objects into collections for molecular structures, context, cameras, lights and annotations. Keep transforms and source coordinates traceable.

Support representations appropriate to the shot, including cartoon, atom or sphere views, surfaces and simplified assembly views. Choose representation by explanatory value and resource cost. Use consistent colors for the same molecular role across a shot, with a legend when color carries meaning.

### 12.2 Integration choices

Use Molecular Nodes for structure geometry and trajectory display where the tested API supports the operation. Use nodebpy and databpy through a compatible profile when useful. Verify the exact installed APIs and dependencies before selecting adapter calls.

Evaluate ProteinBlender for domain pose authoring. Its tested profile contains an older nested Molecular Nodes version. Maintain separate workers or exchange explicit coordinates and transforms until a combined configuration is demonstrated. Do not assume its linkers are physically constrained.

Blender Gala can inform lighting and annotations. AmadeusBio and ProteinMotion can provide examples or specialized workflows. Choose dependencies based on demonstrated value, licensing and maintenance. Keep the core able to render a prepared scene when an optional adapter is unavailable.

### 12.3 Context and scale

Represent actin tracks, membranes, molecular assemblies and mitochondrial cristae at a scale appropriate to the shot. Preserve units and record any deliberate visual exaggeration. Use instancing and level of detail for repeated molecules. Validate packing bounds and avoid placing objects through a membrane without an intended orientation.

Maintain three review views where useful. An inspection view emphasizes chains, domains, coordinates and fixed-camera mechanics. An explanatory view makes the intended biological relationship readable with role colors, legends, cutaways and scale cues. A production view adds the approved lighting, materials and camera treatment. These views may share assets and motion while using different presentation settings.

For look development, inspect an overview still, a critical-interaction still, a lighting study and a short continuous preview before committing to a long render. Keep visual conventions adjustable for the audience and shot.

The camera should make the mechanism visible. Use clipping planes, focus and depth of field carefully so important moving parts remain legible. Keep labels anchored to stable entities and test their readability at preview resolution.

### 12.4 Scene acceptance

Save and reopen a scene headlessly. Verify object counts, source IDs, transforms, frame range, animation data and camera settings. Check representative frames for missing geometry and clipping. A scene that opens with missing external files must report the dependency and fail the portability check.

Copy a representative shot package to a new directory and reopen it without access to the build directory. Check external textures, linked libraries, trajectories, extensions and motion evaluation. Pack eligible resources where appropriate and document dependencies that must remain external. Verify that a person can edit the camera, materials, lights or phase timing. Preserve accepted manual edits as versioned scene assets with a clear relationship to configuration-driven regeneration. Never silently overwrite an accepted edited scene.

## 13. Rendering and delivery

### 13.1 Profiles

These are starting settings, subject to measured resource limits and documented adjustments.

| Profile | Engine | Initial settings | Purpose |
|---|---|---|---|
| Motion preview | Workbench | 640 × 360, 24 fps, RGB PNG, simple lighting and pinned antialiasing | Inspect timing, silhouettes and contacts |
| Visual preview | EEVEE | 960 × 540, 24 fps, RGB PNG, 16 render samples initially, representative materials and shadows | Review lighting, colors and composition |
| Production | Cycles with OptiX when available | 1920 × 1080, 24 fps, 128 samples initially, denoising, half-float EXR | Evaluate final look and image quality |

For each profile, pin the color-management view transform, exposure, look, output color space and encoding conversion. Retain linear EXR masters for production and document the display transform used for review video. Pin codec, pixel format and color tags where supported. Verify a representative decoded frame against the approved display look.

Record actual settings including color management, sampling, denoiser, transparency, lighting and device selection. A CPU fallback must be visible in the report. Workbench and EEVEE are not expected to reproduce the full Cycles look.

### 13.2 Measured starting point

The Pass 1 benchmark measured 1UBQ warm medians of 0.039 seconds per frame for Workbench, 0.177 for EEVEE and 4.843 for Cycles/OptiX at their different profile resolutions. The larger 8H9T Cycles test measured a 5.387-second warm median over a short run. The 24-frame production segment used 128 samples and half-float EXR.

Sampled system-wide GPU use reached 11,400 MiB for the production segment and 11,499 MiB for the larger assembly. Other processes contribute to these figures. They show that headroom can be tight on the 12 GB card. At 5.387 seconds per frame, 120–240 frames would take about 10.8–21.5 minutes for rendering alone. This arithmetic illustrates the short static benchmark and does not forecast a complex animated scene. Preparation, encoding, changes in device use and memory pressure can dominate.

For each shot, measure a representative still and a short consecutive segment before a long render. Record preparation time, first-frame and warm-frame times, actual device, fallback behavior, observed RAM and VRAM, telemetry method and sample-based storage estimates. Distinguish system-wide GPU readings from process-specific measurements. Set a configurable shot budget and CPU fallback policy. The benchmark is not a forecast for a complex mitochondrial shot.

### 13.3 Job lifecycle

1. Validate inputs and resolve all required assets.
2. Estimate frame count, output space and current memory headroom.
3. Render a representative still and short consecutive segment.
4. Record cold and warm timings, actual device, system RAM and GPU memory measurement method.
5. Run the selected profile into a job-specific numbered image directory.
6. Verify frame count, dimensions, readability and intended motion.
7. Encode an audio-free review video with FFmpeg and inspect it with ffprobe.
8. Preserve image masters, settings, logs, video and review records.

Use checkpoints and explicit frame manifests. Write frames to temporary paths and mark them complete only after validation. A resumed job must check the actual Blender outputs and their identities, not only a completion marker. On resume, verify input and output hashes and rerender missing or invalid frames. Never reuse frames from a changed shot or profile without validating their identity. Use bounded timeouts and terminate only the processes owned by the job when a job is cancelled or exceeds a resource limit.

### 13.4 Delivery package

Each shot package should include the editable scene, configuration, source and prepared asset references, reproducible commands, verified review video, image master manifest, render settings, scientific evidence note and visual review record. Include citations and license information for any redistributed assets. Keep restricted inputs external and provide authorized retrieval instructions where appropriate.

## 14. Biological shot specifications

### 14.1 Myosin V

**Learning goal:** Show coordinated movement of two motor heads along an actin filament.

Build the actin track with explicit polarity and identify the two heads, lever arms and relevant attachment sites. Show at least one readable step with attachment, release and coordinated advancement. Source compatible structural states where available and mark reconstructed intermediate poses. The Pass 1 4ZG4 fixture is a single myosin Vc state and cannot establish a full walking cycle by itself. For the classic processive hand-over-hand story, investigate a processive isoform such as Va. Vc behavior depends on construct and assay context, and teams of Vc motors can transport on actin bundles. If the owner specifically chooses Vc, adjust the story and evidence accordingly.

Validate head ordering, track contact, linker length, orientation and the cycle seam. Deliver an editable scene and a 5–10 second preview with a phase table and evidence note. If the selected structures cannot support a claim about a specific step, label the motion illustrative or revise the shot.

### 14.2 Myosin II

**Learning goal:** Explain a power stroke and reset or release in the context of muscle contraction.

Select myosin II structures and map the actin-bound head and lever arm. Show the stroke relative to actin and distinguish the reset or release phase. Explain which components move and how the depiction relates to filament sliding. Do not reuse the myosin V walking sequence as the biological mechanism.

Check actin attachment, lever-arm orientation, source state mapping and the continuity of the reset. Deliver a separate scene and preview with its own scientific review.

### 14.3 ATP synthase

**Learning goal:** Connect a proton gradient to rotary motion and ATP production from ADP and inorganic phosphate.

Place the assembly in an oriented inner membrane. Identify the membrane rotor, central shaft, stationary components and catalytic region. Show directional proton flow schematically and relative rotation with clearly labeled reference frames. Illustrate changes at catalytic sites and the ADP plus phosphate to ATP event at an evidence-appropriate level.

The 8H9T assembly from Pass 1 is a starting point for inspection. Investigate the human composite states 8H9S, 8H9T, 8H9U and 8H9V, reported as states 1, 2, 3a and 3b. They are candidate snapshots. Their labels do not establish equal angular steps, a continuous trajectory or event timing. Align stationary components in a common membrane frame, then compare c-ring, central shaft and catalytic-region mappings. Check coverage, symmetry and torsional changes before choosing rigid transforms or modeled deformations.

Select suitable subunit mappings and state evidence before constructing the shot. Check membrane orientation, rotor versus stator motion, site labels and temporal continuity. Do not claim atomistic reaction dynamics from a schematic change of labels or meshes.

### 14.4 Protein folding

**Learning goal:** Show a documented folding event with its source time mapping.

Use a trajectory with matched topology and evidence of an unfolded-to-folded transition. The selected Chignolin event provides a pilot with recorded RMSD and native-contact changes. Verify that the selected interval actually includes the intended transition. Record the alignment selection, RMSD and native-contact definitions, source frame times and any display interpolation. Retain an unscaled analysis plot alongside the retimed shot. Preserve source citation, source times, alignment and display interpolation. Show an informative representation and, where useful, a separate unscaled analysis plot.

Validate the source frame mapping, endpoint characterization, finite coordinates and visual continuity. A modeled morph cannot substitute for a folding MD event. If the source cannot be acquired or validated, record the shot as blocked.

### 14.5 Transcription

**Learning goal:** Show RNA polymerase moving along DNA while an RNA strand grows.

Choose documented polymerase and nucleic-acid structures with compatible chain mapping. Identify template and non-template DNA and the RNA product where the evidence supports these roles. Animate relative movement, RNA emergence and any simplified growth with explicit labels.

Check strand direction, chain identities, RNA exit path and continuity in a polymerase-centered frame. Specify template and non-template orientation, transcription-bubble behavior and which RNA growth steps are reconstructed. Record which steps are reconstructed. Deliver a preview and source note that explain the modeled scope.

### 14.6 Translation

**Learning goal:** Show a ribosome reading mRNA with tRNA movement and an emerging polypeptide.

Select a compatible ribosome assembly and states with the needed tRNA and mRNA context. Identify the relevant binding sites and the movement being shown. Use a clear view of the emerging chain. Growth and translocation may require reconstruction, which must be recorded.

Check site assignment, direction, molecular identity and spatial continuity. Inspect the 7ST6-associated study for compatible states and distinguish translocation from peptide growth. Show only the steps supported by the selected state mapping or explicitly modeled in the shot. A single structure does not establish a complete kinetic cycle. State any omitted stages.

### 14.7 Mitochondria

**Learning goal:** Connect inner-membrane organization, electron transport, the proton gradient and ATP synthase.

Build a crista segment with clear matrix and intermembrane-space labels. Place representative electron-transport context and ATP synthase in an orientation consistent with the shot. Show proton movement schematically with scale-aware visual cues. Use measured or sourced assemblies where practical and label inferred layouts.

Check membrane topology, matrix and intermembrane-space orientation, direction of the depicted gradient, placement and visual scale. Use 5GUP only after reviewing its species and context. Benchmark a minimal scene and a denser variant separately. Use instancing for repeated structures and benchmark this scene independently. A crowding recipe is an illustrative environment unless its specific arrangement is supported by data.

### 14.8 Follow-on subjects

DNA, nucleosomes, replication and higher-order chromatin remain planned extensions. Preserve scale and uncertainty when showing organization. General binding and membrane-associated interactions should become reusable when the primary shots demonstrate the need. Sperm navigation remains outside the initial plan.

### 14.9 Starting candidates for source review

These are leads for scientific review, not approved shot assets. Verify chain mappings, assembly, state, sequence compatibility, rights and current source metadata before use. A candidate may cover one state while leaving the movement unsupported.

| Shot | Candidate starting point | What still needs review |
|---|---|---|
| Myosin V | [7PLT](https://www.rcsb.org/structure/7PLT) and [7PMD](https://www.rcsb.org/structure/7PMD) are Va state leads; [7PLU](https://www.rcsb.org/structure/7PLU) and [7PME](https://www.rcsb.org/structure/7PME) are further leads. Retain [4ZG4](https://www.rcsb.org/structure/4ZG4) as the Vc fixture. | Compare like constructs and actin contexts. 7PLU and 7PMD have different reported actin contexts, so do not assume direct atom correspondence. Check species, light chains and lever-arm coverage. Reconstruct two-head coordination only with explicit assumptions. |
| Myosin II | [8EFD](https://www.rcsb.org/structure/8EFD) for a cardiac rigor conformation; [9I8P](https://www.rcsb.org/structure/9I8P) for a human beta-cardiac pre-powerstroke motor domain, with [8EFE](https://www.rcsb.org/structure/8EFE) and [8EFH](https://www.rcsb.org/structure/8EFH) as related state leads | Check species, construct, light chains and actin context before mapping. A motor domain alone may lack a full lever arm. The entries do not establish the intervening path. |
| ATP synthase | Human composites [8H9S](https://www.rcsb.org/structure/8H9S), [8H9T](https://www.rcsb.org/structure/8H9T), [8H9U](https://www.rcsb.org/structure/8H9U), [8H9V](https://www.rcsb.org/structure/8H9V) | Verify assembly, membrane orientation, corresponding subunits and the limits of the inferred rotation and catalytic changes. |
| Folding | [Iida Chignolin v0.2](https://doi.org/10.5281/zenodo.6349893) | Preserve the selected event's source times, attribution and frame mapping. One event does not establish a general folding rate. |
| Transcription | [1Y77](https://www.rcsb.org/structure/1Y77), a Pol II elongation complex with DNA and RNA | Identify the template, nontemplate and product chains. Source additional compatible states or label progression as reconstructed. |
| Translation | [4W29](https://www.rcsb.org/structure/4W29), a trapped bacterial translocation intermediate, and the [7ST6](https://www.rcsb.org/structure/7ST6) time-resolved study series | Verify tRNA and mRNA assignments and the effects of the trapped state. Find compatible endpoints for the chosen organism and document omitted steps. |
| Mitochondria | [8H9T](https://www.rcsb.org/structure/8H9T) as one possible ATP synthase component | Consider [5GUP](https://www.rcsb.org/structure/5GUP) as a respiratory-supercomplex reference. Check organism compatibility with ATP synthase and label mixed or inferred layouts as schematic. |

Record the selection rationale and rejected alternatives in the asset catalog. If the proposed pair cannot be mapped credibly, search again or narrow the claim.

## 15. Configuration and example workflow

### 15.1 Shot specification

A shot configuration should be readable by a person and validated before expensive work begins. Use a schema with explicit defaults and a migration policy. Record the version of the schema in every output. Reject unknown critical fields and invalid references with an actionable message.

The example below illustrates proposed fields. It is not an implemented schema or a claim that the listed structure supports every requested motion.

~~~yaml
schema_version: 1
shot_id: atp_synthase_pilot
learning_goal: Explain gradient-driven rotation and schematic ATP formation
fps: 24
frame_start: 1
frame_end: 240
assets:
  - role: assembly
    source: pdb
    accession: 8H9T
    assembly_id: "1"
    selection_status: requires_review
motion:
  type: phase_controller
  evidence: illustrative
  reference_frame: membrane
  required_roles: [rotor, stator, catalytic_region]
render:
  preview_profile: motion_preview
  look_profile: visual_preview
  production_profile: production
review:
  scientific: required
  visual: required
~~~

Resolve the assembly ID, chain roles and source version before building. Validate that each required role is mapped to actual selected geometry. Store an explicit mapping and distinguish unresolved values from approved values. A shot with unresolved required roles must not be reported as ready for production.

### 15.2 Command-line workflow

Provide equivalent Python calls and command-line operations. The names below describe the intended user experience and may change during design review.

~~~text
bioadk assets search --intent intent.yaml --source pdb --json
bioadk assets compare --candidates candidates.json --shot shot.yaml
bioadk assets fetch --asset ASSET_ID
bioadk assets validate --asset ASSET_ID
bioadk shot prepare --config shot.yaml
bioadk render preview --shot SHOT_ID --profile motion_preview
bioadk review inspect --shot SHOT_ID
bioadk render production --shot SHOT_ID --budget budget.yaml
bioadk deliver verify --shot SHOT_ID
~~~

Use stable exit codes and machine-readable output. A failed operation should include its stage, affected IDs, diagnostics and suggested recovery. A command that needs approval should return an explicit pending state. Running a preview should not implicitly start a production render.

### 15.3 End-to-end pilot

Use adenylate kinase as an early engineering pilot because Pass 1 already mapped the 4AKE and 1AKE endpoints. Reproduce the externally modeled path, import it into a generated Blender scene, save and reopen the scene, render a preview and verify the frames. Keep the path labeled as modeled.

The pilot demonstrates the path from asset records to a reviewable shot. It does not replace the seven biological deliverables. After the pilot, select a mechanistic shot with useful evidence, such as ATP synthase, and validate the role mapping before expanding the controller system.

## 16. Implementation stages

The stages below are subdivisions of Pass 2. They may be developed incrementally once the user explicitly authorizes Pass 2. Stage boundaries are review points and can overlap where interfaces are stable. Section 24 gives a practical starting order. The early AdK pilot should exercise a narrow end-to-end path before broadening the architecture. Investigate ATP synthase feasibility early if the role mapping can be established without delaying that pilot.

### 16.1 Stage 2A — Core architecture and asset records

**Objective** — Establish the project skeleton and stable data contracts.

- Create the Python package, isolated development environment, tests and documented commands.
- Define schemas for assets, prepared data, motion, shots, jobs and reviews.
- Establish immutable source storage, derived cache keys and provenance records.
- Add a small local fixture and validate it without Blender.
- Document the boundary between external scientific environments and Blender workers.
- Record the actual Blender build, embedded Python, extension versions and relevant dependency versions in a compatibility profile. Keep the tested Molecular Nodes and ProteinBlender profiles separate until a combined profile passes a real scene test.

**Exit evidence** — A clean environment can validate a sample shot and asset record. Invalid units, missing IDs and unsupported schema versions fail with clear messages. Source files remain unchanged.

### 16.2 Stage 2B — PDB discovery and preparation

**Objective** — Make the primary molecular source usable through an agent-facing workflow.

- Implement documented PDB search and metadata retrieval with bounded queries and pagination.
- Retrieve selected coordinate files and biological assembly data with hashes and citations.
- Compare candidates against identity, required chains, state and source evidence.
- Add local reuse, offline behavior, interrupted-download handling and cache invalidation.
- Implement chain mapping, core alignment and trajectory preparation using the Pass 1 AdK fixture.

**Exit evidence** — Search, compare, retrieve and prepare a selected candidate with a reproducible manifest. Tests cover no results, wrong identity, missing chains, changed files, rate limits and interrupted downloads.

### 16.3 Stage 2C — Scene construction and motion

**Objective** — Produce the first editable, reproducible molecular scene.

- Implement a Blender worker that consumes prepared assets and versioned shot settings. Start with a small file-based request and result contract as described in Section 24.2.
- Run the compatibility probe inside the selected Blender executable before scene construction. Verify required imports and one representative operation in that profile.
- Build molecular representations, role-based materials and stable object identifiers.
- Add a mapped transition and trajectory playback with coordinate checks.
- Add domain pivots and a phase controller with explicit reference frames and contact checks.
- Save and reopen scenes headlessly and verify camera and motion data.

**Exit evidence** — The AdK pilot runs from recorded inputs and produces an editable scene and preview. Independent frame evaluation matches prepared coordinates within declared tolerances. The first controller has repeatable phase and seam tests.

### 16.4 Stage 2D — Rendering and first biological previews

**Objective** — Turn the pilot into a dependable shot production workflow.

- Implement Workbench, EEVEE and Cycles profiles and report actual device use.
- Add numbered frame output, checks, encoding and resumable jobs.
- Measure a representative still and short sequence per shot. Test a real Blender render interrupted and resumed, including a changed-input case and an incomplete frame.
- Benchmark short representative segments and establish resource budgets.
- Produce the first selected biological preview with a source and limitations note.
- Review scientific content and visual readability separately, then revise.

**Exit evidence** — A shot can be interrupted and resumed without mixing incompatible frames. Rendered frames and encoded video pass validation. The first preview has an editable scene, reproducible configuration, evidence note and recorded review.

### 16.5 Stage 2E — Additional sources and scene coverage

**Objective** — Extend asset sourcing and complete the primary biological previews.

- Add NIH 3D support using verified access methods or a documented manual import path.
- Add cellPACK recipe import and environment checks where useful for mitochondria.
- Complete myosin V, myosin II, ATP synthase, folding, transcription, translation and mitochondrial previews using the shot-specific evidence and checks in Section 14 and Section 24.4.
- Prioritize a small source adapter or documented import when a shot needs it. Defer general connectors that do not improve the agreed deliverables.
- Reuse the same source, motion, rendering and review contracts across shots.
- Add shot-specific tests for biological roles, timing and spatial continuity.

**Exit evidence** — Each required shot has the deliverables in Section 14 or a specific blocked record explaining missing evidence and the remaining work. Optional source adapters may remain deferred if a documented import path meets the shot needs.

### 16.6 Stage 2F — Agent workflow and release hardening

**Objective** — Make the workflow practical for repeated use by a coding agent and a human reviewer.

- Harden the structured commands and error recovery exercised during the pilot. Test Python and CLI interfaces early in the pilot, then stabilize them here.
- Exercise an ambiguous request through the interface and record the selected biological intent, remaining questions and resulting state. A language model integration is optional.
- Add candidate comparison previews and persistent selection decisions.
- Test source changes, stale approvals, offline reuse and partial failures.
- Document setup, reproduction, resource limits and review steps.
- Run a clean-environment pilot and publish a scoped release report when authorized.

**Exit evidence** — An agent can complete a documented request-to-preview workflow using the public interface and a human can review the result. The report lists limitations, unsupported source operations and any unverified claims.

### 16.7 Dependencies and parallel work

| Work | Can begin after | Can proceed alongside |
|---|---|---|
| Source adapters | Asset schema in 2A | Preparation and renderer design |
| Scientific mapping | Fixture and unit conventions in 2A | PDB adapter development |
| Blender scene worker | Prepared-data contract | Asset search and numerical tests |
| Motion controllers | Reference-frame contract and test fixtures | Scene materials and camera work |
| Render job management | Shot and scene contract | Scientific shot research |
| NIH 3D and cellPACK | Source adapter contract | Initial PDB-based previews |
| Biological review | Shot claim and candidate evidence | Preview rendering and diagnostics |

Integrate through versioned contracts. Parallel work should use small shared fixtures and explicit ownership of files. Do not let independent workers silently change the same schema or biological interpretation. Reconcile changes with integration tests before producing final previews.

## 17. Verification strategy

### 17.1 Test layers

| Layer | What it verifies | Example |
|---|---|---|
| Unit | Deterministic calculations and validation | Unit conversions, chain mapping, cache keys |
| Adapter | Source requests and response handling | Recorded PDB response, missing NIH metadata |
| Scientific | Geometry and evidence constraints | AdK endpoint mapping, nonlocal clash screen |
| Blender | Saved scene and evaluated animation | Reopen scene, inspect object transforms and frame range |
| Render | Image and video integrity | Numbered frames, dimensions, decode and FPS |
| Workflow | Request to reproducible preview | Search, select, prepare, render and review |
| Recovery | Interrupted or changed work | Invalidated cache, partial render and resume |
| Human review | Scientific interpretation and visual communication | Playback at normal speed and source review |

Use small recorded fixtures for ordinary automated tests. Keep live source checks separate and record the service and date. Use actual Blender and GPU tests on a suitable workstation for the capabilities that require them. A CPU test suite cannot establish OptiX rendering quality.

### 17.2 Geometry and scientific checks

Validate finite coordinates, atom identity, chain mapping, units and assembly transforms. Compare aligned endpoints and record per-domain motion. Screen declared covalent bonds and nonbonded pairs with documented exclusions. Track maximum displacement between adjacent frames and inspect the largest changes.

For rigs, measure linker changes, contact intervals, phase ordering and seam continuity. Add negative controls with deliberately incorrect mappings, units, assembly transforms, source order, linker geometry or contacts. Include reversed membrane orientation and rotor versus stator role errors where applicable. Each fixture must trigger its expected diagnostic. Separate pre-existing source outliers from defects introduced during preparation. For trajectories, verify source time and frame mapping. For membrane scenes, check orientation and unintended intersections. Record warnings separately from hard failures and document any exception.

A pass means the specified check passed for the identified data and configuration. It does not establish a biological mechanism beyond the evidence available. Preserve numeric reports with the shot.

### 17.3 Visual acceptance

Review the shot at normal speed and inspect consecutive frames around transitions. Check framing, silhouette, readable labels, color consistency, clipping, flicker, timing, contact visibility and the clarity of moving parts. Review the intended display resolution when text or fine features matter.

Record the reviewer, date, shot and output hashes, observations and decision. Use approved, needs work or unreviewed as distinct outcomes. Keep scientific approval separate from visual approval. An automated decode or a contact sheet cannot replace a person's artistic judgment.

### 17.4 Renderer acceptance

Verify the expected frame range and count, image dimensions, file readability and absence of missing or empty files. Check actual scene motion and detect unintended duplicate frames where relevant. Verify video codec, frame rate, duration, decoded frames and audio policy.

Measure scene preparation, first frame, warm-frame median, total time, peak observed RAM and GPU memory. Record telemetry method and limitations. Compare like-for-like settings when making performance claims. Profile-specific comparisons can use different resolutions if the difference is explicit.

### 17.5 Regression and reproducibility

Pin dependencies and record the actual Python, Blender, driver and tool versions used. Keep a reproducible environment description and installation instructions. Record input hashes, configuration hashes, commands and output identities for each run.

Changes to source files, mappings, shot settings, render settings or relevant tool versions should invalidate dependent outputs. Verify selective invalidation with a camera-only change and a chain-mapping change. The former should preserve unaffected scientific preparation, while the latter should invalidate dependent motion and scientific review. Lighting or camera changes invalidate affected visual approvals. Test this by changing one input and checking that only the affected work is repeated. Include tests for corrupted cache entries and interrupted downloads or renders.

Run portable CPU tests in hosted CI where practical. Run Blender and GPU checks on the target workstation or a documented compatible runner. Report the exact revision and scope of each run.

## 18. Resource management and recovery

### 18.1 Budgets

Before a large job, estimate disk use for image masters, temporary files and encoded outputs. Observe available RAM, GPU memory and existing workloads. Start with one GPU-heavy job at a time on the target machine. Make budgets configurable and document the threshold and measurement method.

If resource telemetry is unavailable, state that explicitly. On a threshold breach, stop or pause the job safely, preserve completed outputs and record why. Do not delete unrelated files or terminate processes that BioADK did not start.

### 18.2 Recovery

Write output to a job-specific directory. Track each frame and its input identity. On resume, validate completed frames and rerender only missing or invalid ones when the shot and profile still match. Use time limits and cleanup for worker processes, including their owned children.

Preserve logs for failed jobs and partial outputs. Provide a dry-run or inspection mode that explains what would be reused and what would be recomputed. A changed input should never be silently accepted as a completed prior result.

### 18.3 Portability

Keep paths configurable and resolve relative references from a declared project root. Provide a setup check for Blender, Python, FFmpeg and selected scientific dependencies. Record Windows-specific paths in local configuration rather than committed source.

Test a small shot from a fresh checkout with documented setup steps. Large scientific data may be downloaded separately under recorded checksums. If a source or dependency is unavailable, identify the exact missing prerequisite and preserve a useful diagnostic report.

## 19. Risks and decisions

| Risk | Impact | Mitigation |
|---|---|---|
| A structure lacks the required state or assembly | A plausible-looking shot misrepresents the mechanism | Compare candidates, record missing regions and mark modeled steps |
| ProteinBlender linkers distort | Motion appears broken | Measure boundaries and use constrained paths or revised poses |
| A source API changes or is unavailable | New assets cannot be discovered | Pin schemas where possible, cache metadata and support explicit imports |
| NIH 3D asset terms vary | A model may be unsuitable for distribution | Record entry-specific terms and review intended use |
| A packing recipe implies false spatial precision | Viewers infer an observed arrangement | Label procedural context and validate bounds |
| GPU memory is exhausted | Production render fails | Benchmark a short segment, use instancing and level of detail, checkpoint frames |
| Blender extension APIs diverge | Integrated scene generation breaks | Pin profiles and test adapters against exact versions |
| Visual scores dominate scientific suitability | An attractive candidate is biologically wrong | Separate hard constraints from presentation preferences |
| A motion is mistaken for measured kinetics | Scientific trust is reduced | Preserve evidence labels and source-time mapping |
| Manual edits escape the configuration | Shot cannot be reproduced | Capture edits in versioned scenes or scripts and document manual steps |

### 19.1 Decisions to make during implementation

Choose exact package versions, schema names, cache storage paths and worker process boundaries after checking the target environment. Decide whether a source adapter needs a full automated connector or a documented import path. Record the decision, alternatives, evidence and consequences.

For each biological shot, select organism, assembly, state mapping and desired level of mechanistic detail. When evidence cannot support the requested detail, present the options and record the decision. Avoid expanding scope automatically to a full molecular simulation.

## 20. Definition of done for Pass 2

Track three separate decisions. A technical milestone can pass when its automated and documented checks pass. Each shot requires its own scientific and visual acceptance. The project owner makes the final Pass 2 acceptance decision. A blocked shot remains blocked, even when its status has been reviewed.

Pass 2 is complete when the following conditions are met for the agreed scope. Any change to that scope needs an explicit owner decision and a record of the original deliverable, reason, consequences and remaining work.

1. The toolkit has versioned schemas, a documented Python interface and a usable command-line workflow.
2. PDB discovery, selection, retrieval, validation and local reuse work on representative requests.
3. NIH 3D and cellPACK are supported through validated adapters or documented import paths appropriate to the selected shots.
4. Scientific preparation records source identity, mappings, units, transformations and uncertainty.
5. The scene builder creates editable scenes and reopens them with the intended geometry and motion.
6. Motion controllers support trajectories, modeled transitions and repeatable mechanical phases with checks.
7. Workbench and EEVEE previews and Cycles production candidates produce verified outputs with recorded settings and device use.
8. Each of the seven primary shots has an editable scene, configuration, source manifest, preview video and separate scientific and visual review records. An unresolved shot is reported as blocked and prevents full-scope acceptance unless the owner explicitly approves a scope exception.
9. Scientific and visual reviews are recorded independently for each shot.
10. Automated tests cover normal operation, invalid input, changed inputs, source failures and resume behavior.
11. Setup and recovery instructions allow a new operator to reproduce a small representative shot.
12. The final report identifies remaining limitations, rights questions and recommended follow-on work.

The project owner decides whether a documented limitation is acceptable for release. A blocked scientific claim remains blocked until evidence or scope changes. An accepted scope exception produces a release with exceptions, with the remaining work visible. It does not convert the blocked shot into an accepted shot. Technical completion does not grant permission to publish restricted assets.

## 21. Handoff and maintenance

Deliver a repository guide, environment lock records, schema reference, source adapter documentation, example configurations and a troubleshooting guide. Include the exact commands used for the pilot and each accepted shot. Keep sample data small and redistributable, with acquisition instructions for larger assets.

Maintain a change log for schema and interface changes. Provide migrations or clear rejection for older records. Preserve source files and previous review decisions when a shot is revised. Record who or what approved each revision.

A future developer should be able to answer five questions from the artifacts alone.

- What biological story was requested?
- Which structures and trajectories were used, and why?
- Which movements are observed, simulated, modeled or illustrative?
- How can the scene and renders be reproduced?
- What remains uncertain or unapproved?

## 22. References

### Project records

- [Molecular Machinery Animation Framework V3](https://github.com/MarcusFunt/molecular-animation-pass1/blob/main/PLAN.md)
- [Pass 1 closure review](https://github.com/MarcusFunt/molecular-animation-pass1/blob/main/reports/PASS1_CLOSURE_REVIEW.md)
- [Pass 1 source and attribution register](https://github.com/MarcusFunt/molecular-animation-pass1/blob/main/DATA_SOURCES.md)
- [Pass 1 renderer benchmarks](https://github.com/MarcusFunt/molecular-animation-pass1/blob/main/reports/closure-20261215/benchmark-review.md)
- [Pass 1 license and distribution review](https://github.com/MarcusFunt/molecular-animation-pass1/blob/main/reports/closure-20261215/license-and-distribution.md)

### Source and tool documentation

- [RCSB PDB Web APIs](https://www.rcsb.org/docs/programmatic-access/web-apis-overview)
- [RCSB PDB Search API](https://search.rcsb.org/) and [Data API](https://data.rcsb.org/)
- [NIH 3D](https://3d.nih.gov/), [FAQ](https://3d.nih.gov/faqs) and [terms](https://3d.nih.gov/terms)
- [cellPACK documentation](https://mesoscope.github.io/cellpack/)
- [Molecular Nodes Python API](https://bradyajohnston.github.io/MolecularNodes/api/)
- [ProteinBlender](https://github.com/Animation-Lab/ProteinBlender), [nodebpy](https://github.com/BradyAJohnston/nodebpy) and [databpy](https://github.com/BradyAJohnston/databpy)
- [MDAnalysis](https://www.mdanalysis.org/), [MDTraj](https://mdtraj.org/) and [OpenMM](https://openmm.org/)
- [Blender documentation](https://docs.blender.org/) and [FFmpeg documentation](https://ffmpeg.org/documentation.html)
- [Chignolin trajectory source, Iida v0.2](https://doi.org/10.5281/zenodo.6349893)

## 23. Authorization and next decision

This specification records the implementation direction. The current request updates the specification only. It does not start Pass 2, change the existing repository name or authorize external publication. When the owner explicitly requests implementation, begin with Stage 2A and the startup checklist in Section 24. Confirm the current workspace and pinned baseline, preserve Pass 1 evidence and record approved scope changes before implementing them.

---

## 24. Implementation readiness and acceptance guide

### 24.1 Decisions incorporated in version 1.1

The review suggestions were evaluated against the original goals and Pass 1 evidence. The following decisions guide implementation.

| Suggestion | Decision | Application |
|---|---|---|
| Myosin V reference | Adopt with qualification | Investigate Va for classic processive walking. Retain the Vc fixture for its actual state and verify construct compatibility. |
| ATP synthase state series | Adopt | Review the human composite states as snapshots and validate role mappings before modeling motion. |
| Visual direction | Adopt | Separate inspection, explanatory and production views while keeping visual conventions adjustable. |
| Early complete workflow | Adopt with qualification | Use the small AdK pilot first. Investigate ATP synthase feasibility early without making a flagship preview a prerequisite for the pilot. |
| Motion method and evidence | Adopt | Record construction, evidence and timing separately for each phase. |
| Completion criteria | Adopt | Separate technical results, shot acceptance and owner acceptance. A reviewed blocked shot remains blocked. |
| Negative controls | Adopt | Add intentionally invalid fixtures with expected diagnostics. |
| Blender worker contract | Adopt in minimal form | Use versioned local requests and results with tested compatibility profiles. |
| Portable editable scenes | Adopt | Reopen a relocated package and preserve accepted manual edits with explicit provenance. |
| Cache and review invalidation | Adopt | Track dependencies and test selective regeneration and interrupted rendering. |
| Render budgets | Adopt with qualification | Measure each shot and set configurable budgets. Static benchmark timings are not delivery guarantees. |
| Agent interface | Adopt incrementally | Test Python and CLI during the pilot. A language-model service remains optional. |
| Source integrations | Adopt selectively | Build PDB support first. Use documented imports for NIH 3D and cellPACK when sufficient. |
| Shot-specific review | Adopt with qualification | Treat accessions as research leads until identity, evidence, compatibility and rights are checked. |

The original staged architecture remains the organizing plan. The suggestions do not require a separate framework for every source or a fixed production order for all biological shots.

### 24.2 Blender worker contract

Start with a local, file-based protocol. Define a schema version and a job ID for each request. The caller supplies an allowlisted operation, a validated input manifest, an output directory, required artifacts and a compatibility profile ID. The worker reports its actual executable and versions, status, progress, artifact paths and hashes, warnings and structured errors. Use a nonzero process exit for an unhandled failure and validate the result file independently of the exit status.

Initial operations should cover environment probing, scene construction, scene inspection and rendering. Keep scientific preparation outside Blender where dependencies require it. Validate paths and schemas before launching the worker. Use argument lists for process invocation and avoid evaluating arbitrary commands from downloaded metadata.

A compatibility profile records the Blender executable and build, embedded Python, extension versions, relevant numerical dependencies, operating system and tested rendering devices. Run the probe within that executable and perform one real scene operation. Keep incompatible extension combinations in separate profiles. Record the tested operation and result, including whether GPU rendering actually occurred. Recheck the profile when any relevant version changes.

A minimal request can identify the scene build operation, schema version, job ID, input manifest, output directory and profile ID. The corresponding result identifies the same job, status, artifact hashes and diagnostics. Define the actual schema in Stage 2A and test version mismatch, missing inputs, invalid paths and unexpected worker termination. Write the final result atomically so a partial file cannot mark a job complete.

The worker need not provide a network service or a general-purpose remote execution interface. Add complexity only when a demonstrated workflow requires it.

### 24.3 Pilot and selective regeneration

The AdK pilot is the first end-to-end test. Start from the recorded 4AKE and 1AKE inputs and the externally modeled path, retaining the Pass 1 limitations and provenance. Prepare a manifest, construct the scene, save and reopen it, render a short preview, validate the frames and record a review. Compare sampled evaluated coordinates against the prepared data using declared tolerances.

Then change only the camera. Demonstrate that source data, preparation and scientific motion results are reused while the affected scene, renders and visual review are invalidated. Change a chain mapping in a separate test and demonstrate invalidation of dependent preparation, motion and scientific review. An unchanged unrelated asset should remain reusable.

Interrupt a small real Blender render after some valid frames exist. Introduce a truncated frame and resume. Verify that only valid frames with matching inputs are reused, the truncated frame is replaced and the finished sequence decodes. Repeat with a changed render profile or shot hash and verify that stale frames are rejected. Preserve the logs and results of both runs.

The pilot is complete when the Python and CLI paths produce equivalent identities and diagnostics for the same inputs, the saved scene reopens and the preview and review records can be inspected. Exercise a request that leaves organism or mechanism ambiguous. Return a selection-needed state with stable candidate IDs and reasons. A human or agent can resolve it through the documented interface.

### 24.4 Shot acceptance checklist

For each primary shot, retain the Section 14 deliverables. The initial target is 120–240 frames at 24 fps, giving 5–10 seconds. Record any agreed shorter shot and its rationale. A valid encoded video must have the expected frame count, frame rate and duration within one frame of the intended duration. Each shot needs a source manifest, editable scene, reproducible configuration, numerical diagnostics, scientific review and visual review. Record exact input and output hashes.

The checks below define what to inspect. Set representation-specific numeric tolerances before testing, record measured values and thresholds, and include representative negative controls. Where a claim cannot be measured automatically, mark it for human review.

| Shot | Minimum mechanism and evidence | Acceptance checks |
|---|---|---|
| Myosin V | Show coordinated heads advancing along a polarized actin track. Select compatible Va evidence for the classic processive story or record a justified alternative. Label reconstructed phases. | Evaluate at least two cycles for a reusable controller. Check head ordering, attachment and release intervals, net advancement, linker distortion, clashes and continuity in the track-relative frame. Review fixed-camera playback. |
| Myosin II | Show an actin-relative power stroke and reset or release, with an explanation of filament sliding. Keep its mechanism separate from myosin V. | Map common motor regions and lever-arm coverage across selected states. Check actin contact, lever orientation and reset continuity. Record limitations from missing light chains or construct differences. |
| ATP synthase | Show an oriented membrane, rotor, stator and catalytic region. Explain proton flow and ATP formation at a supported or explicitly schematic level. | Map candidate states in a common membrane frame. Check rotor motion relative to stator, site assignments, orientation and continuity. Reject swapped rotor and stator roles. Do not infer continuous timing from state labels alone. |
| Protein folding | Show a documented unfolded-to-folded event from a matched trajectory and topology. Preserve original times and distinguish display retiming. | Verify the selected Chignolin interval, frame mapping, finite coordinates, alignment, RMSD and native-contact definitions. Retain the unscaled analysis plot and inspect interpolation. A modeled morph alone cannot pass the MD folding claim. |
| Transcription | Show polymerase-relative DNA movement and RNA emergence with an explicit reconstructed growth model where needed. | Verify template and non-template directions, RNA identity, bubble behavior, exit path and continuity. Use a polymerase-centered frame for checks and record omitted steps. |
| Translation | Show mRNA reading, tRNA movement and an emerging polypeptide using compatible ribosome states. | Check organism and chain mapping, binding-site assignments, direction and continuity. Distinguish translocation from peptide growth and record omitted stages. |
| Mitochondria | Show a crista segment with matrix and intermembrane-space orientation, electron-transport context, gradient and ATP synthase. | Check membrane topology, orientation, placement and scale. Label inferred arrangements and schematic proton cues. Benchmark minimal and denser variants separately. |

A failed geometric check requires investigation or a documented, scientifically justified exception to that check. Passing geometry alone does not establish a mechanism. Review source evidence and the intended claim independently.

### 24.5 Scientific negative controls

Keep small fixtures that intentionally contain a wrong chain mapping, unit conversion, assembly transform, source ordering, linker distortion or unintended contact. Add reversed membrane orientation and incorrect rotor assignment where applicable. Each fixture specifies the expected diagnostic and affected record. Verify that valid fixtures pass and invalid fixtures fail or warn exactly as declared.

Compare introduced errors with outliers already present in the source. Store the source baseline, selections, exclusions and thresholds in the report. Choose tolerances appropriate to the chemistry and representation. A coarse surface collision test and an atom-level bond test answer different questions.

### 24.6 Render settings and resource decisions

Use the profiles in Section 13 as initial settings. For Workbench, pin lighting, color mode and antialiasing. For EEVEE, pin render samples, shadows and the material settings used for visual review. For Cycles, pin samples, denoising, device, bounce limits and relevant light settings. Record the actual settings in the job manifest. The implementation may tune them after measuring representative scenes.

Before a long render, measure a representative still and a short consecutive segment. Record preparation time, first-frame time, warm median, observed RAM and VRAM, device use, fallback and output bytes. Estimate total storage from the sample and retain the estimate method. Set configurable limits for time, storage and memory, including whether CPU fallback is allowed. Stop or pause safely when a limit is exceeded.

For production, retain linear image masters and record the display transform, exposure, look, encoding conversion and video color tags. Verify a decoded review frame against the approved display appearance. Record any intentional difference between preview and production.

### 24.7 Release decisions

Keep a status for each technical stage, each shot's scientific review and each shot's visual review. Use passed, failed, blocked and unverified for technical checks where appropriate. Use approved, needs work and unreviewed for human reviews. Record who made the decision, the date, artifact identities and outstanding issues.

Full-scope Pass 2 acceptance requires the seven primary shots and the Section 20 technical deliverables. The owner may explicitly approve a reduced scope. In that case, identify the release as accepted with scope exceptions and list each missing deliverable, reason and follow-on work. A blocked shot or unsupported claim retains its blocked status. An automated report cannot grant owner acceptance.

### 24.8 Startup checklist

1. Confirm the working repository, branch, revision and target workspace. Preserve Pass 1 evidence and existing user changes.
2. Inspect the installed toolchain and record exact versions, executable paths and compatibility profiles. Lock the selected dependencies before testing.
3. Establish Stage 2A schemas, local fixtures, environment checks and basic Python and CLI entry points. Run their tests in an isolated environment.
4. Implement the minimal Blender worker and complete the AdK pilot described in Section 24.3. Record scientific and visual review separately.
5. Exercise selective invalidation, negative controls and real render recovery. Resolve failures before expanding the shared contracts.
6. Review ATP synthase state mappings early when feasible. Proceed with biological shots in an order informed by evidence readiness and owner priorities.
7. Complete the remaining stages, run clean-environment reproduction and collect the release decisions described in Section 24.7.

The startup checklist specifies the first implementation work after authorization. This document contains no claim that these Pass 2 steps have been executed.

### 24.9 Scientific source notes

The following sources support candidate selection and should be checked again when preparing a shot.

- [Myosin Vc processivity study](https://pubmed.ncbi.nlm.nih.gov/18079121/) and [coordinated Vc transport on actin bundles](https://pubmed.ncbi.nlm.nih.gov/28476885/) distinguish assay and ensemble context. The [Va rigor](https://www.rcsb.org/structure/7PLT), [post-rigor](https://www.rcsb.org/structure/7PMD) and related [7PLU](https://www.rcsb.org/structure/7PLU) and [7PME](https://www.rcsb.org/structure/7PME) entries require construct and actin-context checks.
- The [human ATP synthase structural study](https://pubmed.ncbi.nlm.nih.gov/37244256/) provides the composite state leads in Section 14.9. The states are structural observations and do not supply a continuous time trajectory.
- The [7ST6 ribosome structure](https://www.rcsb.org/structure/7ST6) and [5GUP respiratory supercomplex](https://www.rcsb.org/structure/5GUP) are starting points for compatibility and context review.
- The [RCSB API overview](https://www.rcsb.org/docs/programmatic-access/web-apis-overview), [mmCIF guide](https://mmcif.pdb.org/docs/user-guide/guide.html), [NIH 3D terms](https://3d.nih.gov/terms) and [cellPACK documentation](https://mesoscope.github.io/cellpack/) guide source handling. Verify current access methods and entry-specific rights during implementation.
