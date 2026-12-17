import { AlertCircle, CheckCircle2, Download, Loader2, RotateCcw, ScanText } from 'lucide-react'
import { useEffect, useState } from 'react'
import { fetchJobStatus } from '../api'
import { JobStatus, ToolId } from '../types'

interface JobProgressProps {
  jobId: string
  onReset: () => void
  onNavigateTool?: (toolId: ToolId) => void
}

export function JobProgress({ jobId, onReset, onNavigateTool }: JobProgressProps) {
  const [job, setJob] = useState<JobStatus | null>(null)
  const [downloaded, setDownloaded] = useState(false)

  useEffect(() => {
    let active = true
    let timer: number | undefined

    const poll = async () => {
      try {
        const data = await fetchJobStatus(jobId)
        if (!active) return
        setJob(data)
        if (data.status === 'queued' || data.status === 'running') {
          timer = window.setTimeout(poll, 700)
        }
      } catch (err) {
        if (!active) return
        setJob({
          id: jobId,
          tool: '',
          status: 'failed',
          progress: 100,
          message: 'Erro ao consultar status.',
          outputFilename: null,
          downloadUrl: null,
          error: err instanceof Error ? err.message : 'Erro desconhecido',
        })
      }
    }

    poll()
    return () => {
      active = false
      if (timer) window.clearTimeout(timer)
    }
  }, [jobId])

  const status = job?.status ?? 'queued'

  return (
    <div className="progress-card">
      {status === 'completed' ? (
        <CheckCircle2 size={46} color="var(--success)" />
      ) : status === 'failed' ? (
        <AlertCircle size={46} color="var(--danger)" />
      ) : (
        <Loader2 size={42} color="var(--accent)" className="spin-icon" />
      )}

      <div style={{ fontWeight: 700, fontSize: 18 }}>
        {status === 'completed'
          ? 'Documento processado com sucesso!'
          : status === 'failed'
            ? 'Não foi possível concluir a operação'
            : job?.message || 'Processando documento...'}
      </div>

      {status !== 'failed' && (
        <div className="progress-bar-track">
          <div className="progress-bar-fill" style={{ width: `${job?.progress ?? 10}%` }} />
        </div>
      )}

      {status === 'completed' && job?.message && job.message !== 'Documento pronto para download!' && (
        <div className="alert-box warning" style={{ maxWidth: 520, textAlign: 'left' }}>
          {job.message}
        </div>
      )}

      {status === 'failed' && job?.error && (
        <div className="alert-box error" style={{ maxWidth: 520, textAlign: 'left' }}>
          {job.error}
        </div>
      )}

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, justifyContent: 'center', marginTop: 6 }}>
        {status === 'completed' && job?.downloadUrl && !downloaded && (
          <a
            href={job.downloadUrl}
            download={job.outputFilename || undefined}
            className="btn-primary"
            onClick={() => setDownloaded(true)}
          >
            <Download size={18} />
            Baixar {job.outputFilename || 'arquivo'}
          </a>
        )}

        {downloaded && (
          <div className="alert-box info">
            Download iniciado! O arquivo temporário foi removido do servidor.
          </div>
        )}

        {status === 'completed' && job?.suggestedTool === 'ocr' && onNavigateTool && (
          <button
            type="button"
            className="btn-secondary"
            onClick={() => onNavigateTool('ocr')}
          >
            <ScanText size={16} />
            Abrir no OCR (PDF Pesquisável)
          </button>
        )}

        {(status === 'completed' || status === 'failed') && (
          <button type="button" className="btn-secondary" onClick={onReset}>
            <RotateCcw size={16} />
            Processar outro arquivo
          </button>
        )}
      </div>

      {status === 'completed' && !downloaded && (
        <p className="privacy-note">
          Privacidade LGPD: o documento fica armazenado apenas temporariamente e será apagado do
          servidor assim que você concluir o download.
        </p>
      )}
    </div>
  )
}
