param(
    [string]$WinSWPath = "C:\tools\WinSW-x64.exe"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"

if (-not (Test-Path $WinSWPath)) {
    Write-Error "WinSW nao encontrado em '$WinSWPath'. Baixe WinSW-x64.exe (https://github.com/winsw/winsw/releases) e informe o caminho via -WinSWPath."
    exit 1
}

$ServiceExe = Join-Path $PSScriptRoot "DocFlowService.exe"
$ServiceXml = Join-Path $PSScriptRoot "DocFlowService.xml"

Copy-Item $WinSWPath $ServiceExe -Force
$template = Get-Content (Join-Path $PSScriptRoot "winsw-conversor.xml.template") -Raw
$xml = $template.Replace("{{BACKEND_DIR}}", $Backend)
Set-Content -Path $ServiceXml -Value $xml -Encoding UTF8

& $ServiceExe install
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $ServiceExe start
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Servico DocFlowInterno instalado e iniciado na porta 8080!" -ForegroundColor Green
