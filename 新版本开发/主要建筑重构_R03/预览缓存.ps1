# 测试台 1024 纹理级别。逐张读取本次 D 盘缓存，避免 Cycles 同时展开一整批原大贴图。
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$root='D:\JX_BuildCache\R03_local'
if($env:TEMP -ne "$root\temp"){throw 'Unexpected scratch location'}
$limit=if($env:JX_TEX -eq '2048'){2048}else{1024}
$cache=Join-Path $root "cache\mip$limit"
[void][IO.Directory]::CreateDirectory($cache)
$wrap=[Drawing.Imaging.ImageAttributes]::new()
$wrap.SetWrapMode([Drawing.Drawing2D.WrapMode]::TileFlipXY)
foreach($file in Get-ChildItem "$root\cache\packed" -File){
 if($file.Name -notmatch '^[a-f0-9]{64}\.(png|jpg|jpeg)$'){continue}
 $to=Join-Path $cache ($file.BaseName+'.png')
 if(Test-Path -LiteralPath $to){continue}
 if((Get-FileHash -LiteralPath $file.FullName).Hash -ne $file.BaseName){throw 'Mismatch'}
 $im=[Drawing.Image]::FromFile($file.FullName)
 try{
  $factor=[double]$limit/[Math]::Max($im.Width,$im.Height)
  if($factor -ge 1){continue}
  $w=[Math]::Max(1,[int]($im.Width*$factor));$h=[Math]::Max(1,[int]($im.Height*$factor))
  $bmp=[Drawing.Bitmap]::new($w,$h,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
  $g=[Drawing.Graphics]::FromImage($bmp)
  try {
   $g.CompositingMode=[Drawing.Drawing2D.CompositingMode]::SourceCopy
   $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
   $g.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::Half
   $g.DrawImage($im,[Drawing.Rectangle]::new(0,0,$w,$h),0,0,$im.Width,$im.Height,[Drawing.GraphicsUnit]::Pixel,$wrap)
   $bmp.Save($to,[Drawing.Imaging.ImageFormat]::Png)
  }finally{$g.Dispose();$bmp.Dispose()}
 }finally{$im.Dispose()}
}
$wrap.Dispose()


