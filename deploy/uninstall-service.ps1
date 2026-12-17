$ErrorActionPreference = "Stop"
$ServiceExe = Join-Path $PSScriptRoot "DocFlowService.exe"

if (-not (Test-Path $ServiceExe)) {
    Write-Error "DocFlowService.exe nao encontrado em $PSScriptRoot."
    exit 1
}

& $ServiceExe stop
& $ServiceExe uninstall
Write-Host "Servico DocFlowInterno removido." -ForegroundColor Yellow
