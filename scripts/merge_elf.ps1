param([string]$ToolsRoot='D:\ChutXinh\vvd\2025.2')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
[xml]$map=Get-Content -LiteralPath "$root\deliverables\minmax_system.mmi" -Raw
$processors=@($map.SelectNodes('//Processor'))
if($processors.Count -ne 1){throw 'Expected one processor in MMI'}
$processorPath=$processors[0].GetAttribute('InstPath')
& "$ToolsRoot\tps\win64\python-3.13.0\python.exe" "$PSScriptRoot\run_logged.py" "$root\results\updatemem.log" "$ToolsRoot\Vivado\bin\updatemem.bat" -force -meminfo "$root\deliverables\minmax_system.mmi" -data "$root\deliverables\minmax_demo.elf" -bit "$root\deliverables\minmax_system.bit" -proc $processorPath -out "$root\deliverables\minmax_demo.bit"
if($LASTEXITCODE -ne 0){throw 'UpdateMEM failed'}
