import { CheckCircle2, AlertTriangle, X } from 'lucide-react'
import { HealthResponse } from '../types'

interface HealthModalProps {
  health: HealthResponse | null
  onClose: () => void
  onRefresh: () => void
}

export function HealthModal({ health, onClose, onRefresh }: HealthModalProps) {
  const engines = health ? Object.values(health.engines) : []

  const labelMap: Record<string, string> = {
    ghostscript: 'Ghostscript (Compressão avançada e PDF/A)',
    tesseract: 'Tesseract OCR (PDF pesquisável)',
    libreoffice: 'LibreOffice (Word / Excel / PowerPoint → PDF)',
    verapdf: 'veraPDF (Opcional — Validação formal ISO 19005 PDF/A)',
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-box" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>Status dos Motores do Servidor</h3>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Fechar">
            <X size={18} />
          </button>
        </div>

        {!health ? (
          <p>Carregando diagnóstico...</p>
        ) : (
          <>
            <p style={{ fontSize: 13.5, color: 'var(--ink-muted)', marginTop: 0 }}>
              Python no servidor: <strong>{health.pythonVersion}</strong>. Operações essenciais de PDF
              (juntar, dividir, organizar, senha, imagens, marca d&apos;água, numeração e PDF → Word/Excel)
              funcionam nativamente sem dependências externas.
            </p>

            {engines.map((eng) => {
              const langs = Array.isArray(eng.details?.languages)
                ? (eng.details.languages as string[]).join(', ')
                : null
              const hasIccFlag = typeof eng.details?.srgbIccAvailable === 'boolean'
              return (
                <div key={eng.name} className="engine-item">
                  <div className="engine-item-top">
                    <span>{labelMap[eng.name] || eng.name}</span>
                    {eng.available ? (
                      <span
                        style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: 5,
                          color: 'var(--success)',
                        }}
                      >
                        <CheckCircle2 size={16} /> Disponível
                      </span>
                    ) : (
                      <span
                        style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: 5,
                          color: 'var(--warning)',
                        }}
                      >
                        <AlertTriangle size={16} /> Não instalado
                      </span>
                    )}
                  </div>
                  <div className="engine-meta">
                    {eng.available ? (
                      <>
                        <div>Caminho: {eng.path}</div>
                        {eng.version && <div>Versão: {eng.version}</div>}
                        {langs && <div>Idiomas OCR detectados: {langs}</div>}
                      </>
                    ) : (
                      <div>{eng.installHint}</div>
                    )}
                    {hasIccFlag && (
                      <div>
                        Perfil ICC sRGB:{' '}
                        {eng.details.srgbIccAvailable ? 'Disponível' : 'Ausente'}
                      </div>
                    )}
                  </div>
                </div>
              )
            })}
          </>
        )}

        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 16 }}>
          <button type="button" className="btn-secondary" onClick={onRefresh}>
            Atualizar verificação
          </button>
          <button type="button" className="btn-primary" onClick={onClose}>
            Fechar
          </button>
        </div>
      </div>
    </div>
  )
}
