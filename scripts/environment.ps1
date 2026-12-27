param([string]$ToolsRoot='D:\ChutXinh\vvd\2025.2')
$root=Split-Path $PSScriptRoot -Parent
& "$ToolsRoot\Vivado\bin\vivado.bat" -version
Get-Content -LiteralPath "$ToolsRoot\Vitis\data\version.bat"
& "$ToolsRoot\tps\win64\python-3.13.0\python.exe" --version
& "$PSScriptRoot\tools\tectonic.exe" --version
& 'C:\msys64\ucrt64\bin\gcc.exe' --version
Get-ComputerInfo -Property WindowsProductName,OsVersion,CsTotalPhysicalMemory
