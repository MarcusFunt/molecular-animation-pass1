# Pass 2 status

The seven primary scenes, source preparation, motion controllers, previews and production candidates are available in [deliverables](../../deliverables/pass2/). Each shot includes an editable scene, source evidence, a scientific check, a scene inspection, a production video and separate scientific and visual reviews. The [shot status](shot-status.json) records the verified artifact hashes and review decisions. The [reproduction report](../../manifests/pass2-reproducibility.json) compares two fresh preparations by hash.

The [invalidation report](../../manifests/pass2-invalidation.json) exercises camera and chain mapping changes using each structural shot. The [ATP state comparison](ATP_SYNTHASE_STATES.md) was reproduced with an identical output hash.

A [fresh science environment](../../manifests/pass2-clean-environment.json) reproduced the six structural scene specifications from the cached, pinned inputs and completed the AdK pilot. The [selection example](SELECTION.md) records an ambiguous request and a resolved choice.

The [final clean reproduction](../../manifests/pass2-final-clean-reproducibility.json) covers the revised myosin V linkage and mitochondrial guides. The [linkage review](MYOSIN_LINKAGE_REVIEW.md), [shape state review](SHAPE_STATE_REVIEW.md) and [flow guide review](FLOW_GUIDES_REVIEW.md) record defects found during production checks.

| Shot | Technical evidence | Review limitations |
|---|---|---|
| Myosin V | Two cycles; seam, head clearance, linkage and binding proximity pass | Linkage and kinetics are illustrative |
| Myosin II | Registered motor and pivoted lever; proximity screen passes | Stroke distance and reset timing are illustrative |
| ATP synthase | Rotor and stator roles, rotation and proton direction checked | Ligand and proton cues are schematic |
| Folding | Selected Chignolin interval; continuity and nonlocal screens pass | Inserted poses are display interpolation |
| Transcription | Strand roles and travel direction checked | Bubble changes and RNA growth are modeled |
| Translation | 16S alignment, tRNA identities and displacement checked | Rigid paths and peptide cue omit EF-G and chemistry |
| Mitochondria | Opposed proton paths and membrane context checked | Mixed-species layout and density are inferred |

The [ATP state comparison](ATP_SYNTHASE_STATES.md) records the common frame, symmetry alternatives and deposited nucleotide proximity for four structures.

The production candidates use 1080p, 24 fps, Cycles OptiX and 32 samples with linear EXR masters. The 128 sample target remains available. Each package includes a master index and EXRs in Git LFS. Run `git lfs pull` after cloning. Target-profile segment benchmarks are recorded per shot. The denser mitochondrial benchmark is documented in [resources](RESOURCES.md). The [decoded playback screen](../../manifests/pass2-playback-screen.json) records motion and flags for inspection; it does not grant visual approval.

The [verification record](../../manifests/pass2-test-results.json) links the earlier passing tests, 1,104 verified masters and clean reproduction. The [independent review](INDEPENDENT_REVIEW_20261217.md) inspected all decoded frames and records remaining scientific and visual findings. The playback screen found no abrupt transitions at its threshold. Near-static spans and small cues need interpretation at normal playback speed.

## Remaining acceptance

A qualified scientific reviewer and a visual reviewer must review the exact delivered artifacts, including continuous playback. Record decisions against the hashes and resolve any findings. The owner then decides acceptance. The Codex reviews do not constitute human or owner approval. Accepted owner decisions verify every master by SHA-256.

Use the [distribution register](DISTRIBUTION.md) for Pass 2 credits and historical restrictions. The full 128 sample target can be rendered if the owner chooses it over the measured 32 sample profile. The [runbook](RUNBOOK.md) explains how to record each review and the final owner decision.
