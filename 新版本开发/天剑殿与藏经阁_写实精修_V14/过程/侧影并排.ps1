$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$rows=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $PSScriptRoot '问题点.json')|ConvertFrom-Json
$folder=Split-Path -Parent $PSScriptRoot
$fmt=[System.Globalization.CultureInfo]::InvariantCulture
$im=[Drawing.Bitmap]::new(1800,750)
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

Write-RailNote 32 19 '藏经阁端头侧影' 34 $paper Bold
Write-RailNote 315 31 '同一根青黛栱臂，固定相机、构件位置与尺度。对照左边缘从直段转入弧面的位置。' 21 $gray
Write-RailNote 1492 29 '125 mm　 /　原像素 1∶1' 21 $paper
$folder=Split-Path -Parent $PSScriptRoot
$copies=@()
foreach ($j in 0) {
 $code=@('104','104','001')[$j]
 $tag=@('端头','回落','回落')[$j]
 $r=$rows.($code+'_'+$tag)
 $top=132+644*$j
 $source=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $PSScriptRoot ($code+'回读.json'))|ConvertFrom-Json
 $shape=$source.arc.meshes.($r.mesh)
 if ($shape.sha -ne $r.new -or $shape.source -ne $r.old){throw 'Wrong sample mesh'}
 if ($r.angles[0] -ne $shape.lipPeakV12Deg -or $r.angles[1] -ne $shape.lipPeakBeforeDeg -or $r.angles[2] -ne $shape.lipPeakAfterDeg){throw 'Angle mismatch'}
 Paint-RailLine 24 ($top-60) 1776 ($top-60) $grid
 foreach ($i in 0,1) {
    $left=24+$i*888
    $v=@('V13','V14')[$i]
    $ink=@($gold,$teal)[$i]
    $f=Join-Path "$folder\校样" ($code+'_侧影_'+$v+'.png')
    $a=Get-Content -Raw -Encoding utf8 -LiteralPath ([IO.Path]::ChangeExtension($f,'json'))|ConvertFrom-Json
    if ((Get-FileHash -LiteralPath $f).Hash -ne $a.image){throw 'Unexpected file'}
    Write-RailNote $left ($top-46) ($v+'   '+$r.title+'   ·   '+$r.finish) 24 $ink Bold
    Write-RailNote ($left+588) ($top-44) ('窄棱峰值   '+$r.angles[$i+1].ToString('0.000',$fmt)+'°') 22 $paper
    $copies+=,@([IO.Path]::GetFileName($f),$left,$top)
 }
}
Write-RailNote 29 705 '两版沿用同一构件和坐标。对照左侧台肩下方的短折线和弧面亮边。标注值为该网格双侧窄棱的最大转角。' 20 $gray
$g.Dispose()
$proofs=Join-Path $folder '校样'
function Copy-PlatePixels([System.Drawing.Bitmap]$plate, [string]$name, [System.Drawing.Rectangle]$detail, [int]$left, [int]$top) {
    $source = [System.Drawing.Bitmap]::FromFile((Join-Path $proofs $name))
    $fmt = [System.Drawing.Imaging.PixelFormat]::Format24bppRgb
    $dest = [System.Drawing.Rectangle]::new($left,$top,$detail.Width,$detail.Height)
    $data = $null
    $output = $null
    try {
        $dims=@(864,552)
        if ($source.Width -ne $dims[0] -or $source.Height -ne $dims[1]) {
            throw "$name 的尺寸与预设机位不符。"
        }
        $data = $source.LockBits($detail,[System.Drawing.Imaging.ImageLockMode]::ReadOnly,$fmt)
        $output = $plate.LockBits($dest,[System.Drawing.Imaging.ImageLockMode]::WriteOnly,$fmt)
        $span = [byte[]]::new($detail.Width * 3)
        for ($y=0; $y -lt $detail.Height; $y++) {
            [Runtime.InteropServices.Marshal]::Copy([IntPtr]::Add($data.Scan0,($data.Stride*$y)),$span,0,$span.Length)
            [Runtime.InteropServices.Marshal]::Copy($span,0,[IntPtr]::Add($output.Scan0,($output.Stride*$y)),$span.Length)
        }
    } finally {
        if ($null -ne $data) { $source.UnlockBits($data) }
        if ($null -ne $output) { $plate.UnlockBits($output) }
        $source.Dispose()
    }
}


foreach($q in $copies){Copy-PlatePixels $im $q[0] ([Drawing.Rectangle]::new(0,0,864,552)) $q[1] $q[2]}
$im.Save((Join-Path $folder '端头侧影_同机位.png'),[Drawing.Imaging.ImageFormat]::Png)
$im.Dispose()

# 001. Render each 864×552 image at native scale and plot the actual second differences below.
$pick=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $PSScriptRoot '内侧点.json')|ConvertFrom-Json
$chart=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $PSScriptRoot '内侧剖线.json')|ConvertFrom-Json
$tj=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $PSScriptRoot '001回读.json')|ConvertFrom-Json
$cj=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $PSScriptRoot '104回读.json')|ConvertFrom-Json
$shape=$tj.arc.meshes.($pick.mesh)
if($chart.mesh -ne $pick.mesh -or $shape.sha -ne $pick.new -or $shape.source -ne $pick.old -or $chart.fingerprints[2] -ne $shape.sha -or $chart.fingerprints[1] -ne $shape.source){throw 'Wrong inner sample'}
$oldDir=Join-Path (Split-Path -Parent $folder) ((Split-Path -Leaf $folder) -replace 'V14$','V13')
$oldTj=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $oldDir '过程\001回读.json')|ConvertFrom-Json
$oldCj=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $oldDir '过程\104回读.json')|ConvertFrom-Json
$up=@($oldTj.arc.meshes.PSObject.Properties | Where-Object { $_.Value.turnDiffRmsAfterDeg -gt $_.Value.turnDiffRmsBeforeDeg })
$back=@($up | Where-Object { $tj.arc.meshes.($_.Name).turnDiffRmsAfterDeg -le $_.Value.turnDiffRmsBeforeDeg })
if($up.Count -ne 19){throw 'Wrong original control group'}
$reference=@($shape.turnDiffRmsV12Deg,$shape.turnDiffRmsBeforeDeg,$shape.turnDiffRmsAfterDeg)
foreach ($i in 0,1,2){
 if([Math]::Abs($chart.angles[$i]-$reference[$i]) -gt .000001 -or [Math]::Abs($pick.angles[$i]-$reference[$i]) -gt .000001){throw 'Wrong inner angle'}
}
$im=[Drawing.Bitmap]::new(1800,1200,[System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
$g=[Drawing.Graphics]::FromImage($im)
try{
 $g.Clear([Drawing.ColorTranslator]::FromHtml('#161A1B'))
 $g.PageUnit=[Drawing.GraphicsUnit]::Pixel
 $g.SmoothingMode='AntiAlias';$g.TextRenderingHint='AntiAliasGridFit'
 Write-RailNote 25 19 '天剑殿内侧弧线' 34 $paper Bold
 Write-RailNote 339 30 ('V13 内侧波动增幅最大的栱臂　 /　 '+$pick.mesh) 21 $gray
 Write-RailNote 1491 29 '125 mm　 /　原像素 1∶1' 21 $paper
 Paint-RailLine 24 72 1776 72 $grid
 foreach ($i in 0,1){
   $x=24+$i*888
   $color=@($gold,$teal)[$i]
   $version=@('V13','V14')[$i]
   Write-RailNote $x 86 ($version+'   天剑殿   ·   '+$shape.finish) 24 $color Bold
   Write-RailNote ($x+544) 88 ('该网格波动   '+$chart.angles[$i+1].ToString('0.000000',$fmt)+'°') 22 $paper
 }
 $originX=133
 $endX=997
 $y0=1050
 $count=$chart.jumps.V13.Count
 if($count -lt 3 -or $count -ne $chart.jumps.V14.Count){throw 'Invalid center sample'}
 $limitStep=[Math]::Max(.01,[Math]::Ceiling((@($chart.jumps.V13+$chart.jumps.V14)|Measure-Object -Maximum).Maximum*20/4)/20)
 $scale=229.0/(4.0*$limitStep)
 Write-RailNote 24 718 '同一段弧线的逐点波动' 27 $paper Bold
 Write-RailNote 26 762 '纵轴为相邻转角差的绝对值，横轴为沿栱臂的采样序号。' 19 $gray
 foreach($j in 0,1){
    $x=687+154*$j
    $c=@($gold,$teal)[$j]
    Paint-RailLine $x 738 ($x+42) 738 $c 3
    Paint-RailMark ($x+21) 738 $c 4.5
    Write-RailNote ($x+51) 721 @('V13','V14')[$j] 22 $c Bold
 }
 foreach($tick in 0..4){
    $y=$y0-$tick*$limitStep*$scale
    Paint-RailLine $originX $y $endX $y $grid 1.2
    Write-RailNote 36 ($y-14) (($tick*$limitStep).ToString('0.00',$fmt)+'°') 19 $gray
    $i=[int][Math]::Round(($count-1)*$tick/4)
    Write-RailNote ($originX+($endX-$originX)*$i/($count-1)-9) ($y0+13) ($i+1).ToString() 18 $gray
 }
 foreach($idx in 0,1){
    $version=@('V13','V14')[$idx]
    $c=@($gold,$teal)[$idx]
    for($i=0;$i -lt $count;$i++){
       $x=$originX+($endX-$originX)*$i/($count-1)
       $y=$y0-$chart.jumps.$version[$i]*$scale
       if($i){Paint-RailLine $prevX $prevY $x $y $c 2.3}
       Paint-RailMark $x $y $c (@(3.9,2.6)[$idx])
       $prevX=$x;$prevY=$y
    }
 }
 Paint-RailLine 1040 718 1040 1090 $grid
 Write-RailNote 1084 718 '内侧曲线波动' 27 $paper Bold
 Write-RailNote 1086 763 '按构件实例与采样段数加权，单位为度。' 19 $gray
 $values=@()
 foreach($pair in @(@($oldTj,$tj),@($oldCj,$cj))){
    $values+=,@($pair[0].audit.turnDiffRmsBeforeDeg,$pair[0].audit.turnDiffRmsAfterDeg,$pair[1].audit.turnDiffRmsAfterDeg)
 }
 foreach($i in 0,1){
    Write-RailNote 1086 (860+$i*51) @('天剑殿','藏经阁')[$i] 22 $paper Bold
 }
 foreach($i in 0,1,2){
    $x=1232+179*$i
    $color=@($gray,$gold,$teal)[$i]
    Write-RailNote $x 811 @('V12','V13','V14')[$i] 22 $color Bold
    foreach($j in 0,1){
       Write-RailNote $x (860+$j*51) ($values[$j][$i].ToString('0.00000',$fmt)+'°') 23 $color
    }
 }
 Paint-RailLine 1086 972 1774 972 $grid
 Write-RailNote 1084 994 '天剑殿 V13 波动上升的 19 个网格中' 21 $gray
 Write-RailNote 1084 1036 ($back.Count.ToString()+' 个已回到 V12 或更低') 26 $teal Bold
 Paint-RailLine 24 1123 1776 1123 $grid
 Write-RailNote 26 1145 '左图只画一侧弧线，峰值位置可能转移。照片上方数值取整个网格两侧内轮廓相邻转角差的均方根，越低表示转折越均匀。' 20 $gray
} finally {$g.Dispose()}
try{
 foreach($i in 0,1){
    $name='001_内侧_'+@('V13','V14')[$i]+'.png'
    $file=Join-Path $proofs $name
    $a=Get-Content -Raw -Encoding utf8 -LiteralPath ([IO.Path]::ChangeExtension($file,'json'))|ConvertFrom-Json
    if((Get-FileHash -LiteralPath $file).Hash -ne $a.image){throw 'Changed inner image'}
    Copy-PlatePixels $im $name ([Drawing.Rectangle]::new(0,0,864,552)) (24+$i*888) 132
 }
 $im.Save((Join-Path $folder '内侧波动实测.png'),[Drawing.Imaging.ImageFormat]::Png)
}finally{$im.Dispose()}
