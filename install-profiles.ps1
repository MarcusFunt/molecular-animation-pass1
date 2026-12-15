throw 'Historical installer. Use the pinned reproduction runbook in reports/PASS1_CLOSURE_REVIEW.md.'
$Lab='D:\projects\molecular-animation\pass1'
$Blender='D:\Apps\Blender-5.2.4\blender-5.2.4-windows-x64\blender.exe'
$src='C:\Users\USER\AppData\Roaming\Blender Foundation\Blender\5.2\extensions\user_default\molecularnodes'
$items=@(
 @{profile='molecularnodes'; url=''; name=''},
 @{profile='proteinblender'; url='https://github.com/Animation-Lab/ProteinBlender/releases/download/1.3.1/proteinblender-1.3.1-windows_x64.zip'; name='proteinblender-1.3.1-windows_x64.zip'},
 @{profile='gala'; url='https://github.com/maomlab/blender_gala/releases/download/v0.3.0/blender_gala-0.3.0.zip'; name='blender_gala-0.3.0.zip'}
)
foreach($item in $items) {
 $env:BLENDER_USER_RESOURCES="$Lab\software\profiles\$($item.profile)"
 $env:BLENDER_USER_CONFIG="$env:BLENDER_USER_RESOURCES\config"
 $env:BLENDER_USER_SCRIPTS="$env:BLENDER_USER_RESOURCES\scripts"
 $env:BLENDER_USER_EXTENSIONS="$env:BLENDER_USER_RESOURCES\extensions"
 New-Item -ItemType Directory -Force -Path $env:BLENDER_USER_CONFIG,$env:BLENDER_USER_EXTENSIONS | Out-Null
 $repo="$env:BLENDER_USER_EXTENSIONS\pass1local"
 & $Blender --command extension repo-add pass1local --name Pass1Local --directory $repo *> "$Lab\logs\profile-$($item.profile)-repo.log"
 if ($LASTEXITCODE -ne 0) { continue }
 if ((Test-Path $src) -and !(Test-Path "$repo\molecularnodes")) { Copy-Item $src "$repo\molecularnodes" -Recurse }
 if ($item.url) {
   $zip="$Lab\software\$($item.name)"
   try {
      Invoke-WebRequest -Uri $item.url -OutFile $zip -TimeoutSec 120
      Get-FileHash $zip -Algorithm SHA256 | Format-List | Out-File "$Lab\manifests\$($item.name).sha256.txt"
      & $Blender --command extension install-file --repo pass1local $zip *> "$Lab\logs\profile-$($item.profile)-install.log"
      $LASTEXITCODE | Set-Content "$Lab\logs\profile-$($item.profile)-exit.txt"
   } catch { $_.Exception.ToString() | Out-File "$Lab\logs\profile-$($item.profile)-install.log" }
 }
}
'finished' | Set-Content "$Lab\logs\profiles-finished.txt"
