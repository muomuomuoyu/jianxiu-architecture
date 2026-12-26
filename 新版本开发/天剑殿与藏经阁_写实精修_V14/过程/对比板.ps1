param([switch]$WoodOnly,[ValidateSet('001','104')][string]$Building)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

# 只拼排已出图的校样。上排按同一个矩形逐像素取样，下排完整等比缩小。
$out = Split-Path -Parent $PSScriptRoot
$proofs = Join-Path $out '校样'
$ids = @('001', '104')
if ($Building) {
    $ids = @($Building)
    $WoodOnly = $true
}
$versions = @('V13', 'V14')
$views = @('弧口', '斗栱')
$buildings = @{ '001' = '天剑殿'; '104' = '藏经阁' }
$lensByView = @{}
$proofByView = @{}
$faceNotes = @{}
# 沿用 V13 的弧口原像素特写位置。每栋两版使用同一原图裁框。
$closeCrop = @{
    '001' = [System.Drawing.Rectangle]::new(148,134,808,490)
    '104' = [System.Drawing.Rectangle]::new(376,140,808,490)
}
$full = [System.Drawing.Rectangle]::new(0,0,1320,825)

foreach ($id in $ids) {
    # Use both counts from the reopened V14 record, not from the render subset.
    $readback = Get-Content -LiteralPath (Join-Path $PSScriptRoot ($id+'回读.json')) -Raw -Encoding UTF8 | ConvertFrom-Json
    $before = [long]$readback.sourceNative.counts.unique_faces
    $after = [long]$readback.native.counts.unique_faces
    $faceNotes[$id] = '同机位     /     完好态     /     中性测试光'
    if ($readback.reopened -and $before -gt 0 -and $after -gt 0) {
        $fmt = [System.Globalization.CultureInfo]::InvariantCulture
        $faceNotes[$id] = '整栋独立网格面数   V13  ' + $before.ToString('N0',$fmt) + '   →   V14  ' + $after.ToString('N0',$fmt) + '      /      中性测试光'
    }
    foreach ($view in ($views + @('补间','斜面','檐下'))) {
        if ($WoodOnly -and $view -eq '檐下') { continue }
        if ($WoodOnly -and $view -eq '补间') { continue }
        if ($WoodOnly -and $view -eq '斜面' -and $Building -ne '104') { continue }
        $key = $id + '_' + $view
        foreach ($version in $versions) {
            $base = $key + '_' + $version
            $metaPath = Join-Path $proofs ($base + '.json')
            $meta = Get-Content -LiteralPath $metaPath -Raw -Encoding UTF8 | ConvertFrom-Json
            $source = if ($version -eq 'V13') { $readback.sourceHash } else { $readback.sha }
            if (-not $source -or $source -ne $meta.source) { throw "$base.png 与整栋回读记录不一致。" }
            $lens = [double]$meta.config.lens
            if ($lens -le 0 -or [double]::IsInfinity($lens) -or [double]::IsNaN($lens)) {
                throw "$metaPath 的 config.lens 缺失或不合法。"
            }
            if ($lensByView.ContainsKey($key) -and $lensByView[$key] -ne $lens) {
                throw "$key 的两版焦距不一致。"
            }
            $lensByView[$key] = $lens
            $imagePath = Join-Path $proofs ($base + '.png')
            if (-not (Test-Path -LiteralPath $imagePath -PathType Leaf)) {
                throw "缺少校样 $base.png"
            }
            if ((Get-FileHash -LiteralPath $imagePath -Algorithm SHA256).Hash -ne $meta.image) {
                throw "$base.png 与出图记录不一致。"
            }
            $signature = @($meta.config, $meta.env, $meta.light) | ConvertTo-Json -Depth 10 -Compress
            if ($proofByView.ContainsKey($key) -and $proofByView[$key] -ne $signature) {
                throw "$key 的两版机位参数、可见构件或测试光记录不一致。"
            }
            $proofByView[$key] = $signature
        }
    }
}

function Get-PlateLens([string]$id, [string]$view) {
    $lensByView[$id + '_' + $view].ToString('0.###',[System.Globalization.CultureInfo]::InvariantCulture)
}

function New-PlateInk([string]$hex) {
    [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml($hex))
}
$background = [System.Drawing.ColorTranslator]::FromHtml('#161A1B')
$main = New-PlateInk '#F4F0E7'
$dim = New-PlateInk '#C1C9C8'
$gold = New-PlateInk '#EACA92'
$rule = New-PlateInk '#3A4242'
$px = [System.Drawing.GraphicsUnit]::Pixel
$bold = [System.Drawing.FontStyle]::Bold
$plain = [System.Drawing.FontStyle]::Regular
$titleFont = [System.Drawing.Font]::new('Microsoft YaHei',29,$bold,$px)
$labelFont = [System.Drawing.Font]::new('Microsoft YaHei',21,$plain,$px)
$noteFont = [System.Drawing.Font]::new('Microsoft YaHei',19,$plain,$px)
$codeFont = [System.Drawing.Font]::new('Consolas',25,$bold,$px)
$wrap = [System.Drawing.Imaging.ImageAttributes]::new()
$wrap.SetWrapMode([System.Drawing.Drawing2D.WrapMode]::TileFlipXY)

function Write-PlateRight($g, $value, $font, $ink, [int]$right, [int]$top) {
    $width = $g.MeasureString($value, $font).Width
    $g.DrawString($value, $font, $ink, [single]($right - $width), [single]$top)
}

function Copy-PlatePixels([System.Drawing.Bitmap]$plate, [string]$name, [System.Drawing.Rectangle]$detail, [int]$left, [int]$top) {
    $source = [System.Drawing.Bitmap]::FromFile((Join-Path $proofs $name))
    $fmt = [System.Drawing.Imaging.PixelFormat]::Format24bppRgb
    $dest = [System.Drawing.Rectangle]::new($left,$top,$detail.Width,$detail.Height)
    $data = $null
    $output = $null
    try {
        $dims=if($name -match '_斗栱_'){@(1320,825)}elseif($name -match '_檐下_'){@(1296,840)}else{@(1344,810)}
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

function New-WoodReviewPlate([string]$id) {
    $detail = $closeCrop[$id]
    $plate = [System.Drawing.Bitmap]::new(1680,1204,[System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    try {
        $g = [System.Drawing.Graphics]::FromImage($plate)
        try {
            $g.Clear($background)
            $g.PageUnit = $px
            $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
            $g.DrawString($id,$codeFont,$gold,23,26)
            $g.FillRectangle($rule,91,24,2,29)
            $g.DrawString(($buildings[$id] + '   ·   木构反光与窄边轮廓'),$titleFont,$main,110,15)
            Write-PlateRight $g ($faceNotes[$id]) $noteFont $dim 1656 24
            $g.FillRectangle($rule,24,73,1632,1)

            foreach ($row in 0,1) {
                $view = $views[$row]
                $lens = Get-PlateLens $id $view
                if ($row -eq 0) {
                    $caption = ('{0} mm     /     局部原像素   1∶1' -f $lens)
                    $top = 128
                } else {
                    $caption = ('{0} mm     /     完整画幅' -f $lens)
                    $top = 675
                    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
                }
                $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::Half
                foreach ($col in 0,1) {
                    $version = $versions[$col]
                    $ink = if ($col -eq 0) { $main } else { $gold }
                    $left = 24 + 824 * $col
                    $g.DrawString($version,$codeFont,$ink,$left,($top-41))
                    $g.DrawString($view,$labelFont,$ink,($left+68),($top-43))
                    Write-PlateRight $g $caption $noteFont $dim ($left+808) ($top-41)
                    if ($row -eq 0) { continue } # 上排在绘制结束后按行复制 RGB。
                    $name = '{0}_{1}_{2}.png' -f $id,$view,$version
                    $image = [System.Drawing.Image]::FromFile((Join-Path $proofs $name))
                    try {
                        if (-not $image.Size.Equals($full.Size)) {
                            throw "$name 的尺寸与预设机位不符。"
                        }
                        $dest = [System.Drawing.Rectangle]::new($left,$top,808,505)
                        $g.DrawImage($image,$dest,$full.X,$full.Y,$full.Width,$full.Height,$px,$wrap)
                    } finally {
                        $image.Dispose()
                    }
                }
            }
        } finally {
            $g.Dispose()
        }
        foreach ($col in 0,1) {
            $name = '{0}_弧口_{1}.png' -f $id,$versions[$col]
            Copy-PlatePixels $plate $name $detail (24+824*$col) 128
        }
        $target = Join-Path $out ($id + '木构_同机位.png')
        $plate.Save($target,[System.Drawing.Imaging.ImageFormat]::Png)
        Write-Output $target
    } finally {
        $plate.Dispose()
    }
}

function New-BracketPlate {
    $plate = [System.Drawing.Bitmap]::new(1680,1478,[System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $detail = [System.Drawing.Rectangle]::new(124,130,808,632)
    try {
        $g = [System.Drawing.Graphics]::FromImage($plate)
        try {
            $g.Clear($background)
            $g.PageUnit = $px
            $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
            $g.DrawString('补间铺作   ·   倒角与栱底轮廓',$titleFont,$main,21,15)
            Write-PlateRight $g '局部原像素   1∶1     /     完好态     /     中性测试光' $noteFont $dim 1656 24
            $g.FillRectangle($rule,24,73,1632,1)
            foreach ($row in 0,1) {
                $top = 128 + 694 * $row
                $id = $ids[$row]
                $lens = Get-PlateLens $id '补间'
                foreach ($col in 0,1) {
                    $left = 24 + 824 * $col
                    $ink = if ($col -eq 0) { $main } else { $gold }
                    $g.DrawString($versions[$col],$codeFont,$ink,$left,($top-41))
                    $g.DrawString($buildings[$id],$labelFont,$ink,($left+68),($top-43))
                    Write-PlateRight $g ($lens + ' mm') $noteFont $dim ($left+808) ($top-41)
                }
            }
        } finally { $g.Dispose() }
        foreach ($row in 0,1) {
          $top = 128 + 694 * $row
          $id = $ids[$row]
          foreach ($col in 0,1) {
            $name = '{0}_补间_{1}.png' -f $id,$versions[$col]
            Copy-PlatePixels $plate $name $detail (24+824*$col) $top
          }
        }
        $target = Join-Path $out '补间_同机位.png'
        $plate.Save($target,[System.Drawing.Imaging.ImageFormat]::Png)
        Write-Output $target
    } finally { $plate.Dispose() }
}

function New-JianxiuGrainPlate([string]$view) {
    $caption = '背光弧口    /    窄棱细节'
    $filename = '背光_同机位.png'
    $cuts = @([System.Drawing.Rectangle]::new(354,233,512,336),[System.Drawing.Rectangle]::new(414,219,512,336))
    if ($view -eq '斜面') {
        $caption = '朱漆栱头    /    纹理转折'
        $filename = '木口_同机位.png'
        $cuts = @([System.Drawing.Rectangle]::new(207,0,512,336),[System.Drawing.Rectangle]::new(378,471,512,336))
    }
    $plate = [System.Drawing.Bitmap]::new(1072,848,[System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    try {
        $g = [System.Drawing.Graphics]::FromImage($plate)
        try {
            $g.Clear($background)
            $g.PageUnit = $px
            $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
            $g.DrawString($caption,$titleFont,$main,16,9)
            Write-PlateRight $g '中性测试光    ·    原像素 1∶1' $noteFont $dim 1052 18
            foreach ($row in 0,1) {
                $top = 102 + 390*$row
                $id = $ids[$row]
                foreach ($col in 0,1) {
                    $left = 20 + 520*$col
                    $ink = if ($col -eq 1) { $gold } else { $main }
                    $g.DrawString($versions[$col],$codeFont,$ink,$left,($top-38))
                    $g.DrawString($buildings[$id],$labelFont,$ink,($left+64),($top-42))
                    Write-PlateRight $g ((Get-PlateLens $id $view)+' mm') $noteFont $dim ($left+512) ($top-39)
                }
            }
        } finally { $g.Dispose() }
        foreach ($row in 0,1) {
            foreach ($col in 0,1) {
                $name = '{0}_{1}_{2}.png' -f $ids[$row],$view,$versions[$col]
                Copy-PlatePixels $plate $name $cuts[$row] (20+520*$col) (102+390*$row)
            }
        }
        $target = Join-Path $out $filename
        $plate.Save($target,[System.Drawing.Imaging.ImageFormat]::Png)
        Write-Output $target
    } finally { $plate.Dispose() }
}

function New-JianxiuEndPlate {
    $caption = '藏经阁    /    朱漆栱头'
    $filename = '藏经阁木口_同机位.png'
    $cuts = @([System.Drawing.Rectangle]::new(337,425,600,384),[System.Drawing.Rectangle]::new(330,218,600,384))
    $views104 = @('斜面','斗栱')
    $plate = [System.Drawing.Bitmap]::new(1256,944,[System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    try {
        $g = [System.Drawing.Graphics]::FromImage($plate)
        try {
            $g.Clear($background)
            $g.PageUnit = $px
            $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
            $g.DrawString($caption,$titleFont,$main,16,9)
            Write-PlateRight $g '中性测试光    ·    原像素 1∶1' $noteFont $dim 1236 18
            foreach ($row in 0,1) {
                $top = 102 + 438*$row
                $view = $views104[$row]
                foreach ($col in 0,1) {
                    $left = 20 + 616*$col
                    $ink = if ($col -eq 1) { $gold } else { $main }
                    $g.DrawString($versions[$col],$codeFont,$ink,$left,($top-38))
                    $g.DrawString(@('横切与顺纹','檐下斗栱')[$row],$labelFont,$ink,($left+64),($top-42))
                    Write-PlateRight $g ((Get-PlateLens '104' $view)+' mm') $noteFont $dim ($left+600) ($top-39)
                }
            }
        } finally { $g.Dispose() }
        foreach ($row in 0,1) {
            foreach ($col in 0,1) {
                $name = '{0}_{1}_{2}.png' -f '104',$views104[$row],$versions[$col]
                Copy-PlatePixels $plate $name $cuts[$row] (20+616*$col) (102+438*$row)
            }
        }
        $target = Join-Path $out $filename
        $plate.Save($target,[System.Drawing.Imaging.ImageFormat]::Png)
        Write-Output $target
    } finally { $plate.Dispose() }
}

function New-JianxiuColumnPlate {
    $caption = '木构反光    /    柱漆与横枋'
    $filename = '柱漆_同机位.png'
    $cuts = @([System.Drawing.Rectangle]::new(386,416,600,384),[System.Drawing.Rectangle]::new(686,444,600,384))
    $columnViews = @('斗栱','檐下')
    $plate = [System.Drawing.Bitmap]::new(1256,944,[System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    try {
        $g = [System.Drawing.Graphics]::FromImage($plate)
        try {
            $g.Clear($background)
            $g.PageUnit = $px
            $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
            $g.DrawString($caption,$titleFont,$main,16,9)
            Write-PlateRight $g '中性测试光    ·    原像素 1∶1' $noteFont $dim 1236 18
            foreach ($row in 0,1) {
                $top = 102 + 438*$row
                $view = $columnViews[$row]
                foreach ($col in 0,1) {
                    $left = 20 + 616*$col
                    $ink = if ($col -eq 1) { $gold } else { $main }
                    $g.DrawString($versions[$col],$codeFont,$ink,$left,($top-38))
                    $g.DrawString(@('天剑殿','藏经阁')[$row],$labelFont,$ink,($left+64),($top-42))
                    Write-PlateRight $g ((Get-PlateLens $ids[$row] $view)+' mm') $noteFont $dim ($left+600) ($top-39)
                }
            }
        } finally { $g.Dispose() }
        foreach ($row in 0,1) {
            foreach ($col in 0,1) {
                $name = '{0}_{1}_{2}.png' -f $ids[$row],$columnViews[$row],$versions[$col]
                Copy-PlatePixels $plate $name $cuts[$row] (20+616*$col) (102+438*$row)
            }
        }
        $target = Join-Path $out $filename
        $plate.Save($target,[System.Drawing.Imaging.ImageFormat]::Png)
        Write-Output $target
    } finally { $plate.Dispose() }
}

try {
    if (-not $Building -and -not $WoodOnly) {New-JianxiuColumnPlate}
    if (-not $Building) {New-JianxiuGrainPlate '弧口'}
    if (-not $WoodOnly -or $Building -eq '104') {New-JianxiuEndPlate}
    if (-not $WoodOnly) {New-JianxiuGrainPlate '斜面'}
    foreach ($id in $ids) { New-WoodReviewPlate $id }
    if (-not $WoodOnly) { New-BracketPlate }
} finally {
    foreach ($resource in $wrap,$titleFont,$labelFont,$noteFont,$codeFont,$main,$dim,$gold,$rule) {
        $resource.Dispose()
    }
}
