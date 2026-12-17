# Setup and reproduction

Run from the repository root in PowerShell. The core requires Python 3.11. The scientific environment also needs the packages pinned in `manifests/science.lock.txt`. The tested workstation used Blender 5.2.4, FFmpeg and ffprobe 8.1, and an RTX 3060.

    py -3.11 -m venv .venv
    .\.venv\Scripts\python.exe -m unittest discover -s bioadk_tests -v

Create a separate science environment and install the lock. Set these paths to the installed executables and the matched Chignolin source directory:

    $BioScience = 'C:/path/to/science/Scripts/python.exe'
    $BioBlender = 'C:/path/to/blender.exe'
    $BioFfmpeg = (Get-Command ffmpeg.exe).Source
    $BioFfprobe = (Get-Command ffprobe.exe).Source
    $BioChignolin = 'C:/path/to/chignolin'
    $env:BIOADK_THREADS = '8'

## Six structural shots

Fetch the pinned PDB files into a local cache and prepare the shots. A changed upstream file fails the pinned hash check. Existing cached files can be used offline by omitting `--download`.

    & $BioScience -m bioadk.shot_preparation --cache pass2_outputs/pdb-cache --output pass2_outputs/prepared --download
    & $BioScience -m bioadk.shot_preparation --cache pass2_outputs/pdb-cache --output pass2_outputs/reprepared
    .\.venv\Scripts\python.exe -m bioadk.reproducibility --left pass2_outputs/prepared --right pass2_outputs/reprepared --output pass2_outputs/repro.json

For each of myosin-v, myosin-ii, atp-synthase, transcription, translation and mitochondria:

    $BioShot = 'myosin-v'
    & $BioScience -m bioadk.shot_validation --spec "pass2_outputs/prepared/$BioShot/scene-spec.json" --output "pass2_outputs/prepared/$BioShot/scientific-checks.json"
    & $BioScience -m bioadk.benchmark --prepared pass2_outputs/prepared --output pass2_outputs/release-clean --blender $BioBlender --shot $BioShot

Compare the four ATP synthase snapshots using the pinned source hashes:

    & $BioScience -m bioadk.atp_states --cache pass2_outputs/pdb-cache --output pass2_outputs/atp-states.json --download
    & $BioScience -m bioadk.atp_comparison_preview --cache pass2_outputs/pdb-cache --comparison pass2_outputs/atp-states.json --output pass2_outputs/atp-states.png

Render and resume the six shots:

    & $BioScience -m bioadk.release_render --prepared pass2_outputs/prepared --output pass2_outputs/release-clean --profile visual --blender $BioBlender --ffmpeg $BioFfmpeg --ffprobe $BioFfprobe
    & $BioScience -m bioadk.release_render --prepared pass2_outputs/prepared --output pass2_outputs/release-clean --profile candidate --blender $BioBlender --ffmpeg $BioFfmpeg --ffprobe $BioFfprobe

Use `--profile target` for the 128 sample profile. The profile and scene determine the cache identity. Limits can be set with `--timeout`, `--max-output-gib`, `--min-free-gib` and `--min-free-vram-mib`. OptiX is explicit; a missing device fails the job.

The dense benchmark takes the built mitochondrial scene:

    & $BioScience -m bioadk.dense --scene deliverables/pass2/mitochondria/scene.blend --output pass2_outputs/dense-check --blender $BioBlender

## Folding and pilot

Obtain the Iida v0.2 trajectory from [Zenodo](https://doi.org/10.5281/zenodo.6349893). Place nvt_prod_2.tpr, nvt_prod_2.xtc and 5awl.pdb together. The extractor verifies the source identities and copies inputs to a temporary directory before opening them.

The [Pass 1 data release](https://github.com/MarcusFunt/molecular-animation-pass1/releases/tag/pass1-data-v1) also contains the archive in two parts and instructions for joining them. The joined `Chignolin.zip` SHA-256 is `4aa7d866af96cac0e4c76b4b55cf529aff232f1e875aee4cad7dc408b5eb190c`. The reference `5awl.pdb` is the [5AWL structure](https://www.rcsb.org/structure/5AWL).

    & $BioScience -m bioadk folding --output pass2_outputs/folding-new --source-dir $BioChignolin --science-python $BioScience --blender $BioBlender --ffmpeg $BioFfmpeg --ffprobe $BioFfprobe
    & $BioScience -m bioadk.folding_production --source pass2_outputs/folding-new/jobs/scene.blend --prepared pass2_outputs/folding-new/display-prepared.json --output pass2_outputs/folding-look --profile visual --blender $BioBlender --ffmpeg $BioFfmpeg --ffprobe $BioFfprobe
    & $BioScience -m bioadk.folding_production --source pass2_outputs/folding-new/jobs/scene.blend --prepared pass2_outputs/folding-new/display-prepared.json --output pass2_outputs/folding-look --profile candidate --blender $BioBlender --ffmpeg $BioFfmpeg --ffprobe $BioFfprobe
    & $BioScience -m bioadk pilot --output pass2_outputs/adk-pilot-new --blender $BioBlender --ffmpeg $BioFfmpeg --ffprobe $BioFfprobe

The original folding command requires a new output directory. Folding production and structural rendering resume verified frames. Preserve edited Blender scenes separately before regenerating.

Verify the delivered folding interpolation from its retained source:

    & $BioScience -m bioadk.folding_reproducibility --folder deliverables/pass2/folding --output pass2_outputs/folding-repro.json

## Package and verify

After the visual renders and target benchmarks, package the seven scenes and previews. Add `--production --include-masters` after both candidate render commands finish. The package checks frame and master hashes and refuses to replace changed artifacts or review records.

    & $BioScience -m bioadk.folding_benchmark --scene pass2_outputs/folding-look/BUILD_ID/scene.blend --output pass2_outputs/folding-bench --blender $BioBlender
    & $BioScience -m bioadk.package_release --prepared pass2_outputs/prepared --release pass2_outputs/release-clean --folding pass2_outputs/folding-new --folding-look pass2_outputs/folding-look --folding-benchmark pass2_outputs/folding-bench/benchmark.json --output deliverables/pass2-new --production --include-masters
    .\.venv\Scripts\python.exe -m bioadk.release_status --verify-masters
    .\.venv\Scripts\python.exe -m bioadk.invalidation_check --output pass2_outputs/invalidation.json
    .\.venv\Scripts\python.exe -m bioadk.playback_screen --ffmpeg $BioFfmpeg --output pass2_outputs/playback-screen.json

The playback screen decodes each production video and flags long spans of little pixel change and abrupt transitions for inspection. It also compares the most changed frame with frame 1, including the strongest 16 by 15 pixel tile. A small moving cue can trigger a global static flag, so inspect the local measure and the video together. Deliberate dwells can also trigger flags; the screen does not grant visual approval.

Use the directory containing the folding look's `build.json` in place of `BUILD_ID`. The package copies linear EXRs to each shot's `masters` directory and records their hashes. Git LFS stores these files. Run `git lfs pull` after cloning, and `git lfs push origin bioadk-pass2` before pushing the branch. Review each exact video and record scientific and visual decisions separately before owner acceptance.

Use a new release cache and output directory for a full rebuild. The retained development cache includes earlier scene revisions, which can make a scene lookup ambiguous. See the [shape state review](SHAPE_STATE_REVIEW.md) for the corrected scenes.

For each completed human review, record the reviewer, decision and observations with a unique revision. For example:

    .\.venv\Scripts\python.exe -m bioadk.production_review --shot myosin-v --type scientific --reviewer 'Reviewer name' --revision review-1 --decision approved --observation 'Reviewed the source mapping and complete shot.'

Use `--type visual` for playback review and `--decision 'needs work'` with `--unresolved` for findings. Existing records are preserved. Run `bioadk.release_status` after recording decisions.

After every production shot has approved human scientific and visual reviews, the owner can record a decision with `python -m bioadk.owner_decision --owner NAME --decision accepted --note TEXT --output NEW.json`. The command hashes every packaged master before recording acceptance. Apply it with `python -m bioadk.release_status --owner-decision NEW.json`. Checking an accepted decision also hashes every master. Changes to the reviewed artifacts or decisions invalidate that owner record.

Review records are append-only. Status selects the latest timezone-aware review for the current video hash, ignores reviews of earlier video hashes and rejects ambiguous timestamps. Keep earlier records when a video changes. Run `python -m bioadk.release_status --verify-masters --output STATUS.json` to hash every master. Omit `--verify-masters` for a size-only status.

## Recovery

Inspect the worker log and result in the frame directory. A stale `.bioadk-render.lock` names the parent PID and job. Confirm that the PID and its Blender child have stopped before removing only that lock. Rerun the same command; invalid or truncated frames are regenerated. A changed profile or scene receives a different identity. Keep source files and previous reviews when revising a shot.

For integration tests set BIOADK_BLENDER, BIOADK_SCIENCE_PYTHON, BIOADK_CHIGNOLIN_DIR and BIOADK_RECOVERY_SCENE before running the test suite. The recovery test interrupts only its own worker.
