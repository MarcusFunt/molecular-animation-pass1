throw 'Historical installer. Use the pinned reproduction runbook in reports/PASS1_CLOSURE_REVIEW.md.'
# User-space extraction of the verified UCSF installer. No system changes.
$ErrorActionPreference='Stop'
$root='D:\projects\molecular-animation\pass1'
Set-Location $root
$utilities=Join-Path $root 'software\utilities'
$zip=Join-Path $utilities 'innounp-2.zip'
$tool=Join-Path $utilities 'innounp-2.72'
$installer=Join-Path $utilities 'ChimeraX-1.13.exe'
$dest=Join-Path $root 'software\chimerax'
if ((Get-FileHash $installer -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'f56f38e38327d21784a9d5e47cba40f2bc01b84ee47ced06065042661de7b0eb') { throw 'UCSF installer checksum mismatch' }
if (!(Test-Path $zip)) {
    $ProgressPreference='SilentlyContinue'
    Invoke-WebRequest -UseBasicParsing -Uri 'https://www.rathlev-home.de/tools/download/innounp-2.zip' -OutFile $zip
}
Get-FileHash $zip -Algorithm SHA256 | Format-List | Out-File (Join-Path $root 'logs\innounp-hash.log')
if (!(Test-Path $tool)) { Expand-Archive -LiteralPath $zip -DestinationPath $tool }
$exe=Get-ChildItem $tool -Recurse -Filter 'innounp*.exe' | Select-Object -First 1
if (!$exe) { throw 'Console unpacker missing from publisher archive' }
if (Test-Path $dest) { throw 'Extraction destination already exists. Inspect it before retrying.' }
& $exe.FullName '-x' '-b' ("-d"+$dest) $installer *> (Join-Path $root 'logs\chimerax-extract.log')
if ($LASTEXITCODE -ne 0) { throw "Unpacker exit $LASTEXITCODE" }
Get-ChildItem $dest -Recurse -Filter ChimeraX.exe | Select-Object -ExpandProperty FullName
