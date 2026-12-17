param(
    [string]$ServerName = "pdf.tecal.com.br",
    [string]$XamppPath = "C:\xampp",
    [int]$BackendPort = 8080
)

$ErrorActionPreference = "Stop"

$HttpdConf = Join-Path $XamppPath "apache\conf\httpd.conf"
$HttpdExe = Join-Path $XamppPath "apache\bin\httpd.exe"
$ExtraDir = Join-Path $XamppPath "apache\conf\extra"
$VhostOut = Join-Path $ExtraDir "docflow-vhost.conf"
$TemplatePath = Join-Path $PSScriptRoot "docflow-vhost.conf.template"

if (-not (Test-Path $HttpdConf)) {
    Write-Error "httpd.conf nao encontrado em '$HttpdConf'. Informe o caminho correto via -XamppPath."
    exit 1
}

# Backup do httpd.conf antes de alterar
$BackupPath = "$HttpdConf.bak_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
Copy-Item $HttpdConf $BackupPath -Force
Write-Host "Backup criado em: $BackupPath" -ForegroundColor Cyan

$confText = Get-Content $HttpdConf -Raw

# Habilita mod_proxy, mod_proxy_http e mod_headers
$modules = @(
    "LoadModule proxy_module modules/mod_proxy.so",
    "LoadModule proxy_http_module modules/mod_proxy_http.so",
    "LoadModule headers_module modules/mod_headers.so"
)

foreach ($mod in $modules) {
    $escaped = [regex]::Escape($mod)
    if ($confText -match "(?m)^#\s*$escaped") {
        $confText = $confText -replace "(?m)^#\s*$escaped", $mod
        Write-Host "Modulo habilitado: $mod" -ForegroundColor Green
    } elseif ($confText -notmatch "(?m)^$escaped") {
        $confText += "`r`n$mod`r`n"
        Write-Host "Modulo adicionado: $mod" -ForegroundColor Green
    }
}

# Gera VirtualHost em conf/extra/docflow-vhost.conf
if (-not (Test-Path $ExtraDir)) {
    New-Item -ItemType Directory -Path $ExtraDir | Out-Null
}

$tpl = Get-Content $TemplatePath -Raw
$vhostContent = $tpl.Replace("{{SERVER_NAME}}", $ServerName).Replace("{{BACKEND_PORT}}", "$BackendPort")
Set-Content -Path $VhostOut -Value $vhostContent -Encoding UTF8
Write-Host "VirtualHost gerado em: $VhostOut" -ForegroundColor Green

$includeLine = "Include conf/extra/docflow-vhost.conf"
if ($confText -notmatch [regex]::Escape($includeLine)) {
    $confText += "`r`n# DocFlow Interno Proxy Reverso`r`n$includeLine`r`n"
}

Set-Content -Path $HttpdConf -Value $confText -Encoding UTF8

# Valida sintaxe do Apache
if (Test-Path $HttpdExe) {
    Write-Host "Validando sintaxe do Apache..." -ForegroundColor Cyan
    & $HttpdExe -t
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Erro na configuracao do Apache. Restaure o backup: $BackupPath"
        exit $LASTEXITCODE
    }
}

Write-Host ""
Write-Host "Configuracao concluida!" -ForegroundColor Green
Write-Host "Proximos passos:" -ForegroundColor Yellow
Write-Host "1. Reinicie o Apache no painel do XAMPP."
Write-Host "2. Garanta no DNS interno que '$ServerName' aponta para o IP deste servidor."
Write-Host "3. Inicie o DocFlow na porta $BackendPort (.\deploy\start-prod.ps1 -BindHost 127.0.0.1)."
Write-Host "4. Acesse http://$ServerName"
