# Independent evidence and playback review

The Codex review examined the seven current production videos, their source mappings, the recorded numerical screens and the cited structural studies. The individual scientific and visual records in each shot folder identify the exact video hash and preserve earlier decisions.

All 1,104 frames were decoded and inspected in sequential contact sheets. Playback-scale samples were also examined. The reproducible [decoded screen](../../manifests/pass2-independent-playback-screen-20261217.json) measures adjacent-frame changes and flags long static spans and abrupt transitions. A small moving cue can leave the whole frame nearly static, so the measurements require visual interpretation.

| Shot | Scientific evidence and limits | Continuous visual findings |
|---|---|---|
| Myosin V | [7PLT](https://www.rcsb.org/structure/7PLT) and [7PMD](https://www.rcsb.org/structure/7PMD) provide bound and comparison states. The [6C1D](https://www.rcsb.org/structure/6C1D) actin reference comes from a different myosin study. The gait and linkage are modeled. | Colored heads alternate along the track. They overlap in projection during crossover, and the thin linkage is difficult to follow. |
| Myosin II | [8EFH](https://www.rcsb.org/structure/8EFH) and [9I8P](https://www.rcsb.org/structure/9I8P) support the structural comparison. The pivot, stroke timing and reset are illustrative. | The lever angle changes against the track. The short lever and initial dwell make the stroke subtle in the overview. |
| ATP synthase | [8H9T](https://www.rcsb.org/structure/8H9T) and the [state comparison](ATP_SYNTHASE_STATES.md) constrain relative orientations. The rigid rotation and chemical cues are illustrative. | Rotor motion is visible. The proton and ligand cues are small, and the grid crosses the membrane region. |
| Folding | [Iida's trajectory](https://doi.org/10.5281/zenodo.6349893) supplies 120 selected samples. The other display poses are interpolated. The [continuity screen](FOLDING_CONTINUITY_REVIEW.md) covers C-alpha geometry. | The trace changes from extended to compact across 240 frames. The modeled-pose disclosure remains visible. |
| Transcription | [1Y77](https://www.rcsb.org/structure/1Y77) constrains the mapped strands and RNA exit path. Travel and extension are modeled. | The orange extension changes in the cutaway. DNA travel and the exit path are subtle at overview scale. |
| Translation | [7ST6](https://www.rcsb.org/structure/7ST6) and [7ST2](https://www.rcsb.org/structure/7ST2) supply aligned comparison states. The rigid paths omit EF-G and chemistry. | The tRNA traces shift in a crowded cutaway. The peptide cue is small and warrants a closer view. |
| Mitochondria | [5GUP](https://www.rcsb.org/structure/5GUP) and [8H9T](https://www.rcsb.org/structure/8H9T) come from different species. The membrane layout and offset guides are inferred. | Opposing markers move against a stable grid. The markers are small and the molecular structures remain static. |

These are automated evidence reviews with a needs-work decision for each shot. They do not establish qualified scientific or human visual approval. A qualified scientific reviewer and a visual reviewer must assess the exact videos at normal speed and record their own decisions before owner acceptance.

To repeat the screen after retrieving the videos, run `python -B -m bioadk.playback_screen --ffmpeg PATH_TO_FFMPEG --output OUTPUT.json`. To verify every packaged master, run `python -B -m bioadk.release_status --verify-masters --output STATUS.json` after `git lfs pull`.
