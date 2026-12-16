# Pass 2 status

The seven primary scenes, source preparation, motion controllers and previews are available in [deliverables](../../deliverables/pass2/). Each folder includes a scientific check, a scene inspection, separate preliminary reviews and source evidence. The [reproduction report](../../manifests/pass2-reproducibility.json) compares two fresh preparations by hash.

The [invalidation report](../../manifests/pass2-invalidation.json) exercises camera and chain mapping changes using each structural shot. The [ATP state comparison](ATP_SYNTHASE_STATES.md) was reproduced with an identical output hash.

A [fresh science environment](../../manifests/pass2-clean-environment.json) reproduced the six structural scene specifications from the cached, pinned inputs and completed the AdK pilot. The [selection example](SELECTION.md) records an ambiguous request and a resolved choice.

The [final clean reproduction](../../manifests/pass2-final-clean-reproducibility.json) also covers the revised mitochondrial guides. The [shape state review](SHAPE_STATE_REVIEW.md) and [flow guide review](FLOW_GUIDES_REVIEW.md) record the visual defects found during production checks.

| Shot | Technical evidence | Review limitations |
|---|---|---|
| Myosin V | Two cycles; translated seam and coarse binding proximity pass | Dimer linkage and kinetics are modeled or omitted |
| Myosin II | Registered motor and pivoted lever; proximity screen passes | Stroke distance and reset timing are illustrative |
| ATP synthase | Rotor and stator roles, rotation and proton direction checked | Ligand and proton cues are schematic |
| Folding | Selected Chignolin interval; continuity and nonlocal screens pass | Inserted poses are display interpolation |
| Transcription | Strand roles and travel direction checked | Bubble changes and RNA growth are modeled |
| Translation | 16S alignment, tRNA identities and displacement checked | Rigid paths and peptide cue omit EF-G and chemistry |
| Mitochondria | Opposed proton paths and membrane context checked | Mixed-species layout and density are inferred |

The [ATP state comparison](ATP_SYNTHASE_STATES.md) records the common frame, symmetry alternatives and deposited nucleotide proximity for four structures.

The production profile is 1080p, 24 fps, Cycles OptiX, 32 samples with linear EXR masters. The 128 sample target remains available. Completed packages include a master index and EXRs in Git LFS. Run `git lfs pull` after cloning. Target-profile segment benchmarks are recorded per shot. The denser mitochondrial benchmark is documented in [resources](RESOURCES.md).

## Remaining acceptance

A qualified scientific reviewer and a visual reviewer must review the exact delivered artifacts, including continuous playback. Record decisions against the hashes and resolve any findings. The owner then decides acceptance and any scope exceptions. Preliminary Codex reviews do not constitute human or owner approval.

Production images and source permissions should be checked for the intended distribution. The full 128 sample target can be rendered if the owner chooses it over the measured 32 sample profile.
