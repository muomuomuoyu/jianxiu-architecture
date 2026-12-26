param([switch]$VerifyOnly)
# Only the D: job's scratch .blends and packed sample copies with verified metadata.
$ErrorActionPreference='Stop'
$root='D:\AppCaches\JianXiu\Architecture\V14-local'
$delivery=Split-Path -Parent $PSScriptRoot
$checked=Get-Content -LiteralPath (Join-Path $PSScriptRoot '总核验.json') -Raw -Encoding UTF8|ConvertFrom-Json
if($checked.views.PSObject.Properties.Name.Count -ne 10){throw 'Missing final views'}
function Confirm-JianxiuScratchFile([string]$path){
 $f=Get-Item -LiteralPath $path
 if($f.PSIsContainer -or -not $f.FullName.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Invalid target'}
 if((Resolve-Path -LiteralPath $path).ProviderPath -ne $f.FullName){throw 'Unexpected file'}
 $p=$f
 while($p){
   if($p.Attributes -band [System.IO.FileAttributes]::ReparsePoint){throw 'Junction rejected'}
   $p=if($p.PSIsContainer){$p.Parent}else{$p.Directory}
 }
 return $f
}
$files=@()
foreach ($id in '001','104'){
 $r=Get-Content -LiteralPath (Join-Path $PSScriptRoot ($id+'回读.json')) -Raw -Encoding UTF8|ConvertFrom-Json
 if(!$r.reopened -or (Split-Path -Parent $r.target) -ne $delivery -or (Get-FileHash -LiteralPath $r.target).Hash -ne $r.sha){throw 'Final model mismatch'}
 $f=Confirm-JianxiuScratchFile (Join-Path "$root\work" (Split-Path -Leaf $r.target))
 if((Get-FileHash -LiteralPath $f.FullName).Hash -ne $r.sha){throw 'Scratch model changed'}
 $files+=$f
 foreach($v in 'V14'){
  foreach($group in '木','补间'){
  $base=$id+'_'+$group+'_'+$v
  $f=Confirm-JianxiuScratchFile (Join-Path "$root\work" ($base+'.blend'))
  $meta=Get-Content -LiteralPath (Join-Path "$root\work" ($base+'.json')) -Raw -Encoding UTF8|ConvertFrom-Json
  if((Get-FileHash -LiteralPath $f.FullName).Hash -ne $meta.sha -or $meta.source -notin @($r.sha,$r.sourceHash)){throw 'Scratch group changed'}
  $files+=$f
  }
 }
}
if($files.Count -ne 6){throw 'Expected exactly 6 verified temporary files'}
foreach ($id in '001','104'){
 $r=Get-Content -LiteralPath (Join-Path $PSScriptRoot ($id+'回读.json')) -Raw -Encoding UTF8|ConvertFrom-Json
 $draft=Confirm-JianxiuScratchFile (Join-Path "$root\work" ($id+'构建.json'))
 $solved=Confirm-JianxiuScratchFile (Join-Path "$root\work" ($id+'解.json'))
 $model=Get-Content -LiteralPath $draft.FullName -Raw -Encoding UTF8|ConvertFrom-Json
 $list=Get-Content -LiteralPath $solved.FullName -Raw -Encoding UTF8|ConvertFrom-Json
 if($model.sha -ne $r.sha -or $list.PSObject.Properties.Name.Count -ne $r.audit.meshes){throw 'Draft inconsistent'}
 foreach($m in $r.arc.meshes.PSObject.Properties.Name){
    if ($list.$m.sha -ne $r.arc.meshes.$m.sha){throw 'Final coordinates changed'}
 }
 $files+=$draft,$solved
 foreach($group in '木','补间'){
    $files+=Confirm-JianxiuScratchFile (Join-Path "$root\work" ($id+'_'+$group+'_V14.json'))
 }
}
foreach ($name in 'optix7cache.db','optix7cache.db-shm','optix7cache.db-wal'){
 $path=Join-Path "$root\optix" $name
 if(Test-Path -LiteralPath $path){$files+=Confirm-JianxiuScratchFile $path}
}
foreach($pair in $checked.views.PSObject.Properties) {
 $path=Join-Path "$root\render" ($pair.Name+'_V14.png')
 $dst=Join-Path "$delivery\校样" ($pair.Name+'_V14.png')
 $f=Confirm-JianxiuScratchFile $path
 if(((Get-FileHash -LiteralPath $f.FullName).Hash -ne $pair.Value.images[1].image) -or ((Get-FileHash -LiteralPath $dst).Hash -ne $pair.Value.images[1].image)){throw 'Image changed'}
 $files+=$f
}
$count=0
foreach ($id in '001','104'){
 foreach($m in $checked.macros.$id) {
   if($m.version -ne 'V14'){continue}
   $name=$id+'_接点_'+$m.version+'.png'
   $f=Confirm-JianxiuScratchFile (Join-Path "$root\render" $name)
   $dst=Join-Path "$delivery\校样" $name
   if(((Get-FileHash -LiteralPath $f.FullName).Hash -ne $m.image) -or ((Get-FileHash -LiteralPath $dst).Hash -ne $m.image)){throw 'Macro changed'}
   $files+=$f
 }
}
foreach ($id in '001','104'){
 $r=Get-Content -LiteralPath (Join-Path $PSScriptRoot ($id+'回读.json')) -Raw -Encoding UTF8|ConvertFrom-Json
 foreach($name in $r.arc.meshes.PSObject.Properties.Name) {
  if([IO.Path]::GetFileName($name) -cne $name -or $name -notmatch '^TJ06_[\w.]+$'){throw "Unexpected sample $name"}
  $f=Confirm-JianxiuScratchFile (Join-Path "$root\work\$id" ($name+'.npz'))
  if($f.Length -gt 786432 -or $f.Length -lt 1000){throw 'Unexpected geometry sample size'}
  $stream=$f.OpenRead()
  try{if($stream.ReadByte() -ne 80 -or $stream.ReadByte() -ne 75){throw 'Invalid npz'}}finally{$stream.Dispose()}
  $files+=$f;$count++
  $pos=Confirm-JianxiuScratchFile (Join-Path "$root\work\$id" ($name+'-C.npy'))
  if($pos.Length -gt 131072 -or $pos.Length -lt 128){throw 'Unexpected vertex array size'}
  $stream=$pos.OpenRead()
  try{
   if($stream.ReadByte() -ne 147 -or $stream.ReadByte() -ne 78){throw 'Invalid npy'}
   $stream.Position=128
   $digest=[Convert]::ToHexString([System.Security.Cryptography.SHA256]::HashData($stream))
   if($digest -ne $r.arc.meshes.$name.sha){throw 'Geometry no longer matches final Blender readback'}
  }finally{$stream.Dispose()}
  $files+=$pos
  foreach ($ext in '-R.npy'){
   $path=Join-Path "$root\work\$id" ($name+$ext)
   if(Test-Path -LiteralPath $path){
    $other=Confirm-JianxiuScratchFile $path
    if($other.Length -gt 153600){ throw "Unexpected sample size $path" }
    $files+=$other
   }
  }
 }
}
if($checked.targets.PSObject.Properties.Name.Count -ne 5){throw 'Missing extra samples'}
foreach ($name in $checked.targets.PSObject.Properties.Name){
 if($name -notin @('001_内侧','104_端头','104_侧影','104_回落','001_回落')){throw 'Wrong sample'}
 foreach ($m in $checked.targets.$name){
   if($m.version -notin @('V13','V14')){throw 'Wrong sample version'}
   if($m.version -eq 'V13' -and $name -ne '001_内侧'){continue}
   $base=$name+'_'+$m.version+'.png'
   $f=Confirm-JianxiuScratchFile (Join-Path "$root\render" $base)
   $dst=Join-Path "$delivery\校样" $base
   if(((Get-FileHash -LiteralPath $f.FullName).Hash -ne $m.image) -or ((Get-FileHash -LiteralPath $dst).Hash -ne $m.image)){throw 'Detail changed'}
   $files+=$f
 }
}
foreach($code in '001','104'){
 $f=Confirm-JianxiuScratchFile (Join-Path "$root\render" ($code+'_试件.png'))
 if($f.Length -gt 1048576){throw 'Unexpected study size'}
 $files+=$f
}
foreach($id in '001','104'){
 $files+=Confirm-JianxiuScratchFile (Join-Path "$root\work" ($id+'测试.json'))
}
$r01=Join-Path (Split-Path -Parent $delivery) '主要建筑重构_R01'
foreach($id in '002','003','005','006','009','010','013','014','015','016','017','018'){
 $r=Get-Content -LiteralPath (Join-Path "$r01\过程" ($id+'回读.json')) -Raw -Encoding UTF8|ConvertFrom-Json
 $final=Join-Path $r01 $r.file
 $copy=Confirm-JianxiuScratchFile (Join-Path "$root\work" ('R01_'+$id+'.blend'))
 if(!$r.reopened -or (Get-FileHash -LiteralPath $final).Hash -ne $r.sha -or (Get-FileHash -LiteralPath $copy.FullName).Hash -ne $r.sha){throw 'Mismatch R01'}
 $files+=$copy
 $files+=Confirm-JianxiuScratchFile (Join-Path "$root\work" ('R01_'+$id+'.json'))
 foreach($angle in '整栋','正面'){
    $photo=Join-Path "$r01\校样" ($id+'_'+$angle+'.png')
    $note=Get-Content -LiteralPath ([IO.Path]::ChangeExtension($photo,'json')) -Raw -Encoding UTF8 | ConvertFrom-Json
    $copy=Confirm-JianxiuScratchFile (Join-Path "$root\render" ('R01_'+$id+'_'+$angle+'.png'))
    if($note.source -ne $r.sha -or (Get-FileHash -LiteralPath $photo).Hash -ne $note.image -or (Get-FileHash -LiteralPath $copy.FullName).Hash -ne $note.image){throw 'Image mismatch R01'}
    $files+=$copy
 }
}
if(!(Test-Path -LiteralPath "$r01\清单.json")){throw 'Missing R01 manifest'}
$mapped=@{}
foreach($noteFile in Get-ChildItem -LiteralPath "$r01\校样" -Filter '*.json' -File){
 $n=Get-Content -LiteralPath $noteFile.FullName -Raw -Encoding UTF8|ConvertFrom-Json
 if($n.streams){
  foreach($entry in $n.streams.PSObject.Properties){
   $mapped[$entry.Value[0]]=$entry.Value[3]
  }
 }
}
foreach($cached in Get-ChildItem -LiteralPath "$root\cache\packed" -File){
 $item=Confirm-JianxiuScratchFile $cached.FullName
 if($item.Name -notmatch '^[a-f0-9]{64}\.(png|jpg|jpeg)$' -or (Get-FileHash -LiteralPath $item.FullName).Hash -ne $item.BaseName){throw 'Source cache mismatch'}
 $files+=$item
}
foreach($cached in Get-ChildItem -LiteralPath "$root\cache\mip1024" -File){
 $item=Confirm-JianxiuScratchFile $cached.FullName
 if($item.Name -notmatch '^[a-f0-9]{64}\.png$' -or (Get-FileHash -LiteralPath $item.FullName).Hash -ne $mapped[$item.BaseName]){throw "Texture cache mismatch $($item.Name)"}
 $files+=$item
}
foreach($crash in Get-ChildItem -LiteralPath "$root\temp" -Filter '*重构 R01.crash.txt' -File){
 $item=Confirm-JianxiuScratchFile $crash.FullName
 if($item.Name -notmatch '^(003|005|013|014|015|016) .*重构 R01.crash.txt$' -or (Get-Content -LiteralPath $item.FullName -First 1) -notlike '# Blender 5.2.5*'){throw 'Unexpected file'}
 $files+=$item
}
if($count -ne 324){throw 'Wrong sample count'}
# Cycles keeps incomplete tiles when a background render is interrupted.
# Accept only direct, non-reparse, task-specific Blender scratch children.
if ((Get-Item -LiteralPath "$root\temp").Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Temp link rejected'}
foreach ($dir in Get-ChildItem -LiteralPath "$root\temp" -Directory){
 if ($dir.Name -notmatch '^blender_a[0-9]+$' -or ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint)){continue}
 foreach($tile in Get-ChildItem -LiteralPath $dir.FullName -File){
  if($tile.Name -notmatch '^cycles-tile-buffer-[0-9]+-[0-9]+-[0-9]+-[0-9]+\.exr$'){continue}
  $files+=Confirm-JianxiuScratchFile $tile.FullName
 }
}
# This task installed one private wheel into D:/.../lib. Use its RECORD as a whitelist.
$record=Confirm-JianxiuScratchFile "$root\lib\scipy-1.16.3.dist-info\RECORD"
$pkg=@()
foreach ($item in (Import-Csv -LiteralPath $record.FullName -Header Relative,Checksum,Size)){
 if ($item.Relative -notmatch '^(scipy|scipy\.libs|scipy-1\.16\.3\.dist-info)/[^:]+$' -or $item.Relative.Contains('..')){continue}
 $pkgFile=Confirm-JianxiuScratchFile (Join-Path "$root\lib" $item.Relative)
 if ($item.Checksum){
   if($pkgFile.Length -ne [long]$item.Size){throw 'Changed library file'}
   $hash=[Convert]::ToBase64String([Convert]::FromHexString((Get-FileHash -LiteralPath $pkgFile.FullName).Hash)).TrimEnd('=').Replace('+','-').Replace('/','_')
   if (('sha256='+$hash) -cne $item.Checksum){throw 'Changed library data'}
 }
 $pkg+=$pkgFile
}
$files+=$pkg
$wh=Confirm-JianxiuScratchFile "$root\lib\scipy-1.16.3-cp313-cp313-win_amd64.whl"
if($wh.Length -eq 0){$files+=$wh}
foreach ($py in (Get-ChildItem -LiteralPath "$root\pycache" -Filter '*.pyc' -Recurse -File)){
 $files+=Confirm-JianxiuScratchFile $py.FullName
}
if($pkg.Count -ne 1531){throw 'Private wheel file count mismatch'}
if(($files.FullName|Sort-Object -Unique).Count -ne $files.Count){throw 'Duplicate cleanup item'}
if($VerifyOnly){Write-Output "Verified $($files.Count) temp files";return}
$bytes=0
foreach($file in $files){
 $bytes+=$file.Length
 Remove-Item -LiteralPath $file.FullName
}
"Cleared $($files.Count) scratch files, $bytes bytes in $root"
