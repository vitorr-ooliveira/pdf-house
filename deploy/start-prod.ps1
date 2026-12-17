param(
    [string]$BindHost = "0.0.0.0",
    [int]$Port = 8080
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Error "Ambiente virtual nao encontrado. Execute deploy\build-all.ps1 primeiro."
    exit 1
}

Push-Location $Backend
& $VenvPython -m uvicorn app.main:app --host $BindHost --port $Port --workers 1
$code = $LASTEXITCODE
Pop-Location
exit $code
