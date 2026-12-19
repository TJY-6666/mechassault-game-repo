# Rebuild the launcher on Windows using the built-in .NET Framework.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$iconPath = Join-Path $PSScriptRoot 'RIFTGUARD.ico'
$compiler = Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $compiler)) {
    $compiler = Join-Path $env:SystemRoot 'Microsoft.NET\Framework\v4.0.30319\csc.exe'
}
function Get-LogoPath([int[]] $coordinates) {
    $points = for ($j=0; $j -lt $coordinates.Length; $j+=2) {
        [Drawing.PointF]::new($coordinates[$j], $coordinates[$j+1])
    }
    return [Drawing.PointF[]] $points
}
# The italic R, cut corners and open counter are drawn in a 256-unit grid.
function New-LogoFrame([int] $size) {
    $surface = [Drawing.Bitmap]::new(4*$size, 4*$size)
    $frame = [Drawing.Bitmap]::new($size,$size)
    $graph = [Drawing.Graphics]::FromImage($surface)
    $scaled = [Drawing.Graphics]::FromImage($frame)
    $graphite = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#10151a'))
    $orange = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#ff692c'))
    $stream = [IO.MemoryStream]::new()
    try {
        $graph.SmoothingMode = 'AntiAlias'
        $graph.ScaleTransform($size/64.0, $size/64.0)
        $graph.FillPolygon($graphite, [Drawing.PointF[]] (Get-LogoPath @(4,34, 34,4, 222,4, 252,34, 252,222, 222,252, 34,252, 4,222)))
        $graph.FillPolygon($orange, [Drawing.PointF[]] (Get-LogoPath @(72,47, 190,47, 216,75, 204,131, 167,154, 202,209, 145,209, 111,154, 97,154, 85,209, 37,209)))
        $graph.FillPolygon($graphite, [Drawing.PointF[]] (Get-LogoPath @(112,85, 160,85, 166,93, 162,110, 151,117, 105,117)))
        $scaled.InterpolationMode = 'HighQualityBicubic'
        $scaled.PixelOffsetMode = 'HighQuality'
        $scaled.DrawImage($surface, [Drawing.Rectangle]::new(0,0,$size,$size))
        $frame.Save($stream, [Drawing.Imaging.ImageFormat]::Png)
        return ,$stream.ToArray()
    } finally {
        foreach ($resource in @($graph,$scaled,$graphite,$orange,$surface,$frame,$stream)) { $resource.Dispose() }
    }
}
$sizes = @(16,20,24,32,40,48,64,96,128,256)
$frames = foreach ($size in $sizes) { New-LogoFrame $size }
$writer = [IO.BinaryWriter]::new([IO.File]::Create($iconPath))
try {
    $writer.Write([uint16]0)
    $writer.Write([uint16]1)
    $writer.Write([uint16]$sizes.Length)
    $offset=6+16*$sizes.Length
    for ($i=0; $i -lt $sizes.Length; $i++) {
        $writer.Write([byte]($sizes[$i]%256))
        $writer.Write([byte]($sizes[$i]%256))
        $writer.Write([uint16]0)
        $writer.Write([uint16]1)
        $writer.Write([uint16]32)
        $writer.Write([uint32]$frames[$i].Length)
        $writer.Write([uint32]$offset)
        $offset+=$frames[$i].Length
    }
    foreach ($data in $frames) { $writer.Write([byte[]]$data) }
} finally { $writer.Dispose() }
$target = Join-Path (Split-Path -Parent $PSScriptRoot) 'RIFTGUARD.exe'
& $compiler /nologo /t:winexe /platform:anycpu /optimize+ /warnaserror+ "/win32icon:$iconPath" "/out:$target" /r:System.Windows.Forms.dll (Join-Path $PSScriptRoot 'Launcher.cs')
if ($LASTEXITCODE) { throw "Launcher compilation returned $LASTEXITCODE" }
Get-Item -LiteralPath $target
