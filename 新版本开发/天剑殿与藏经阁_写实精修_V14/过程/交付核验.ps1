# V14 proof assembly. Requires all 34 actual PNGs from the two reopened buildings.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '进程环境.ps1')
if ((python --version) -ne 'Python 3.13.3') {throw 'Expected system Python 3.13.3'}
python -B (Join-Path $PSScriptRoot '实测剖线.py') $root
if($LASTEXITCODE -ne 0){throw 'Profile verification failed'}
& (Join-Path $PSScriptRoot '对比板.ps1')
& (Join-Path $PSScriptRoot '实测图.ps1')
& (Join-Path $PSScriptRoot '回落图.ps1')
& (Join-Path $PSScriptRoot '接点并排.ps1')
& (Join-Path $PSScriptRoot '窄边并排.ps1')
& (Join-Path $PSScriptRoot '侧影并排.ps1')
foreach ($task in '交付.py','实测.py','核验说明.py'){
 python -B (Join-Path $PSScriptRoot $task)
 if($LASTEXITCODE -ne 0){throw "Check failed $task"}
}
node (Join-Path $PSScriptRoot '交互检查.cjs')
if($LASTEXITCODE -ne 0){throw "Interaction regression"}
Write-Output 'All delivery checks complete'
