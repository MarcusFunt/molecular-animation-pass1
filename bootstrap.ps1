throw 'Historical installer. Use the pinned reproduction runbook in reports/PASS1_CLOSURE_REVIEW.md.'
$ErrorActionPreference = 'Continue'
$Lab = 'D:\projects\molecular-animation\pass1'
$env:UV_CACHE_DIR = "$Lab\cache\uv"
$env:GIT_TERMINAL_PROMPT = '0'
$ErrorActionPreference = 'Continue'
$python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311\python.exe'
$envpath = "$Lab\environments\science"
uv venv --python $python $envpath 2>&1 | Tee-Object "$Lab\logs\science-venv.log"
if ($LASTEXITCODE -eq 0) {
  @('numpy','scipy','biopython','MDAnalysis','MDAnalysisTests','mdtraj','pydantic','pyyaml','pytest','pillow','psutil') | Set-Content "$Lab\manifests\science.in"
  uv pip compile "$Lab\manifests\science.in" --python "$envpath\Scripts\python.exe" -o "$Lab\manifests\science.lock.txt" 2>&1 | Tee-Object "$Lab\logs\science-resolve.log"
  if ($LASTEXITCODE -eq 0) {
    uv pip sync "$Lab\manifests\science.lock.txt" --python "$envpath\Scripts\python.exe" 2>&1 | Tee-Object "$Lab\logs\science-install.log"
  }
}
$repos = @(
 @('MolecularNodes','https://github.com/BradyAJohnston/MolecularNodes.git'),
 @('ProteinBlender','https://github.com/Animation-Lab/ProteinBlender.git'),
 @('blender_gala','https://github.com/maomlab/blender_gala.git'),
 @('Molecular_Animation','https://github.com/AmadeusBio-ai/Molecular_Animation.git'),
 @('proteinmotion','https://github.com/pdpppd/proteinmotion.git'),
 @('cellpack','https://github.com/mesoscope/cellpack.git'),
 @('mol-view-spec','https://github.com/molstar/mol-view-spec.git'),
 @('mol-view-stories','https://github.com/molstar/mol-view-stories.git'),
 @('simulariumio','https://github.com/simularium/simulariumio.git'),
 @('nodebpy','https://github.com/BradyAJohnston/nodebpy.git'),
 @('databpy','https://github.com/BradyAJohnston/databpy.git')
)
foreach ($repo in $repos) {
  $dest = "$Lab\repositories\$($repo[0])"
  if (!(Test-Path $dest)) { git clone --depth 1 $repo[1] $dest 2>&1 | Tee-Object "$Lab\logs\clone-$($repo[0]).log" }
  if (Test-Path "$dest\.git") { git -C $dest rev-parse HEAD | Set-Content "$Lab\manifests\$($repo[0]).commit.txt" }
}
'finished' | Set-Content "$Lab\logs\bootstrap-finished.txt"
