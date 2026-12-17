# DocFlow Interno — Central Corporativa de Documentos

Aplicação web interna (Intranet / PWA) desenvolvida para manipulação de documentos **100% na rede da empresa**, evitando o envio de arquivos sensíveis para serviços externos e poupando memória/CPU das estações mais antigas.

## Arquitetura

- **Backend:** Python + FastAPI + Uvicorn (porta única `8080`).
- **Frontend:** React + TypeScript + Vite (compilado em `backend/static_dist` e servido pelo próprio FastAPI).
- **Privacidade (LGPD):**
  - Nenhum arquivo é enviado para fora da rede.
  - Arquivos temporários são gravados com nomes neutros e **apagados imediatamente após o download** (além de varredura automática por TTL a cada 15 minutos).
  - Logs registram apenas metadados técnicos (nunca nomes de arquivos ou senhas).

## Ferramentas Disponíveis

- **Organizar:** Juntar PDFs, Dividir/Extrair Páginas, Organizar Páginas (miniaturas visuais com girar/excluir/reordenar), Comprimir PDF.
- **Segurança:** Remover Senha, Proteger com Senha (AES-256).
- **Converter:** Imagens → PDF, PDF → Imagens (ZIP), Office (DOCX/XLSX/PPTX) → PDF, PDF → Word (`.docx`), PDF → Excel (`.xlsx`).
- **OCR e Arquivamento:** OCR para PDF Pesquisável (Português/Inglês), Converter para PDF/A (1b / 2b).
- **Editar:** Marca d'Água, Numerar Páginas, Assinatura Visual / Carimbo.

---

## Personalização da Empresa

Edite `config/branding.json` sem precisar recompilar o sistema:

```json
{
  "appName": "DocFlow Interno",
  "subtitle": "Central de documentos da empresa — 100% na rede interna",
  "primaryColor": "#1E4ED8",
  "logoUrl": "",
  "maxUploadMb": 100,
  "ttlMinutes": 15
}
```

---

## Pré-requisitos no Windows Server (Motores Opcionais)

As operações nativas de PDF, imagens, senhas, edição e PDF → Word/Excel funcionam imediatamente apenas com Python. Para habilitar os motores pesados no Windows Server, instale:

1. **Ghostscript 64-bit** (`gswin64c.exe`) — habilita **PDF/A** e compressão avançada.
2. **Tesseract OCR** (`tesseract.exe`) — habilita **OCR** (marque o pacote de idioma **Portuguese (`por`)** durante a instalação).
3. **LibreOffice para Windows** (`soffice.exe`) — habilita **Office → PDF**.
4. **veraPDF CLI (Opcional)** (`verapdf.bat`) — quando instalado, executa validação formal ISO 19005 após gerar arquivos PDF/A.

A aplicação detecta esses programas automaticamente no `PATH` e nas pastas padrão de `C:\Program Files`. Você pode conferir o status em tempo real clicando em **Status do Servidor** no topo da página (ou em `/api/health`).

---

## Build e Execução no Windows Server

### 1. Compilar o projeto
```powershell
.\deploy\build-all.ps1
```

### 2. Testar execução direta (porta 8080)
```powershell
.\deploy\start-prod.ps1
```
Acesse no navegador: `http://localhost:8080` (ou `http://<IP-DO-SERVIDOR>:8080` nas estações da empresa).

### 3. Instalar como Serviço do Windows (WinSW)
Baixe o `WinSW-x64.exe` e execute como Administrador:
```powershell
.\deploy\install-service.ps1 -WinSWPath "C:\tools\WinSW-x64.exe"
```

Para remover o serviço:
```powershell
.\deploy\uninstall-service.ps1
```

---

## Publicando sem porta `:8080` via XAMPP (`pdf.tecal.com.br`)

Se o servidor já possui **XAMPP (Apache)** rodando na porta 80/443, você pode usá-lo como proxy reverso para que os colaboradores acessem apenas **`http://pdf.tecal.com.br`** (sem precisar digitar `:8080`).

1. **Configurar o proxy reverso no Apache do XAMPP (como Administrador):**
```powershell
.\deploy\xampp\configure-xampp-proxy.ps1 -ServerName "pdf.tecal.com.br" -XamppPath "C:\xampp"
```
Esse script habilita `mod_proxy`, `mod_proxy_http` e `mod_headers`, cria o VirtualHost em `C:\xampp\apache\conf\extra\docflow-vhost.conf` (com `ProxyTimeout 300` e `LimitRequestBody` acima de 100 MB) e valida a sintaxe do Apache (`httpd.exe -t`).
2. **Reinicie o Apache** no painel de controle do XAMPP.
3. **DNS Interno:** no servidor DNS da empresa, aponte `pdf.tecal.com.br` (registro A ou CNAME) para o IP deste servidor.
4. *(Recomendado)* **HTTPS para PWA:** descomente o bloco `<VirtualHost *:443>` em `docflow-vhost.conf` apontando para o certificado interno para habilitar a instalação como aplicativo (PWA) no Edge/Chrome.
5. *(Opcional)* Ao rodar exclusivamente atrás do XAMPP, inicie o backend apenas em localhost:
```powershell
.\deploy\start-prod.ps1 -BindHost 127.0.0.1
```

---

## Distribuição de Atalho via GPO (Active Directory)

Para facilitar a adoção nas estações dos colaboradores:
- Crie um atalho de URL apontando para `http://pdf.tecal.com.br` (ou `https://pdf.tecal.com.br`) na Área de Trabalho via **Group Policy Management → User Configuration → Preferences → Windows Settings → Shortcuts**.

## Rotina de Atualização

```powershell
git pull
.\deploy\build-all.ps1
Restart-Service DocFlowInterno
```

---

## Desenvolvimento Local

Terminal 1 (Backend):
```powershell
cd backend
$env:VITE_DEV="true"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Terminal 2 (Frontend):
```powershell
cd frontend
npm run dev
```
