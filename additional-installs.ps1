throw 'Historical installer. Use the pinned reproduction runbook in reports/PASS1_CLOSURE_REVIEW.md.'
$Lab = 'D:\projects\molecular-animation\pass1'
$env:UV_CACHE_DIR = "$Lab\cache\uv"
$python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311\python.exe'
$groups = [ordered]@{
  openmm = @('openmm')
  prody = @('prody')
  cellpack = @('cellpack')
  proteinmotion = @('proteinmotion')
  simularium = @('simulariumio')
  molviewspec = @('molviewspec')
}
foreach ($name in $groups.Keys) {
  $dir = "$Lab\environments\$name"
  uv venv --python $python $dir *> "$Lab\logs\$name-venv.log"
  if ($LASTEXITCODE -ne 0) { continue }
  $groups[$name] | Set-Content "$Lab\manifests\$name.in"
  uv pip compile "$Lab\manifests\$name.in" --python "$dir\Scripts\python.exe" -o "$Lab\manifests\$name.lock.txt" *> "$Lab\logs\$name-resolve.log"
  if ($LASTEXITCODE -ne 0) { continue }
  uv pip sync "$Lab\manifests\$name.lock.txt" --python "$dir\Scripts\python.exe" *> "$Lab\logs\$name-install.log"
  $LASTEXITCODE | Set-Content "$Lab\logs\$name-exit.txt"
}
'finished' | Set-Content "$Lab\logs\additional-installs-finished.txt"
