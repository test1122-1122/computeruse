$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8='1'
if (!(Test-Path .venv\Scripts\python.exe)) {
    python -m venv .venv
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
$python = '.venv\Scripts\python.exe'
if (!(Test-Path .venv\Scripts\uvicorn.exe) -or !(Test-Path .venv\Lib\site-packages\av)) {
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
if (!(Test-Path dist\index.html)) {
    npm.cmd ci
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    npm.cmd run build
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
& $python app.py @args
exit $LASTEXITCODE
