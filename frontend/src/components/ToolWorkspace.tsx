import { AlertTriangle, ArrowLeft, Play } from 'lucide-react'
import { useEffect, useState } from 'react'
import { fetchThumbnails, submitToolJob } from '../api'
import { BrandingConfig, HealthResponse, ToolDefinition, ToolId } from '../types'
import { Dropzone } from './Dropzone'
import { JobProgress } from './JobProgress'
import { PageOrganizer, PageState, initPagesFromThumbnails } from './PageOrganizer'
import { SignaturePlacer } from './SignaturePlacer'
import { ToolIcon } from './ToolIcon'

interface ToolWorkspaceProps {
  tool: ToolDefinition
  config: BrandingConfig
  health: HealthResponse | null
  onBack: () => void
  onSelectToolById: (id: ToolId) => void
}

export function ToolWorkspace({
  tool,
  config,
  health,
  onBack,
  onSelectToolById,
}: ToolWorkspaceProps) {
  const [files, setFiles] = useState<File[]>([])
  const [sigFiles, setSigFiles] = useState<File[]>([])
  const [jobId, setJobId] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Visual organizer / split thumbnails
  const [pages, setPages] = useState<PageState[]>([])
  const [loadingThumbs, setLoadingThumbs] = useState(false)

  // Tool-specific options
  const [splitMode, setSplitMode] = useState<'extract' | 'split_all' | 'split_ranges'>('extract')
  const [ranges, setRanges] = useState('')
  const [compressLevel, setCompressLevel] = useState('medium')
  const [unlockPassword, setUnlockPassword] = useState('')
  const [userPassword, setUserPassword] = useState('')
  const [ownerPassword, setOwnerPassword] = useState('')
  const [allowPrint, setAllowPrint] = useState(true)
  const [allowCopy, setAllowCopy] = useState(false)
  const [imgFmt, setImgFmt] = useState('png')
  const [imgDpi, setImgDpi] = useState(150)
  const [ocrLang, setOcrLang] = useState('por+eng')
  const [pdfaLevel, setPdfaLevel] = useState('2b')
  const [wmText, setWmText] = useState('CONFIDENCIAL')
  const [wmOpacity, setWmOpacity] = useState(0.25)
  const [wmAngle, setWmAngle] = useState(45)
  const [wmSize, setWmSize] = useState(52)
  const [wmColor, setWmColor] = useState('#64748B')
  const [numPos, setNumPos] = useState('bottom-right')
  const [numStart, setNumStart] = useState(1)
  const [numFmt, setNumFmt] = useState('{n} / {total}')
  const [numSize, setNumSize] = useState(10)
  const [sigPageMode, setSigPageMode] = useState('last')
  const [sigPageNum, setSigPageNum] = useState(1)
  const [sigXPct, setSigXPct] = useState(65)
  const [sigYPct, setSigYPct] = useState(80)
  const [sigWidthPct, setSigWidthPct] = useState(25)

  const needsThumbs =
    tool.id === 'organize' || tool.id === 'split' || tool.id === 'sign-visual'

  useEffect(() => {
    if (!needsThumbs || files.length === 0) {
      setPages([])
      return
    }
    let active = true
    setLoadingThumbs(true)
    setError(null)
    fetchThumbnails(files[0])
      .then((res) => {
        if (active) setPages(initPagesFromThumbnails(res.thumbnails))
      })
      .catch((err) => {
        if (active) {
          setPages([])
          setError(err instanceof Error ? err.message : 'Erro ao carregar miniaturas.')
        }
      })
      .finally(() => {
        if (active) setLoadingThumbs(false)
      })
    return () => {
      active = false
    }
  }, [needsThumbs, files])

  // Sincroniza páginas clicadas no modo split -> extract
  useEffect(() => {
    if (tool.id === 'split' && splitMode === 'extract' && pages.length > 0) {
      const selectedNums = pages.filter((p) => p.selected).map((p) => p.page)
      if (selectedNums.length > 0) {
        setRanges(selectedNums.join(', '))
      }
    }
  }, [pages, tool.id, splitMode])

  const missingEngine =
    tool.requiredEngine && health && !health.engines[tool.requiredEngine]?.available

  const handleSubmit = async () => {
    setError(null)
    if (files.length === 0) {
      setError('Selecione ao menos um arquivo antes de continuar.')
      return
    }

    const fd = new FormData()
    if (tool.multiple) {
      files.forEach((f) => fd.append('files', f))
    } else {
      fd.append('file', files[0])
    }

    if (tool.id === 'split') {
      fd.append('mode', splitMode)
      fd.append('ranges', ranges)
    } else if (tool.id === 'organize') {
      const spec = pages
        .filter((p) => !p.removed)
        .map((p) => ({ page: p.page, rotate: p.rotate }))
      fd.append('pages_json', JSON.stringify(spec))
    } else if (tool.id === 'compress') {
      fd.append('level', compressLevel)
    } else if (tool.id === 'unlock') {
      fd.append('password', unlockPassword)
    } else if (tool.id === 'protect') {
      fd.append('user_password', userPassword)
      fd.append('owner_password', ownerPassword)
      fd.append('allow_print', String(allowPrint))
      fd.append('allow_copy', String(allowCopy))
    } else if (tool.id === 'pdf-to-images') {
      fd.append('fmt', imgFmt)
      fd.append('dpi', String(imgDpi))
    } else if (tool.id === 'ocr') {
      fd.append('lang', ocrLang)
    } else if (tool.id === 'pdfa') {
      fd.append('level', pdfaLevel)
    } else if (tool.id === 'watermark') {
      fd.append('text', wmText)
      fd.append('opacity', String(wmOpacity))
      fd.append('angle', String(wmAngle))
      fd.append('font_size', String(wmSize))
      fd.append('color_hex', wmColor)
    } else if (tool.id === 'page-numbers') {
      fd.append('position', numPos)
      fd.append('start_number', String(numStart))
      fd.append('fmt_template', numFmt)
      fd.append('font_size', String(numSize))
    } else if (tool.id === 'sign-visual') {
      if (sigFiles.length === 0) {
        setError('Envie também a imagem da assinatura ou carimbo (PNG/JPG).')
        return
      }
      fd.append('signature', sigFiles[0])
      fd.append('page_mode', sigPageMode)
      fd.append('page_number', String(sigPageNum))
      fd.append('x_pct', String(sigXPct))
      fd.append('y_pct', String(sigYPct))
      fd.append('width_pct', String(sigWidthPct))
    }

    setSubmitting(true)
    try {
      const id = await submitToolJob(tool.id, fd)
      setJobId(id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao enviar arquivo.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleReset = () => {
    setFiles([])
    setSigFiles([])
    setPages([])
    setJobId(null)
    setError(null)
  }

  return (
    <div className="workspace-wrap">
      <button type="button" className="back-btn" onClick={onBack}>
        <ArrowLeft size={16} /> Voltar para todas as ferramentas
      </button>

      <div className="workspace-card">
        <div className="workspace-header">
          <span className="tool-icon-box" style={{ backgroundColor: tool.badgeColor }}>
            <ToolIcon id={tool.id} size={22} />
          </span>
          <div>
            <h2>{tool.title}</h2>
            <p>{tool.description}</p>
          </div>
        </div>

        {missingEngine && (
          <div className="alert-box warning" style={{ marginBottom: 16 }}>
            <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
            <div>
              Este recurso depende de um motor externo ({tool.requiredEngine}) que ainda não foi
              detectado no servidor. Clique em <strong>Status do Servidor</strong> no topo para ver
              como instalar.
            </div>
          </div>
        )}

        {jobId ? (
          <JobProgress jobId={jobId} onReset={handleReset} onNavigateTool={onSelectToolById} />
        ) : (
          <>
            <Dropzone
              accept={tool.accept}
              multiple={tool.multiple}
              files={files}
              maxUploadMb={config.maxUploadMb}
              onChange={setFiles}
            />

            {tool.id === 'sign-visual' && (
              <div style={{ marginTop: 16 }}>
                <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
                  Imagem da assinatura / rubrica / carimbo (PNG com fundo transparente ou JPG)
                </label>
                <Dropzone
                  accept=".png,.jpg,.jpeg,.webp,image/*"
                  multiple={false}
                  files={sigFiles}
                  maxUploadMb={20}
                  label="Clique ou arraste a imagem da assinatura aqui"
                  onChange={setSigFiles}
                />
              </div>
            )}

            {tool.id === 'organize' && files.length > 0 && (
              <PageOrganizer
                mode="organize"
                pages={pages}
                loading={loadingThumbs}
                onChange={setPages}
              />
            )}

            {tool.id === 'split' && files.length > 0 && splitMode === 'extract' && (
              <PageOrganizer
                mode="select"
                pages={pages}
                loading={loadingThumbs}
                onChange={setPages}
              />
            )}

            {/* Options panels */}
            <div className="options-panel">
              {tool.id === 'split' && (
                <div className="form-grid">
                  <div className="field">
                    <label>Modo de divisão</label>
                    <select
                      value={splitMode}
                      onChange={(e) => setSplitMode(e.target.value as typeof splitMode)}
                    >
                      <option value="extract">Extrair páginas selecionadas em um PDF</option>
                      <option value="split_all">Separar todas as páginas (1 PDF por página em ZIP)</option>
                      <option value="split_ranges">Separar por intervalos (1 PDF por intervalo em ZIP)</option>
                    </select>
                  </div>
                  {splitMode !== 'split_all' && (
                    <div className="field">
                      <label>Páginas / Intervalos</label>
                      <input
                        type="text"
                        placeholder="Ex: 1-3, 5, 8-10"
                        value={ranges}
                        onChange={(e) => setRanges(e.target.value)}
                      />
                    </div>
                  )}
                </div>
              )}

              {tool.id === 'compress' && (
                <div className="field" style={{ maxWidth: 340 }}>
                  <label>Nível de compressão</label>
                  <select value={compressLevel} onChange={(e) => setCompressLevel(e.target.value)}>
                    <option value="low">Baixa (alta qualidade, ideal para impressão)</option>
                    <option value="medium">Média (equilíbrio recomendado)</option>
                    <option value="high">Alta (menor tamanho para e-mail)</option>
                  </select>
                </div>
              )}

              {tool.id === 'unlock' && (
                <div className="field" style={{ maxWidth: 360 }}>
                  <label>Senha do PDF (se houver senha de abertura)</label>
                  <input
                    type="password"
                    placeholder="Deixe vazio se tiver apenas restrição de edição"
                    value={unlockPassword}
                    onChange={(e) => setUnlockPassword(e.target.value)}
                  />
                </div>
              )}

              {tool.id === 'protect' && (
                <>
                  <div className="form-grid">
                    <div className="field">
                      <label>Senha para abrir o PDF</label>
                      <input
                        type="password"
                        placeholder="Ex: senha para visualizar"
                        value={userPassword}
                        onChange={(e) => setUserPassword(e.target.value)}
                      />
                    </div>
                    <div className="field">
                      <label>Senha de permissões (opcional)</label>
                      <input
                        type="password"
                        placeholder="Impede alterar restrições"
                        value={ownerPassword}
                        onChange={(e) => setOwnerPassword(e.target.value)}
                      />
                    </div>
                  </div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 18 }}>
                    <label className="checkbox-row">
                      <input
                        type="checkbox"
                        checked={allowPrint}
                        onChange={(e) => setAllowPrint(e.target.checked)}
                      />
                      Permitir impressão
                    </label>
                    <label className="checkbox-row">
                      <input
                        type="checkbox"
                        checked={allowCopy}
                        onChange={(e) => setAllowCopy(e.target.checked)}
                      />
                      Permitir copiar texto e imagens
                    </label>
                  </div>
                </>
              )}

              {tool.id === 'pdf-to-images' && (
                <div className="form-grid">
                  <div className="field">
                    <label>Formato da imagem</label>
                    <select value={imgFmt} onChange={(e) => setImgFmt(e.target.value)}>
                      <option value="png">PNG (melhor nitidez para documentos)</option>
                      <option value="jpg">JPG (arquivos menores)</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>Resolução (DPI)</label>
                    <select value={imgDpi} onChange={(e) => setImgDpi(Number(e.target.value))}>
                      <option value={100}>100 DPI (leve)</option>
                      <option value="150">150 DPI (padrão recomendado)</option>
                      <option value={250}>250 DPI (alta definição)</option>
                    </select>
                  </div>
                </div>
              )}

              {tool.id === 'ocr' && (
                <div className="field" style={{ maxWidth: 340 }}>
                  <label>Idioma principal do documento</label>
                  <select value={ocrLang} onChange={(e) => setOcrLang(e.target.value)}>
                    <option value="por+eng">Português + Inglês (Recomendado)</option>
                    <option value="por">Somente Português</option>
                    <option value="eng">Somente Inglês</option>
                  </select>
                </div>
              )}

              {tool.id === 'pdfa' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  <div className="field" style={{ maxWidth: 420 }}>
                    <label>Norma de arquivamento (ISO 19005)</label>
                    <select value={pdfaLevel} onChange={(e) => setPdfaLevel(e.target.value)}>
                      <option value="2b">PDF/A-2b (Recomendado — preserva transparências)</option>
                      <option value="1b">PDF/A-1b (Compatibilidade clássica com sistemas legados)</option>
                      <option value="3b">PDF/A-3b (Arquivamento moderno com suporte a anexos)</option>
                    </select>
                  </div>
                  <div className="alert-box info">
                    A conversão incorpora o perfil de cor sRGB ICC e grava metadados XMP compatíveis
                    com validadores corporativos e governamentais (SEI / PJe).
                  </div>
                </div>
              )}

              {tool.id === 'watermark' && (
                <div className="form-grid">
                  <div className="field">
                    <label>Texto da marca d&apos;água</label>
                    <input
                      type="text"
                      value={wmText}
                      onChange={(e) => setWmText(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label>Opacidade ({Math.round(wmOpacity * 100)}%)</label>
                    <input
                      type="number"
                      min={0.1}
                      max={1}
                      step={0.05}
                      value={wmOpacity}
                      onChange={(e) => setWmOpacity(Number(e.target.value))}
                    />
                  </div>
                  <div className="field">
                    <label>Ângulo (graus)</label>
                    <input
                      type="number"
                      value={wmAngle}
                      onChange={(e) => setWmAngle(Number(e.target.value))}
                    />
                  </div>
                  <div className="field">
                    <label>Tamanho da fonte</label>
                    <input
                      type="number"
                      min={12}
                      max={120}
                      value={wmSize}
                      onChange={(e) => setWmSize(Number(e.target.value))}
                    />
                  </div>
                  <div className="field">
                    <label>Cor do texto</label>
                    <input
                      type="color"
                      value={wmColor}
                      onChange={(e) => setWmColor(e.target.value)}
                      style={{ height: 38, padding: 2 }}
                    />
                  </div>
                </div>
              )}

              {tool.id === 'page-numbers' && (
                <div className="form-grid">
                  <div className="field">
                    <label>Posição</label>
                    <select value={numPos} onChange={(e) => setNumPos(e.target.value)}>
                      <option value="bottom-right">Rodapé direito</option>
                      <option value="bottom-center">Rodapé central</option>
                      <option value="bottom-left">Rodapé esquerdo</option>
                      <option value="top-right">Topo direito</option>
                      <option value="top-center">Topo central</option>
                      <option value="top-left">Topo esquerdo</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>Formato ({'{n}'} e {'{total}'})</label>
                    <input
                      type="text"
                      value={numFmt}
                      onChange={(e) => setNumFmt(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label>Número inicial</label>
                    <input
                      type="number"
                      min={1}
                      value={numStart}
                      onChange={(e) => setNumStart(Number(e.target.value))}
                    />
                  </div>
                  <div className="field">
                    <label>Tamanho da fonte</label>
                    <input
                      type="number"
                      min={7}
                      max={28}
                      value={numSize}
                      onChange={(e) => setNumSize(Number(e.target.value))}
                    />
                  </div>
                </div>
              )}

              {tool.id === 'sign-visual' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  <div className="form-grid">
                    <div className="field">
                      <label>Aplicar em</label>
                      <select value={sigPageMode} onChange={(e) => setSigPageMode(e.target.value)}>
                        <option value="last">Última página</option>
                        <option value="first">Primeira página</option>
                        <option value="all">Todas as páginas</option>
                        <option value="specific">Página específica</option>
                      </select>
                    </div>
                    {sigPageMode === 'specific' && (
                      <div className="field">
                        <label>Número da página</label>
                        <input
                          type="number"
                          min={1}
                          value={sigPageNum}
                          onChange={(e) => setSigPageNum(Number(e.target.value))}
                        />
                      </div>
                    )}
                  </div>

                  {files.length > 0 && (
                    <SignaturePlacer
                      thumbnails={pages.map((p) => ({
                        page: p.page,
                        width: 0,
                        height: 0,
                        dataUrl: p.dataUrl,
                      }))}
                      loading={loadingThumbs}
                      pageMode={sigPageMode}
                      pageNumber={sigPageNum}
                      sigFile={sigFiles[0] || null}
                      xPct={sigXPct}
                      yPct={sigYPct}
                      widthPct={sigWidthPct}
                      onChangePosition={(x, y) => {
                        setSigXPct(x)
                        setSigYPct(y)
                      }}
                      onChangeWidth={setSigWidthPct}
                    />
                  )}
                </div>
              )}

              {error && <div className="alert-box error">{error}</div>}

              <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 6 }}>
                <button
                  type="button"
                  className="btn-primary"
                  onClick={handleSubmit}
                  disabled={submitting || files.length === 0 || Boolean(missingEngine)}
                >
                  <Play size={16} />
                  {submitting ? 'Enviando...' : `Executar ${tool.title}`}
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}
