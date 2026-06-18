$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $root
$python = Join-Path $repo ".venv\Scripts\python.exe"

Write-Host "== python stats + assignment tests =="
& $python -m pytest (Join-Path $root "tests") -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "== java assignment parity =="
$java = Join-Path $root "java"
$out = Join-Path $java "out"
javac -d $out (Join-Path $java "src\main\java\com\helios\experimentation\Assignment.java") (Join-Path $java "src\main\java\com\helios\experimentation\ParityCheck.java")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
java -cp $out com.helios.experimentation.ParityCheck
exit $LASTEXITCODE
