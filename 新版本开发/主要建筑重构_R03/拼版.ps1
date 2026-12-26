param([string]$codes='all',[switch]$Sheets)
. (Join-Path $PSScriptRoot '进程环境.ps1')
Add-Type -AssemblyName System.Drawing
$names=[ordered]@{'002'='文渊斋';'003'='问道院悬殿';'005'='炼丹堂';'006'='传功堂';'009'='朝阳院';'010'='落霞院';'013'='百兵阁';'014'='东崖栖霞阁';'015'='镇山剑塔';'016'='凌云塔';'017'='天剑宗全石雕牌坊';'018'='山门朱木坊'}
$dir=Join-Path $PSScriptRoot '对照'
[void][IO.Directory]::CreateDirectory($dir)
$ink=[Drawing.ColorTranslator]::FromHtml('#1B201F')
$white=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#F1EEE4'))
$gold=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#DFBC84'))
$muted=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#C5CCC5'))
function New-BoardFont([int]$pt) { [Drawing.Font]::new('Microsoft YaHei UI',$pt,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel) }
$main=New-BoardFont 37;$mid=New-BoardFont 27;$tag=New-BoardFont 22;$small=New-BoardFont 19
function Write-Label($msg,$font,$brush,[float]$x,[float]$y) { $g.DrawString($msg,$font,$brush,$x,$y) }
function Get-ShotFile($num,$shot,$source){Join-Path $PSScriptRoot ('校样\'+$num+'_'+$shot+'_'+$source+'.png')}
function Add-Frame($path,[int]$x,[int]$y,[int]$w,[int]$h){
 $im=[Drawing.Image]::FromFile($path)
 try{
  $scale=[math]::Min($w/$im.Width,$h/$im.Height)
  $ww=[int]($scale*$im.Width);$hh=[int]($scale*$im.Height)
  $xx=[int]($x+($w-$ww)/2);$yy=[int]($y+($h-$hh)/2)
  if($im.Width -eq $ww -and $im.Height -eq $hh){
   $g.DrawImage($im,[Drawing.Rectangle]::new($xx,$yy,$ww,$hh),0,0,$ww,$hh,[Drawing.GraphicsUnit]::Pixel)
  }else{$g.DrawImage($im,$xx,$yy,$ww,$hh)}
 }finally{$im.Dispose()}
}
function New-ProofBoard($file,[int]$w,[int]$h,[scriptblock]$render){
 $bmp=[Drawing.Bitmap]::new($w,$h,[Drawing.Imaging.PixelFormat]::Format24bppRgb)
 $g=[Drawing.Graphics]::FromImage($bmp)
 try{
  $g.Clear($ink)
  $g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
  $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
  $g.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::HighQuality
  & $render
  $out=Join-Path $dir $file
  $bmp.Save($out,[Drawing.Imaging.ImageFormat]::Png)
 }finally{$g.Dispose();$bmp.Dispose()}
 Write-Output $file
}
if(!$Sheets){
 $list=if ($codes -eq 'all'){$names.Keys}else{$codes.Split(',')}
 foreach($id in $list){
  $cfg=Get-Content -LiteralPath (Join-Path $PSScriptRoot ('过程\'+$id+'_镜位.json')) -Raw -Encoding utf8 | ConvertFrom-Json
  foreach($label in '整栋','近景'){
   $W0=[int]$cfg.$label.w;$H0=[int]$cfg.$label.h
   New-ProofBoard ($id+'_'+$label+'.png') (2*$W0+76) ($H0+154) {
    Write-Label ($id+'   '+$names[$id]) $main $white 27 19
    Write-Label ('R02    /    '+$label) $mid $muted 27 80
    Write-Label ('R03    /    '+$label) $mid $gold ($W0+39) 80
    $caption='剑修    /    天剑宗建筑复审        同机位   ·   同焦距   ·   中性测试光'
    Write-Label $caption $tag $muted (2*$W0+44-$g.MeasureString($caption,$tag).Width) 35
    Add-Frame (Get-ShotFile $id $label 'R02') 32 122 $W0 $H0
    Add-Frame (Get-ShotFile $id $label 'R03') ($W0+44) 122 $W0 $H0
   }
  }
 }
}else{
 $thumbs=Join-Path $PSScriptRoot '缩略图'
 [void][IO.Directory]::CreateDirectory($thumbs)
 foreach($num in $names.Keys){
  $src=Get-ShotFile $num '整栋' 'R03'
  $im=[Drawing.Image]::FromFile($src)
  $w=[int](432*$im.Width/([Math]::Max($im.Width,$im.Height)))
  $h=[int](432*$im.Height/([Math]::Max($im.Width,$im.Height)))
  $im.Dispose()
  $bmp=[Drawing.Bitmap]::new($w,$h,[Drawing.Imaging.PixelFormat]::Format24bppRgb)
  $g=[Drawing.Graphics]::FromImage($bmp)
  try {
   $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
   $g.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::HighQuality
   Add-Frame $src 0 0 $w $h
   $bmp.Save((Join-Path $thumbs ($num+'.png')),[Drawing.Imaging.ImageFormat]::Png)
  }finally{$g.Dispose();$bmp.Dispose()}
 }
 $groups=@(@('002','003','005','006'),@('009','010','013','014'),@('015','016','017','018'))
 $topics='书斋与堂殿','庭院与楼阁','双塔与牌坊'
 foreach($idx in 0..2){
  if($codes -ne 'all' -and [int]$codes -ne $idx+1){continue}
  $hh=@(422,625,695)[$idx]
  $hh2=@(422,625,422)[$idx]
  if($idx -eq 1){$hh=422}
  $title=$topics[$idx]
  New-ProofBoard ('0'+($idx+1)+'_'+$title+'.png') 2600 (270+$hh+$hh2) {
   Write-Label ('天剑宗     /     '+$title) $main $white 31 16
   Write-Label 'R02    →    R03      ·      同机位整栋对照' $mid $gold 2035 28
   foreach($n in 0..3){
    $id=$groups[$idx][$n]
    $dx=37+($n%2)*1277
    $dy=86
    $height=$hh
    $width=620
    if($n -ge 2){$dy+=$hh+85;$height=$hh2}
    if($idx -eq 2 -and $n -lt 2){$width=463;$dx+=157}
    Write-Label ($id+'   '+$names[$id]) $mid $white ($dx-5) $dy
    Write-Label 'R02' $tag $muted ($dx+$width-55) ($dy+5)
    Write-Label 'R03' $tag $gold ($dx+$width+12) ($dy+5)
    Add-Frame (Get-ShotFile $id '整栋' 'R02') $dx ($dy+49) $width $height
    Add-Frame (Get-ShotFile $id '整栋' 'R03') ($dx+$width+9) ($dy+49) $width $height
   }
  }
 }
}
foreach($obj in $main,$mid,$tag,$small,$white,$muted,$gold){$obj.Dispose()}

