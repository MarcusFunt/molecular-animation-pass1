throw 'Historical installer. Use the pinned reproduction runbook in reports/PASS1_CLOSURE_REVIEW.md.'
$ErrorActionPreference = 'Stop'
Set-Location 'D:\projects\molecular-animation\pass1'
$installer = Join-Path (Get-Location) 'software\utilities\ChimeraX-1.13.exe'
$target = Join-Path (Get-Location) 'software\chimerax'
if (!(Test-Path $installer) -or (Get-Item $installer).Length -lt 1000000) {
    $base = 'https://www.cgl.ucsf.edu'
    $page = Invoke-WebRequest -UseBasicParsing -Uri "$base/chimerax/cgi-bin/secure/chimerax-get.py" -Method Post -Body @{file='1.13/windows/ChimeraX-1.13.exe';choice='Accept'} -SessionVariable chxSession
    $match = [regex]::Match($page.Content, 'href="([^"]*choice=Notified[^"]*)"')
    if (!$match.Success) { throw 'Official download link missing after license acceptance' }
    $url = $base + [System.Net.WebUtility]::HtmlDecode($match.Groups[1].Value)
    Invoke-WebRequest -UseBasicParsing -Uri $url -WebSession $chxSession -OutFile ($installer + '.partial')
    $actual = (Get-FileHash ($installer + '.partial') -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne 'f56f38e38327d21784a9d5e47cba40f2bc01b84ee47ced06065042661de7b0eb') { throw "Download hash mismatch $actual" }
    Move-Item ($installer + '.partial') $installer -Force
}
$hash = (Get-FileHash $installer -Algorithm SHA256).Hash.ToLowerInvariant()
if ($hash -ne 'f56f38e38327d21784a9d5e47cba40f2bc01b84ee47ced06065042661de7b0eb') { throw "Unexpected installer hash $hash" }
Write-Output "Verified official installer SHA256 $hash"
Write-Output "Product: $((Get-Item $installer).VersionInfo.ProductName)"
if (!(Test-Path (Join-Path $target 'bin\ChimeraX.exe'))) {
    $p = Start-Process -FilePath $installer -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/CURRENTUSER','/NOICONS','/TASKS=""',('/DIR="' + $target + '"'),('/LOG="' + (Join-Path (Get-Location) 'logs\chimerax-install.log') + '"')) -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "Installer exit $($p.ExitCode)" }
}
Get-ChildItem $target -Filter ChimeraX.exe -Recurse | Select-Object FullName