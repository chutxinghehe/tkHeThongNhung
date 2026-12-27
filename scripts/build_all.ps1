param([string]$ToolsRoot='D:\ChutXinh\vvd\2025.2',[string]$Compiler='C:\msys64\ucrt64\bin\gcc.exe',[switch]$RecreateHardware)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$python=Join-Path $ToolsRoot 'tps\win64\python-3.13.0\python.exe'
Push-Location $root
try{
 New-Item -ItemType Directory -Force results,deliverables | Out-Null
 & powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_sim.ps1 -ToolsRoot $ToolsRoot
 if($LASTEXITCODE -ne 0){throw 'Simulation failed'}
 & powershell -NoProfile -ExecutionPolicy Bypass -File scripts/test_software.ps1 -Compiler $Compiler
 if($LASTEXITCODE -ne 0){throw 'Host tests failed'}
 if($RecreateHardware -or -not(Test-Path vivado/minmax_system/minmax_system.xpr)){$source='scripts/create_and_build.tcl'}
 else{$source='scripts/build_hardware.tcl'}
 # Preserve the latest BD validation marker when only resuming an existing build.
 $hwlog=if($source -eq 'scripts/build_hardware.tcl'){'results/hardware_resume.log'}else{'results/hardware.log'}
 & "$ToolsRoot\Vivado\bin\vivado.bat" -mode batch -source $source -log $hwlog -journal results/hardware_build.jou
 if($LASTEXITCODE -ne 0){throw 'Hardware build failed'}
 if($source -eq 'scripts/build_hardware.tcl'){
  Get-Content -LiteralPath $hwlog | Add-Content -LiteralPath results/hardware.log
 }
 & $python scripts/run_logged.py results/vitis_build.log "$ToolsRoot\Vitis\bin\vitis.bat" -s scripts/build_vitis.py
 if($LASTEXITCODE -ne 0){throw 'Vitis failed'}
 & powershell -NoProfile -ExecutionPolicy Bypass -File scripts/merge_elf.ps1 -ToolsRoot $ToolsRoot
 if($LASTEXITCODE -ne 0){throw 'ELF merge failed'}
 & powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build_report.ps1 -ToolsRoot $ToolsRoot
 if($LASTEXITCODE -ne 0){throw 'Report failed'}
 & $python scripts/finalize.py
 if($LASTEXITCODE -ne 0){throw 'Final audit failed'}
}finally{Pop-Location}
