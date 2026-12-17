# BioADK — Biological Animation Development Kit

BioADK builds and documents molecular animation scenes from pinned structural and trajectory sources. Main includes the seven Pass 2 production candidates, editable scenes, source mappings, previews, production videos and linear EXR masters in Git LFS.

- [Pass 2 deliverables](deliverables/pass2/) and [guide](docs/pass2/README.md)
- [Current status](docs/pass2/STATUS.md) and [verified shot status](docs/pass2/shot-status.json)
- [Independent evidence and continuous playback review](docs/pass2/INDEPENDENT_REVIEW_20261217.md)
- [Source permissions and attribution](docs/pass2/DISTRIBUTION.md)
- [Reproduction and acceptance runbook](docs/pass2/RUNBOOK.md)
- [RCSB scientific discovery](docs/rcsb/SCIENTIFIC_DISCOVERY.md)
- [CPU checks](https://github.com/MarcusFunt/molecular-animation-pass1/actions/workflows/bioadk-cpu.yml)

Merged main includes the release hardening in [PR #4](https://github.com/MarcusFunt/molecular-animation-pass1/pull/4) and source notices in [PR #5](https://github.com/MarcusFunt/molecular-animation-pass1/pull/5). The seven 1080p, 24 fps production candidates include 1,104 linear EXR masters in Git LFS. The evidence review records open scientific and visual findings. Qualified human reviews and owner acceptance remain pending. Retrieve the masters with `git lfs pull` and verify them with `python -B -m bioadk.release_status --verify-masters --output STATUS.json`. Owner acceptance verifies every master and requires approved human reviews for every shot.

The publication inventory covers canonical Git blobs, including LFS pointers. Run `python -B tools/generate_publication_inventory.py --check` to verify it. Stage intended changes before regenerating it.

## Historical Pass 1

The following describes the earlier workstation tests and publication. Historical third-party material has the distribution limitations documented in the [permissions register](docs/pass2/DISTRIBUTION.md).

Independent tests of molecular animation, structural analysis, simulation and rendering tools on a Windows RTX 3060 workstation. The final targeted run passed 25 steps and 19 unit tests. The earlier 143-pass catalogue is historical.

## Start here

- [Pass 1 closure review](reports/PASS1_CLOSURE_REVIEW.md)
- [Final source snapshot](reports/closure-final-20261215/source-snapshot.json)
- [Corrected clip review](reports/closure-final-20261215/visual-review.md)
- [Coverage and motion capabilities](reports/closure-20261215/coverage-and-capabilities.md)
- [Historical test catalogue](reports/closure-20261215/test-catalogue.json)
- [Visual review and corrected clips](visual_improvements/deliverables/)
- [Renderer benchmarks](reports/closure-20261215/benchmark-review.md)
- [Installation manifests and locks](manifests/)
- [Data sources and attribution](DATA_SOURCES.md)
- [Historical final review](reports/PASS1_FINAL_REVIEW.md)

## Preview images

![Chignolin folding sample](reports/visual_review/folding.png)

![Adenylate kinase constrained transition](reports/visual_review/adk_relaxed.png)

![Illustrative motor cycle](reports/visual_review/motor_cycle.png)

![Gala membrane scene](reports/visual_review/gala_membrane.png)

## Review videos

Click a file to view or download it on GitHub.

- [adk_deposited_md.mp4](runs/20261215-115735/videos/adk_deposited_md.mp4)
- [adk_morph.mp4](runs/20261215-115735/videos/adk_morph.mp4)
- [adk_relaxed_motion.mp4](runs/20261215-115735/videos/adk_relaxed_motion.mp4)
- [amadeus_channelrhodopsin.mp4](runs/20261215-115735/videos/amadeus_channelrhodopsin.mp4)
- [amadeus_cycle.mp4](runs/20261215-115735/videos/amadeus_cycle.mp4)
- [amadeus_f03.mp4](runs/20261215-115735/videos/amadeus_f03.mp4)
- [amadeus_hinge.mp4](runs/20261215-115735/videos/amadeus_hinge.mp4)
- [amadeus_morph.mp4](runs/20261215-115735/videos/amadeus_morph.mp4)
- [benchmark_cycles.mp4](runs/20261215-115735/videos/benchmark_cycles.mp4)
- [benchmark_eevee.mp4](runs/20261215-115735/videos/benchmark_eevee.mp4)
- [benchmark_workbench.mp4](runs/20261215-115735/videos/benchmark_workbench.mp4)
- [chignolin_folding.mp4](runs/20261215-115735/videos/chignolin_folding.mp4)
- [F04_illustrative.mp4](runs/20261215-115735/videos/F04_illustrative.mp4)
- [mechanical_cycle.mp4](runs/20261215-115735/videos/mechanical_cycle.mp4)
- [molstories_viewer.mp4](runs/20261215-115735/videos/molstories_viewer.mp4)
- [nodebpy_animation.mp4](runs/20261215-115735/videos/nodebpy_animation.mp4)
- [openmm_trajectory.mp4](runs/20261215-115735/videos/openmm_trajectory.mp4)
- [proteinblender_domain.mp4](runs/20261215-115735/videos/proteinblender_domain.mp4)
- [proteinblender_morphset.mp4](runs/20261215-115735/videos/proteinblender_morphset.mp4)
- [proteinmotion.mp4](runs/20261215-115735/videos/proteinmotion.mp4)
- [proteinmotion_cycle.mp4](runs/20261215-115735/videos/proteinmotion_cycle.mp4)
- [proteinmotion_f03.mp4](runs/20261215-115735/videos/proteinmotion_f03.mp4)
- [proteinmotion_hinge.mp4](runs/20261215-115735/videos/proteinmotion_hinge.mp4)
- [proteinmotion_morph.mp4](runs/20261215-115735/videos/proteinmotion_morph.mp4)
- [simularium_viewer.mp4](runs/20261215-115735/videos/simularium_viewer.mp4)
- [workbench.mp4](runs/20261215-115735/videos/workbench.mp4)

## Reproduce the tests

The runner is [tests/run_pass1.py](tests/run_pass1.py). It invokes independent tests using the installed environments, writes logs and video outputs, and checks their artifacts. The original Windows workspace was D:\projects\molecular-animation\pass1 and the Blender executable was at D:\Apps\Blender-5.2.4\blender-5.2.4-windows-x64\blender.exe. The scripts contain these paths. Adjust the paths and install the pinned dependencies for another machine. The runner does not install all dependencies from scratch. Review the installation scripts before executing them.

On the original workstation, from the original workspace:

    .\environments\science\Scripts\python.exe -u .\tests\run_pass1.py

The source archive for the folding trajectory is attached in two parts to the [pass1-data-v1 release](https://github.com/MarcusFunt/molecular-animation-pass1/releases/tag/pass1-data-v1). See [DATA_SOURCES.md](DATA_SOURCES.md) for attribution and the release notes for reconstruction. The original is also available from Zenodo.

## Scope of this publication

The repository includes project scripts, scenes, generated images, EXR masters, videos, reports, logs and scientific fixtures. Local user paths and workstation labels were redacted in text records. Backup files and duplicate installation caches were omitted. Installed software, virtual environments and full third-party checkouts are excluded. Their exact sources and versions are recorded in the manifests. Third-party terms remain applicable to their respective files.

## Visual improvements

See [the visual improvement report](visual_improvements/VISUAL_IMPROVEMENTS.md) and [the review outputs](visual_improvements/README.md) for the refined diagnostics, videos and benchmark evidence.
