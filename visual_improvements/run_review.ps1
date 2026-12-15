param(
    [string]$Root = (Split-Path $PSScriptRoot -Parent),
    [string]$Blender = 'D:\Apps\Blender-5.2.4\blender-5.2.4-windows-x64\blender.exe',
    [string]$Python = ''
)
$ErrorActionPreference = 'Continue'
# Run from a Pass 1 workspace with the original fixtures and Blender scenes.
if (!$Python) { $Python = Join-Path $Root 'environments\science\Scripts\python.exe' }
$V = Join-Path $Root 'visual_improvements'
foreach ($folder in 'data','runs','deliverables') { New-Item -ItemType Directory -Force (Join-Path $V $folder) | Out-Null }
function Invoke-ReviewStep {
    param([string]$Exe, [string[]]$Arguments, [string]$Log)
    & $Exe @Arguments *> $Log
    if ($LASTEXITCODE -ne 0) { throw "Step failed. See $Log" }
}
function Invoke-BlenderReview {
    param([string]$Script, [string[]]$Arguments, [string]$Log)
    Invoke-ReviewStep $Blender (@('-b','--python-exit-code','1','--python',(Join-Path $V $Script),'--') + $Arguments) (Join-Path $V $Log)
}
function Invoke-PythonReview {
    param([string]$Script, [string[]]$Arguments, [string]$Log)
    Invoke-ReviewStep $Python (@((Join-Path $V $Script)) + $Arguments) (Join-Path $V $Log)
}
Invoke-PythonReview 'refine_path.py' @('--root',$Root,'--out',"$V\data") 'refine.log'
Invoke-PythonReview 'prepare_science.py' @('--root',$Root,'--out',"$V\data") 'prepare-science.log'
Invoke-BlenderReview 'extract_rig.py' @("$Root\tests\proteinblender_domain_render.blend","$V\data\rig-path.json") 'extract-rig.log'
Invoke-PythonReview 'prepare.py' @('--root',$Root,'--out',"$V\data") 'prepare.log'
foreach ($kind in 'constrained','linear','f03','fold','rig','prody','openmm') {
    Invoke-BlenderReview 'render.py' @("$V\data\display.json","$V\runs\$kind",$kind) "$kind.log"
}
foreach ($kind in 'constrained','f03') {
    Invoke-BlenderReview 'side_view.py' @("$V\runs\$kind\$kind.blend","$V\data\display.json","$V\runs\${kind}_side",$kind) "${kind}_side.log"
}
Invoke-BlenderReview 'benchmark.py' @("$V\runs\constrained\constrained.blend","$V\benchmark") 'benchmark.log'
Invoke-BlenderReview 'rotor_review.py' @("$Root\tests\mechanical_cycle.blend","$V\runs\rotor") 'rotor.log'
Invoke-BlenderReview 'membrane_review.py' @("$Root\tests\gala_membrane.blend","$V\membrane") 'membrane.log'
Invoke-BlenderReview 'assembly_review.py' @("$V\data\display.json","$V\runs\assembly") 'assembly.log'
Invoke-BlenderReview 'exr_inspect.py' @("$Root\renders\molecular_production_segment\CYCLES","$V\exr_review") 'exr.log'
Invoke-PythonReview 'compose.py' @('--base',$V) 'compose.log'
Invoke-PythonReview 'compose_extras.py' @('--base',$V) 'extras.log'
Invoke-PythonReview 'validate.py' @('--base',$V) 'validate.log'
Invoke-PythonReview 'make_report.py' @('--base',$V) 'report.log'
Write-Output "Review outputs: $V\deliverables"
