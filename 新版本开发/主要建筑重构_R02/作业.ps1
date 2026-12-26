param([Parameter(Mandatory)][ValidateSet('build','inspect','look','原件','R01','R02')][string]$action,[string]$codes='all',[ValidateSet('full','整栋','近景','准备','缓存双景','缓存整栋','缓存近景')][string]$mode='full')
if($codes -ne 'all' -and $codes -notmatch '^(00[23569]|01[0345678])(,(00[23569]|01[0345678]))*$'){throw '编号超出复审范围'}
. (Join-Path $PSScriptRoot '进程环境.ps1')
$exe='D:\MocapStudio_R3\runtime\blender.exe'
$env:JX_ART_ROOT=$PSScriptRoot
$env:JX_D=$root
Set-Location -LiteralPath $root
if ($codes -eq 'all'){$codes='002,003,005,006,009,010,013,014,015,016,017,018'}
$bad=@()
$fixedCPU=$env:JX_CPU_ONLY
foreach($c in $codes.Split(',')){
 $mem=Get-CimInstance Win32_OperatingSystem
 $avail=[int]($mem.FreePhysicalMemory/1024); $commit=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
 $left=($commit.CommitLimit-$commit.CommittedBytes)/1GB
 $cFree=(Get-PSDrive C).Free/1GB
 $eFree=(Get-PSDrive E).Free/1GB
 $dFree=(Get-PSDrive D).Free/1GB
 $minGB=if($action -eq 'build' -or $mode -eq '准备'){5.0}else{6}
 if($cFree -lt 16 -or $dFree -lt 25 -or $eFree -lt 12 -or $left -lt $minGB -or $avail -lt 900){throw "space or RAM guard C$cFree D$dFree E$eFree commit$left available$avail"}
 $log=Join-Path $root ('logs\'+$action+'_'+$c+'_'+$mode+'.txt')
 $m="$(Get-Date -Format 'HH:mm:ss') $action $c $mode C $([Math]::Round($cFree,1)) D $([Math]::Round($dFree,1)) E $([Math]::Round($eFree,1)) avail $avail commitMargin $([Math]::Round($left,1))"
 $m|Add-Content -LiteralPath "$root\jobs.txt"
 Write-Output $m
 $env:JX_CPU_ONLY=$fixedCPU
 $limit=if($c -in '003','005','013','014','017'){11.4}else{9.35}
 if($left -lt $limit -and $action -in 'R02','R01'){$env:JX_CPU_ONLY='1'}
 $threads=if($env:JX_CPU_ONLY){'16'}else{'5'}
 $env:CUDA_MODULE_LOADING='LAZY'
 $cmds=@('-b','-t',$threads,'--factory-startup','--disable-autoexec','--python-exit-code','12','-P',('"' + (Join-Path $PSScriptRoot '生产.py') + '"'),'--',$action,$c,$mode)
 $job=Start-Process -FilePath $exe -WindowStyle Hidden -WorkingDirectory $root -ArgumentList $cmds -PassThru -RedirectStandardOutput $log -RedirectStandardError "$log.err"
 try{$job.PriorityClass='BelowNormal'}catch{}
 while(!$job.WaitForExit(3500)){
  $vm=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
  $cf=(Get-PSDrive C).Free/1GB
  $job.Refresh()
  $nf=[math]::Round(($vm.CommitLimit-$vm.CommittedBytes)/1GB,2)
  "$(Get-Date -Format 'HH:mm:ss') $action $c $($vm.AvailableMBytes) $nf $([math]::Round($cf,2)) $([int]($job.PrivateMemorySize64/1MB))" | Add-Content -LiteralPath "$root\memory.txt"
  # 缓存只读 CPU 拍摄的显存分配较低。兼顾物理内存、提交余量和 C 盘即时空余。
  $floorGB=if($env:JX_CPU_ONLY -and $mode.StartsWith('缓存') -and $vm.AvailableMBytes -ge 300){2.35}else{3.0}
  if($nf -lt $floorGB -or $cf -lt 16 -or $job.PrivateMemorySize64 -gt 11GB){
    $job.Kill()
    throw "Stopped only current Blender to protect memory $c"
  }
  $job.Refresh()
 }
 $job.WaitForExit()
 $st="$(Get-Date -Format 'HH:mm:ss') $action $c exit $($job.ExitCode)"
 $st|Add-Content -LiteralPath "$root\jobs.txt"
 Write-Output $st
 if($job.ExitCode -ne 0){
  $bad+=$c;Get-Content -LiteralPath $log -Encoding utf8 -Tail 9;Get-Content -LiteralPath "$log.err" -Encoding utf8 -Tail 6
  if($bad.Count -ge 2){break}
 }
}
if($bad.Count){throw "Review $bad"}
