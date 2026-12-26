# V14. Compare the narrow-edge turning angles in the saved Blender reports.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$folder = Split-Path -Parent $PSScriptRoot
$target = Join-Path $folder '17处窄棱实测.png'
$fmt = [System.Globalization.CultureInfo]::InvariantCulture

function Get-JianxiuMeasurement($obj,[string]$field,[string]$source) {
    $raw = $obj.$field
    if ($null -eq $raw -or $raw -is [string] -or $raw -is [bool]) { throw "Missing or nonnumeric value $source/$field" }
    $value = [double]$raw
    if ([double]::IsNaN($value) -or [double]::IsInfinity($value) -or $value -lt 0) { throw "Invalid value $source/$field" }
    return $value
}

$houses = [ordered]@{'001'='天剑殿'; '104'='藏经阁'}
$summary = @()
$rows = @()
$peak = 0.0
foreach ($id in $houses.Keys) {
    $data = Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $PSScriptRoot ($id+'回读.json')) | ConvertFrom-Json
    $before = Get-JianxiuMeasurement $data.audit 'lipPeakBeforeDeg' "$id/audit"
    $after = Get-JianxiuMeasurement $data.audit 'lipPeakAfterDeg' "$id/audit"
    $peak = [Math]::Max($peak,[Math]::Max($before,$after))
    if ($null -eq $data.arc.meshes) { throw "Missing arc.meshes for $id" }
    $changes = @()
    foreach ($entry in $data.arc.meshes.PSObject.Properties) {
        $m = $entry.Value
        $mesh = $entry.Name
        $v11 = Get-JianxiuMeasurement $m 'lipPeakV11Deg' "$id/$mesh"
        $v12 = Get-JianxiuMeasurement $m 'lipPeakV12Deg' "$id/$mesh"
        $v13 = Get-JianxiuMeasurement $m 'lipPeakBeforeDeg' "$id/$mesh"
        $v14 = Get-JianxiuMeasurement $m 'lipPeakAfterDeg' "$id/$mesh"
        if ($v12 -le $v11) { continue }
        $count = Get-JianxiuMeasurement $m 'objects' "$id/$mesh"
        if ($count -le 0 -or $count -ne [Math]::Floor($count) -or [string]::IsNullOrWhiteSpace($m.finish)) { throw "Invalid count or finish for $id/$mesh" }
        $state = if ($v14 -lt $v13) { '下降' } elseif ($v14 -eq $v13) { '持平' } else { '升高' }
        $changes += [pscustomobject]@{
            House=$houses[$id]; Mesh=$mesh; Finish=$m.finish; Instances=[long]$count
            V11=$v11; V12=$v12; V13=$v13; V14=$v14; Rise=($v12-$v11); State=$state
        }
    }
    $summary += [pscustomobject]@{
        Name=$houses[$id]; Before=$before; After=$after
        Total=$changes.Count; Restored=@($changes | Where-Object { $_.V14 -le $_.V13 }).Count
    }
    $rows += @($changes | Sort-Object -Property @{Expression='Rise'; Descending=$true}, Mesh)
}
if ($rows.Count -ne 17) { throw "Expected 17 meshes where V12 exceeded V11, found $($rows.Count). Check source reports." }
$instances = ($rows | Measure-Object -Property Instances -Sum).Sum
$restored = ($summary | Measure-Object -Property Restored -Sum).Sum

function Format-JianxiuJointCount([long]$n) { return $n.ToString('N0',$fmt) }
function Format-JianxiuJointAngle([double]$n) { return $n.ToString('0.000000',$fmt)+'°' }
function Write-JianxiuJointText {
    param([float]$X,[float]$Y,[float]$Width,[string]$Text,[int]$Size,[string]$Ink,[string]$Style='Regular',[switch]$Right)
    $brush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($Ink))
    $font = $null
    try {
        # Reserve a fixed column for each label even on systems using fallback glyphs.
        for ($px=$Size; $px -ge 18; $px--) {
            if ($font) { $font.Dispose() }
            $font = [Drawing.Font]::new('Microsoft YaHei',[float]$px,[Drawing.FontStyle]$Style,[Drawing.GraphicsUnit]::Pixel)
            $textWidth = $g.MeasureString($Text,$font).Width
            if ($textWidth -le $Width) { break }
        }
        if ($textWidth -gt $Width) { throw "Joint graph label exceeds column width: $Text" }
        if ($Right) { $X = $X + $Width - $textWidth }
        $g.DrawString($Text,$font,$brush,$X,$Y)
    } finally {
        if ($font) { $font.Dispose() }
        $brush.Dispose()
    }
}
function Paint-JianxiuJointBar([float]$X,[float]$Y,[float]$Width,[float]$Height,[string]$Color) {
    if ($Width -le 0) { return }
    $brush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($Color))
    try { $g.FillRectangle($brush,$X,$Y,$Width,$Height) } finally { $brush.Dispose() }
}

$paper='#F5F1E9'; $gray='#B6C2C0'; $gold='#F4BC76'; $teal='#65D5C1'; $line='#394344'; $track='#293132'

$limit = [Math]::Max(0.5,[Math]::Ceiling($peak*2.0)/2.0)
$hazard = '#F69482'
$accent = if ($restored -eq $rows.Count) { $teal } else { $gold }
$im = [Drawing.Bitmap]::new(1620,1536,[Drawing.Imaging.PixelFormat]::Format24bppRgb)
try {
    $g = [Drawing.Graphics]::FromImage($im)
    try {
        $g.Clear([Drawing.ColorTranslator]::FromHtml('#161A1B'))
        $g.PageUnit = [Drawing.GraphicsUnit]::Pixel
        $g.SmoothingMode = 'AntiAlias'
        $g.TextRenderingHint = 'AntiAliasGridFit'

        Write-JianxiuJointText 45 22 900 '窄棱转角复测' 43 $paper Bold
        Write-JianxiuJointText 47 88 1000 ('V12 转角峰值高于 V11 的 '+$rows.Count+' 个网格，涉及 '+(Format-JianxiuJointCount $instances)+' 个构件实例。') 24 $gray
        Write-JianxiuJointText 1070 23 502 'V14 峰值不高于 V13' 23 $gray -Right
        Write-JianxiuJointText 1070 58 502 ("$restored / "+$rows.Count+' 个网格') 39 $accent Bold -Right
        Paint-JianxiuJointBar 48 141 1524 2 $line

        Write-JianxiuJointText 46 159 880 '两栋全部受测窄棱的最大转角' 27 $paper Bold
        Write-JianxiuJointText 1050 165 522 ('统一刻度　0° 至 '+$limit.ToString('0.#',$fmt)+'°') 21 $gray -Right
        Paint-JianxiuJointBar 810 213 1 152 $line
        foreach ($idx in 0,1) {
            $r=$summary[$idx]
            $x=46+785*$idx
            Write-JianxiuJointText $x 211 228 $r.Name 28 $paper Bold
            Write-JianxiuJointText ($x+265) 216 474 ('未升高　'+$r.Restored+' / '+$r.Total+' 个网格') 22 $gray -Right
            foreach ($j in 0,1) {
                $y=267+49*$j
                $v=@($r.Before,$r.After)[$j]
                $tint=@($gold,$teal)[$j]
                Write-JianxiuJointText $x $y 80 ('V'+(13+$j)) 23 $tint Bold
                Paint-JianxiuJointBar ($x+88) ($y+10) 451 12 $track
                Paint-JianxiuJointBar ($x+88) ($y+10) (451*$v/$limit) 12 $tint
                Write-JianxiuJointText ($x+553) ($y-2) 186 (Format-JianxiuJointAngle $v) 24 $tint Bold -Right
            }
        }
        Paint-JianxiuJointBar 48 383 1524 2 $line
        Write-JianxiuJointText 46 404 408 '网格名称' 22 $gray Bold
        Write-JianxiuJointText 466 404 114 '建筑' 22 $gray Bold
        Write-JianxiuJointText 602 404 95 '漆面' 22 $gray Bold
        Write-JianxiuJointText 690 404 90 '实例' 22 $gray Bold -Right
        Write-JianxiuJointText 790 404 153 'V11' 23 $gray Bold -Right
        Write-JianxiuJointText 952 404 153 'V12' 23 $gray Bold -Right
        Write-JianxiuJointText 1114 404 153 'V13' 23 $gold Bold -Right
        Write-JianxiuJointText 1276 404 153 'V14' 23 $teal Bold -Right
        Write-JianxiuJointText 1438 404 133 '较 V13' 22 $gray Bold -Right
        for ($i=0; $i -lt $rows.Count; $i++) {
            $m=$rows[$i]
            $y=452+55*$i
            if ($i % 2 -eq 0) { Paint-JianxiuJointBar 39 $y 1542 55 '#1E2526' }
            if ($i -gt 0 -and $rows[$i-1].House -ne $m.House) { Paint-JianxiuJointBar 39 $y 1542 2 '#72928D' }
            $y+=10
            $color = if ($m.V14 -lt $m.V13) { $teal } elseif ($m.V14 -eq $m.V13) { $gray } else { $hazard }
            Write-JianxiuJointText 46 $y 408 $m.Mesh 24 $paper
            Write-JianxiuJointText 466 $y 114 $m.House 23 $gray
            Write-JianxiuJointText 602 $y 95 $m.Finish 23 $gray
            Write-JianxiuJointText 690 $y 90 (Format-JianxiuJointCount $m.Instances) 24 $gray -Right
            Write-JianxiuJointText 790 $y 153 (Format-JianxiuJointAngle $m.V11) 21 $gray -Right
            Write-JianxiuJointText 952 $y 153 (Format-JianxiuJointAngle $m.V12) 21 $gray -Right
            Write-JianxiuJointText 1114 $y 153 (Format-JianxiuJointAngle $m.V13) 21 $gold -Right
            Write-JianxiuJointText 1276 $y 153 (Format-JianxiuJointAngle $m.V14) 21 $teal -Right
            Write-JianxiuJointText 1438 $y 133 $m.State 22 $color Bold -Right
        }
        Paint-JianxiuJointBar 48 1401 1524 2 $line
        Write-JianxiuJointText 46 1420 1524 '每行显示一个独立网格的窄棱转角峰值，按建筑分组，再按 V12 相对 V11 的增幅从大到小排列。' 22 $paper
        Write-JianxiuJointText 46 1463 1524 '峰值越小，窄棱最陡的一折越缓。各版在整个网格上取最大值，最陡处的顶点序号可能发生变化。' 21 $gray
        $im.Save($target,[Drawing.Imaging.ImageFormat]::Png)
    } finally { $g.Dispose() }
} finally { $im.Dispose() }
Write-Output $target
