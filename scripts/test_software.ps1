param([string]$Compiler='C:\msys64\ucrt64\bin\gcc.exe')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$env:PATH=(Split-Path $Compiler -Parent)+';'+$env:PATH
Push-Location $root
try{
 & $Compiler -std=c11 -Wall -Wextra -Werror -DMINMAX_HOST_TEST -I vitis/src tb/test_software.c vitis/src/minmax.c vitis/src/parse.c -o results/test_software.exe
 if($LASTEXITCODE -ne 0){throw 'C host compile failed'}
 & .\results\test_software.exe | Tee-Object results/software_tests.log
 if($LASTEXITCODE -ne 0){throw 'Host C test failed'}
}finally{Pop-Location}
