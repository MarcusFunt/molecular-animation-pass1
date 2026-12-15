# Setup and reproduction

Run these commands from the `bioadk-pass2` worktree. The tested host was Windows 11 with Python 3.11.4, Blender 5.2.4 LTS build `cd5dc428cce1` with embedded Python 3.13.13, FFmpeg/ffprobe 8.1, an RTX 3060 with driver 610.88, an i5-13600K and approximately 32 GiB RAM. The core has no third-party runtime dependencies. The recorded scientific environment matches `manifests/science.lock.txt`; its installed package inventory is [science-environment-actual.txt](science-environment-actual.txt). The separate Molecular Nodes and ProteinBlender profiles were not activated or combined for these shots.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m unittest discover -s bioadk_tests -v
.\.venv\Scripts\python.exe -m bioadk validate asset examples/pass2/asset.json
.\.venv\Scripts\python.exe -m bioadk validate shot examples/pass2/shot.json
```

The unit command skips workstation-specific integration tests unless the environment variables below are set. To reproduce the separate scientific environment, create another Python 3.11 environment and install `manifests/science.lock.txt`; a fresh install has not yet been verified on a second machine. The large Chignolin files are not included here. Obtain the Iida v0.2 deposit or reconstruct the Pass 1 release archive as described in `DATA_SOURCES.md`; the extractor requires `nvt_prod_2.tpr`, `nvt_prod_2.xtc`, and `5awl.pdb` in the same source directory. It copies inputs into its own temporary directory before opening them, so MDAnalysis offset files do not modify the source. It hashes the source before and after extraction.

The actual commands used for the current workstation, with output paths changed if a run already exists, were:

```powershell
$bioadkBlender = 'D:/Apps/Blender-5.2.4/blender-5.2.4-windows-x64/blender.exe'
$bioadkFfmpeg = (Get-Command ffmpeg.exe).Source
$bioadkFfprobe = (Get-Command ffprobe.exe).Source
$bioadkScience = 'D:/projects/molecular-animation/pass1/environments/science/Scripts/python.exe'
$bioadkChignolin = 'D:/projects/molecular-animation/pass1/assets/chignolin'

.\.venv\Scripts\python.exe -m bioadk pilot `
  --output 'D:/projects/molecular-animation/bioadk-pass2/pass2_outputs/adk-pilot-v2' `
  --blender $bioadkBlender --ffmpeg $bioadkFfmpeg --ffprobe $bioadkFfprobe

.\.venv\Scripts\python.exe -m bioadk folding `
  --output 'D:/projects/molecular-animation/bioadk-pass2/pass2_outputs/chignolin-folding-v2' `
  --source-dir $bioadkChignolin --science-python $bioadkScience `
  --blender $bioadkBlender --ffmpeg $bioadkFfmpeg --ffprobe $bioadkFfprobe

.\.venv\Scripts\python.exe -m bioadk exercise-recovery `
  --scene 'D:/projects/molecular-animation/bioadk-pass2/pass2_outputs/adk-pilot-v2/jobs/scene.blend' `
  --output 'D:/projects/molecular-animation/bioadk-pass2/pass2_outputs/adk-recovery-v2' `
  --blender $bioadkBlender --ffmpeg $bioadkFfmpeg --ffprobe $bioadkFfprobe --frame-end 24
```

The recovery command deliberately terminates only the Blender process it starts and truncates one frame inside its newly created output directory. It then verifies and resumes that render and tests a changed profile. All three commands refuse to overwrite an existing output directory. If a run fails, keep its logs, fix the cause and choose a new output directory. Individual frame resumption is available to Python callers through `bioadk.rendering.render_sequence`; the pilot and folding orchestrators do not yet resume an interrupted whole run automatically.

For all current integration tests, including a real Blender interruption and the large trajectory:

```powershell
$env:BIOADK_BLENDER = $bioadkBlender
$env:BIOADK_SCIENCE_PYTHON = $bioadkScience
$env:BIOADK_CHIGNOLIN_DIR = $bioadkChignolin
$env:BIOADK_RECOVERY_SCENE = 'D:/projects/molecular-animation/bioadk-pass2/pass2_outputs/adk-pilot-v2/jobs/scene.blend'
.\.venv\Scripts\python.exe -m unittest discover -s bioadk_tests -v
& $bioadkScience -m unittest discover -s tests -p 'test_*.py' -v
```

## Source operations

The initial PDB adapter follows the documented [RCSB Search API](https://search.rcsb.org/) and [file-download service](https://www.rcsb.org/docs/programmatic-access/file-download-services). It provides bounded full-text searches, entry metadata, coordinate download, content-addressed local storage and offline reuse. Search results are leads, not validated biological matches. Metadata expires after seven days for online reuse; offline use reports stale records. The coordinate check recognizes basic mmCIF markers and verifies the local file hash; it is not a full parse or biological assembly validation. No downloaded license is assumed to be cleared.

```powershell
$bioadkCache = 'D:/projects/molecular-animation/bioadk-pass2/pass2_outputs/pdb-cache'
.\.venv\Scripts\python.exe -m bioadk pdb-search 'adenylate kinase' --cache $bioadkCache --rows 3
.\.venv\Scripts\python.exe -m bioadk pdb-metadata 8H9T --cache $bioadkCache
.\.venv\Scripts\python.exe -m bioadk pdb-fetch 4AKE --cache $bioadkCache
.\.venv\Scripts\python.exe -m bioadk pdb-fetch 4AKE --cache $bioadkCache --offline
```

If the network fails, an uncached or corrupt file returns an error. Cached coordinates are immutable by convention: a corrupt file is preserved and a new verified copy receives a separate filename. Never delete caches or scientific source files to make a run pass. If a Blender result is missing, mismatched, or times out, inspect its `worker-*.log` and `result-*.json`; an exit code alone is not accepted. A render owns its frame directory through `.bioadk-render.lock`; after an abrupt termination of the parent process, check the recorded PID and ensure that process is no longer rendering before manually removing a stale lock. Do not remove a live job's lock. The scientific and visual review JSON files must be reviewed and updated by the appropriate people against the exact artifact hashes; generated reports cannot approve themselves.
