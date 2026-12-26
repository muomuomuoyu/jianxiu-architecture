$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$rows=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $PSScriptRoot '问题点.json')|ConvertFrom-Json
$folder=Split-Path -Parent $PSScriptRoot
$fmt=[System.Globalization.CultureInfo]::InvariantCulture
$im=[Drawing.Bitmap]::new(1800,2040)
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

Write-RailNote 32 19 '窄棱转角近拍' 34 $paper Bold
Write-RailNote 315 31 '上排为藏经阁端头。下两排沿用 V13 的试件，追踪 V12 窄棱峰值增幅最大的两处。' 21 $gray
Write-RailNote 1492 29 '125 mm　 /　原像素 1∶1' 21 $paper
$folder=Split-Path -Parent $PSScriptRoot
$copies=@()
foreach ($j in 0,1,2) {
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
    $f=Join-Path "$folder\校样" ($code+'_'+$tag+'_'+$v+'.png')
    $a=Get-Content -Raw -Encoding utf8 -LiteralPath ([IO.Path]::ChangeExtension($f,'json'))|ConvertFrom-Json
    if ((Get-FileHash -LiteralPath $f).Hash -ne $a.image){throw 'Unexpected file'}
    Write-RailNote $left ($top-46) ($v+'   '+$r.title+'   ·   '+$r.finish) 24 $ink Bold
    Write-RailNote ($left+588) ($top-44) ('窄棱峰值   '+$r.angles[$i+1].ToString('0.000',$fmt)+'°') 22 $paper
    $copies+=,@([IO.Path]::GetFileName($f),$left,$top)
 }
}
Write-RailNote 29 1994 '从整栋副本中单独取出原构件，同一机位、同一中性光。角度是该网格双侧窄棱的最大转角，峰值位置可能略有移动。' 20 $gray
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
$im.Save((Join-Path $folder '窄边_同机位.png'),[Drawing.Imaging.ImageFormat]::Png)
$im.Dispose()
