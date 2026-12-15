# Pass 1 visual improvements

These are independent diagnostic extensions to the recorded Pass 1 tests. Original test outputs remain available. No Pass 2 framework was built.

## Results

- 11 encoded videos decoded and checked at 1280 × 720, 24 fps.
- Eleven videos include fixed-view AdK comparisons, two orthogonal views, Chignolin, ProteinBlender controller diagnostics, the schematic rotor, ProDy, OpenMM and the assembly orbit.
- Membrane context and cutaway stills, matched renderer comparisons and original EXR crops are included.
- The linear AdK display has 161 flagged backbone bond-frames. The refined display has 0.
- Maximum relative backbone bond change is 54.3% for linear and 4.9% for refined display samples.
- 2 inserted midpoint required restraint optimization. All 24 original samples are preserved.
- The tested nonlocal heavy-atom screen found no pairs below 2 Å in the refined display frames.

## Renderer comparison

| Engine | First frame | Warm median | Settings |
|---|---:|---:|---|
| BLENDER_WORKBENCH | 0.706 s | 0.037 s | Studio shading |
| BLENDER_EEVEE | 0.222 s | 0.130 s | 16 samples |
| CYCLES | 1.314 s | 1.277 s | 32 samples, OptiX, denoising |

Same 960 × 540 scene, camera and four frames. Workbench uses studio shading. EEVEE and Cycles use scene lighting. Timings are local measurements and include a small sample of warm frames.
Peak observed system-wide GPU memory was 11118 MiB. Other processes may contribute.

## Review decisions

| Review finding | Change | Remaining limit |
|---|---|---|
| Motion hard to distinguish | Fixed camera, colored domains and linker boundaries, orthogonal views | Cα display splines omit side chains and secondary-structure assignment |
| Smooth morph conceals geometry problems | Plot of a selected backbone bond and restrained display midpoints | Interpolation is a model, and the screen excludes hydrogens, ligands, disulfides and nonstandard bonds |
| Folding time and contacts unclear | Source-time labels, sequence-colored Cα sites and reference contact map | One selected trajectory segment does not establish a folding rate |
| Controller regions hard to identify | Saved ProteinBlender controller transforms applied to a color-coded Cα trace with pivot markers | Display reconstruction does not validate linker mechanics |
| Rotor phase unclear | Fixed axis, phase ticks and distance graph | Schematic tangency only, no forces or chemistry |
| Membrane obscures protein | Muted lipids and a foreground instance cutaway | Orientation is inferred and lipids are schematic |
| Renderer profiles confounded | Matched scene and resolution, original EXR pixel checks and crops | Engine lighting differs and camera motion prevents direct noise estimation |
| ProDy and OpenMM motion difficult to see | Mode animation with stated amplitude and 5× OpenMM displacement display | Mode timing is illustrative and OpenMM spans only 0.2 ps |
| Large assembly framing | Wider camera envelope and chain colors | Static 4,999-site selection, camera motion only |

## Evidence and limits

- `data/geometry-screen.json` and `data/refinement.json` record the display screen and midpoint decisions.
- `benchmark/benchmark.json` records timing and system-wide GPU sampling.
- `exr_review/exr-inspection.json` records finite-value checks for 24 original 1920 × 1080 linear EXRs. The crop sheet uses AgX display conversion.
- `deliverables/validation.json` records video decoding, dimensions, frame count and nonblank checks.
- Screens are diagnostic. The modeled AdK path has no demonstrated biological kinetics or energetic validation.
- Visual sampling covers selected frames. Human artistic approval and full scientific validation remain open.
- Myosin stepping, ATP synthesis, transcription and translation remain outside these Pass 1 improvements.

## Sources

4AKE and 1AKE chain A provide AdK endpoints. DIMS samples use the existing F03 fixture. Chignolin uses the attributed Iida dataset and 5AWL reference. Ubiquitin uses 1UBQ and the saved OpenMM trajectory. The assembly uses the existing 8H9T selection. See the parent repository DATA_SOURCES.md and release attachments for attribution and original data.
