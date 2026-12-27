param([string]$ToolsRoot='D:\ChutXinh\vvd\2025.2')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$python=Join-Path $ToolsRoot 'tps\win64\python-3.13.0\python.exe'
$fontCache=(Join-Path $root 'results/font-cache').Replace('\','/')
New-Item -ItemType Directory -Force $fontCache | Out-Null
$fontConfig=Join-Path $PSScriptRoot 'tools/fonts.conf'
[IO.File]::WriteAllText($fontConfig,"<?xml version='1.0'?><fontconfig><dir>C:/Windows/Fonts</dir><cachedir>$fontCache</cachedir></fontconfig>",[Text.UTF8Encoding]::new($false))
$env:FONTCONFIG_FILE=$fontConfig.Replace('\','/')
& $python "$PSScriptRoot\collect_results.py"
if($LASTEXITCODE -ne 0){throw 'Evidence collection failed'}
& $python "$PSScriptRoot\make_figures.py"
if($LASTEXITCODE -ne 0){throw 'Figure generation failed'}
Push-Location "$root\report"
try {
 & $python "$PSScriptRoot\run_logged.py" "$root\results\report_build.log" "$PSScriptRoot\tools\tectonic.exe" --keep-logs --keep-intermediates main.tex
 if($LASTEXITCODE -ne 0){throw 'LaTeX build failed'}
 Copy-Item -LiteralPath main.pdf -Destination "$root\deliverables\Bao_cao_minmax.pdf" -Force
}finally{Pop-Location}
