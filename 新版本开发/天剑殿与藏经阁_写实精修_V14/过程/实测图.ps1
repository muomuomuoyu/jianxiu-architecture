$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$rows=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $PSScriptRoot '窄棱剖线.json')|ConvertFrom-Json
$folder=Split-Path -Parent $PSScriptRoot
$fmt=[System.Globalization.CultureInfo]::InvariantCulture
$im=[Drawing.Bitmap]::new(1360,928)
$g=[Drawing.Graphics]::FromImage($im)
$g.Clear([Drawing.ColorTranslator]::FromHtml('#161A1B'))
$g.SmoothingMode='AntiAlias';$g.TextRenderingHint='AntiAliasGridFit'
$paper='#F5F1E9';$gray='#B6C2C0';$teal='#65D5C1';$gold='#F4BC76';$grid='#354040'
function Write-RailNote($x,$y,$s,$size,$color,$style='Regular') {
 $font=[Drawing.Font]::new('Microsoft YaHei',[float]$size,[Drawing.FontStyle]$style,[Drawing.GraphicsUnit]::Pixel)
 $brush=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($color))
 $g.DrawString([string]$s,$font,$brush,[float]$x,[float]$y)
 $brush.Dispose();$font.Dispose()
}
function Paint-RailLine($x,$y,$u,$v,$color,$width=1) {
 $pen=[Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml($color),[float]$width)
 $g.DrawLine($pen,[float]$x,[float]$y,[float]$u,[float]$v)
 $pen.Dispose()
}
function Paint-RailMark($x,$y,$color,$radius){
 $brush=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($color))
 $g.FillEllipse($brush,[float]($x-$radius),[float]($y-$radius),[float](2*$radius),[float](2*$radius))
 $brush.Dispose()
}
Write-RailNote 35 25 '窄棱剖线与转角' 34 $paper Bold
Write-RailNote 38 80 '沿 V13 转角最大的窄棱，追踪两版同一组顶点。即使峰值位置移动，取样位置也保持一致。' 19 $gray
foreach($j in 0,1){
 $x=984+190*$j
 $col=@($gold,$teal)[$j]
 Paint-RailLine $x 52 ($x+44) 52 $col 3
 Paint-RailMark ($x+22) 52 $col 5
 Write-RailNote ($x+53) 33 @('V13','V14')[$j] 23 $col Bold
}
foreach($j in 0,1){
 $oy=130+$j*359
 $code=@('001','104')[$j];$r=$rows.$code
 $verify=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $PSScriptRoot ($code+'回读.json'))|ConvertFrom-Json
 $shape=$verify.arc.meshes.($r.mesh)
 if($shape.sha -ne $r.fingerprints[1] -or $shape.source -ne $r.fingerprints[0]){throw 'Sample hash mismatch'}
 $a=[math]::Min(($r.V13.Count-13),[math]::Max(0,([int]$r.peak-6)));$b=$a+12
 $u=$r.V13[$a];$v=$r.V13[$b]
 $dx=$v[0]-$u[0];$dy=$v[1]-$u[1]
 $d=[Math]::Sqrt($dx*$dx+$dy*$dy)
 $sin=$dy/$d;$cos=$dx/$d
 # Calculate one transform for both editions, including the translated end cap.
 $xs=@(); $ys=@()
 foreach($version in 'V13','V14'){
   foreach($i in $a..$b){
      $p=$r.$version[$i];$rx=$p[0]-$u[0];$ry=$p[1]-$u[1]
      $xs+=($rx*$cos+$ry*$sin)
      $ys+=($ry*$cos-$rx*$sin)
   }
 }
 $xr=$xs | Measure-Object -Minimum -Maximum
 $yr=$ys | Measure-Object -Minimum -Maximum
 $zoom=[Math]::Min(552.0/[Math]::Max(.0001,($xr.Maximum-$xr.Minimum)),150.0/[Math]::Max(.0001,($yr.Maximum-$yr.Minimum)))
 $mx=.5*($xr.Minimum+$xr.Maximum)
 $my=.5*($yr.Minimum+$yr.Maximum)
 $pk0=[math]::Max([math]::Abs(($r.angle13|Measure-Object -Minimum).Minimum),($r.angle13|Measure-Object -Maximum).Maximum)
 $pk1=[math]::Max([math]::Abs(($r.angle14|Measure-Object -Minimum).Minimum),($r.angle14|Measure-Object -Maximum).Maximum)
 if([math]::Abs($pk0-$verify.audit.lipPeakBeforeDeg) -gt .0001 -or $pk1 -gt ($shape.lipPeakAfterDeg+.0001)){throw 'Peak does not correspond to mesh'}
 Paint-RailLine 38 $oy 1320 $oy $grid
 Write-RailNote 37 ($oy+18) ($code+'　'+$r.title) 25 $paper Bold
 Write-RailNote 300 ($oy+21) '该棱最大转角' 19 $gray
 Write-RailNote 437 ($oy+14) ($pk0.ToString('0.0000',$fmt)+'°') 26 $gold Bold
 Write-RailNote 552 ($oy+13) '→' 25 $gray
 Write-RailNote 596 ($oy+14) ($pk1.ToString('0.0000',$fmt)+'°') 26 $teal Bold
 Write-RailNote 1010 ($oy+22) $r.mesh 17 $gray
 Write-RailNote 38 ($oy+79) '局部轮廓　横纵等比例' 19 $paper
 $caption='对齐基准为 V13 起点与方向'
 if ($r.endMoves.Count -gt 0) {
    $move=$r.endMoves[0]
    $dist=[Math]::Sqrt([double]$move.deltaMM[0]*$move.deltaMM[0]+[double]$move.deltaMM[1]*$move.deltaMM[1]+[double]$move.deltaMM[2]*$move.deltaMM[2])
    $caption=('顶点 '+$move.vertex+' 位移 '+$dist.ToString('0.000',$fmt)+' mm')
 }
 Write-RailNote 301 ($oy+80) $caption 18 $gray
 Write-RailNote 733 ($oy+79) '逐点转角' 19 $paper
 Write-RailNote 1110 ($oy+80) ('剖线点位 '+$a+' 至 '+$b) 17 $gray
 foreach($step in 0,2,4,6){
    $y=$oy+287-$step*26
    Paint-RailLine 786 $y 1312 $y $grid 1
    Write-RailNote 739 ($y-13) ($step.ToString()+'°') 17 $gray
 }
 foreach($i in 0..12){
   $x=792+42.8*$i
   if($i%2 -eq 0){Write-RailNote ($x-10) ($oy+309) ($a+$i) 16 $gray}
 }
 foreach($idx in 0,1){
    $col=@($gold,$teal)[$idx]
    $key=@('V13','V14')[$idx];$turn=@('angle13','angle14')[$idx]
    foreach($i in $a..$b){
      $p=$r.$key[$i];$rx=$p[0]-$u[0];$ry=$p[1]-$u[1]
      $x=356+$zoom*($rx*$cos+$ry*$sin-$mx)
      $y=$oy+203+$zoom*($ry*$cos-$rx*$sin-$my)
      $tx=792+42.8*($i-$a);$ty=$oy+287-26*$r.$turn[$i]
      if($i -gt $a){Paint-RailLine $lx $ly $x $y $col 2.6; Paint-RailLine $ltx $lty $tx $ty $col 2.4}
      $radius=@(5,3.8)[$idx]
      Paint-RailMark $x $y $col $radius
      Paint-RailMark $tx $ty $col $radius
      $lx=$x;$ly=$y;$ltx=$tx;$lty=$ty
    }
 }
 $bar=if(5*$zoom -le 400){5}elseif(2*$zoom -le 400){2}else{1}
 $cx=70+$bar*$zoom
 Paint-RailLine 70 ($oy+313) $cx ($oy+313) $gray 2
 foreach($xx in 70,$cx){Paint-RailLine $xx ($oy+307) $xx ($oy+319) $gray 2}
 Write-RailNote ($cx+11) ($oy+299) ($bar.ToString()+' mm') 17 $gray
}
Paint-RailLine 38 848 1320 848 $grid
Write-RailNote 38 873 '同一剖线的两版共用坐标和比例，保留端点实际位移。转角表示相邻两段的方向变化，负值表示局部反折。' 18 $gray
$g.Dispose()
$im.Save((Join-Path $folder '窄棱实测.png'),[Drawing.Imaging.ImageFormat]::Png)
$im.Dispose()
