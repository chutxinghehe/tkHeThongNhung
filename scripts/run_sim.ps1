param([string]$ToolsRoot='D:\ChutXinh\vvd\2025.2')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$python=Join-Path $ToolsRoot 'tps\win64\python-3.13.0\python.exe'
& $python (Join-Path $PSScriptRoot 'generate_vectors.py')
if($LASTEXITCODE -ne 0){throw 'Vector generation failed'}
foreach($name in @('core','axi')) {
 $out=Join-Path $root "results\sim_$name"
 New-Item -ItemType Directory -Force -Path $out | Out-Null
 Push-Location $out
 try {
  & "$ToolsRoot\Vivado\bin\xvlog.bat" --sv "$root\rtl\minmax_core.v" "$root\rtl\minmax_ip.v" "$root\tb\tb_$name.sv" 2>&1 | Tee-Object compile.log
  if($LASTEXITCODE -ne 0){throw "Compile failed: $name"}
  & "$ToolsRoot\Vivado\bin\xelab.bat" "tb_$name" -s "sim_$name" -debug all 2>&1 | Tee-Object elaborate.log
  if($LASTEXITCODE -ne 0){throw "Elaboration failed: $name"}
  $waveScript=(Join-Path $PSScriptRoot 'wave.tcl').Replace('\','/')
  & "$ToolsRoot\Vivado\bin\xsim.bat" "sim_$name" -tclbatch $waveScript -wdb simulation.wdb 2>&1 | Tee-Object simulation.log
  if($LASTEXITCODE -ne 0){throw "Simulation failed: $name"}
  if(-not(Select-String -Path simulation.log -Pattern "$($name.ToUpper())_PASS" -Quiet)){throw "PASS marker missing: $name"}
 } finally {Pop-Location}
}
