import { MousePointerClick } from 'lucide-react'
import { useEffect, useState, type MouseEvent } from 'react'
import { ThumbnailItem } from '../types'

interface SignaturePlacerProps {
  thumbnails: ThumbnailItem[]
  loading: boolean
  pageMode: string
  pageNumber: number
  sigFile: File | null
  xPct: number
  yPct: number
  widthPct: number
  onChangePosition: (xPct: number, yPct: number) => void
  onChangeWidth: (widthPct: number) => void
}

export function SignaturePlacer({
  thumbnails,
  loading,
  pageMode,
  pageNumber,
  sigFile,
  xPct,
  yPct,
  widthPct,
  onChangePosition,
  onChangeWidth,
}: SignaturePlacerProps) {
  const [sigPreviewUrl, setSigPreviewUrl] = useState<string | null>(null)

  useEffect(() => {
    if (!sigFile) {
      setSigPreviewUrl(null)
      return
    }
    const url = URL.createObjectURL(sigFile)
    setSigPreviewUrl(url)
    return () => {
      URL.revokeObjectURL(url)
    }
  }, [sigFile])

  if (loading) {
    return (
      <div className="alert-box info" style={{ marginTop: 14 }}>
        Carregando visualização da página para posicionar a assinatura...
      </div>
    )
  }

  if (thumbnails.length === 0) return null

  let targetIdx = thumbnails.length - 1
  if (pageMode === 'first' || pageMode === 'all') {
    targetIdx = 0
  } else if (pageMode === 'specific') {
    targetIdx = Math.max(0, Math.min(thumbnails.length - 1, pageNumber - 1))
  }
  const targetThumb = thumbnails[targetIdx]

  const handlePageClick = (e: MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect()
    if (rect.width <= 0 || rect.height <= 0) return
    const clickX = ((e.clientX - rect.left) / rect.width) * 100
    const clickY = ((e.clientY - rect.top) / rect.height) * 100
    // Centraliza horizontalmente em torno do clique e mantém dentro dos limites
    const nextX = Math.max(0, Math.min(95 - widthPct, clickX - widthPct / 2))
    const nextY = Math.max(0, Math.min(92, clickY - 3))
    onChangePosition(Math.round(nextX), Math.round(nextY))
  }

  return (
    <div style={{ marginTop: 16 }}>
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: 10,
          marginBottom: 8,
        }}
      >
        <span
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 6,
            fontSize: 13,
            fontWeight: 600,
            color: 'var(--ink)',
          }}
        >
          <MousePointerClick size={15} color="var(--accent)" />
          Clique sobre a página {targetThumb.page} para posicionar a assinatura
        </span>

        <span style={{ fontSize: 12, color: 'var(--ink-muted)' }}>
          X: {xPct}% • Y: {yPct}% • Largura: {widthPct}%
        </span>
      </div>

      <div
        onClick={handlePageClick}
        title="Clique para posicionar a assinatura aqui"
        style={{
          position: 'relative',
          maxWidth: 440,
          margin: '0 auto',
          border: '1px solid var(--border-strong)',
          borderRadius: 8,
          overflow: 'hidden',
          background: '#fff',
          cursor: 'crosshair',
          boxShadow: 'var(--shadow-card)',
        }}
      >
        <img
          src={targetThumb.dataUrl}
          alt={`Pré-visualização da página ${targetThumb.page}`}
          style={{ width: '100%', display: 'block', userSelect: 'none' }}
          draggable={false}
        />

        {sigPreviewUrl ? (
          <img
            src={sigPreviewUrl}
            alt="Pré-visualização da assinatura"
            style={{
              position: 'absolute',
              left: `${xPct}%`,
              top: `${yPct}%`,
              width: `${widthPct}%`,
              pointerEvents: 'none',
              border: '1.5px dashed var(--accent)',
              background: 'rgba(255, 255, 255, 0.35)',
              borderRadius: 4,
            }}
          />
        ) : (
          <div
            style={{
              position: 'absolute',
              left: `${xPct}%`,
              top: `${yPct}%`,
              width: `${widthPct}%`,
              padding: '6px 4px',
              fontSize: 11,
              fontWeight: 700,
              textAlign: 'center',
              color: 'var(--accent)',
              border: '1.5px dashed var(--accent)',
              background: 'rgba(30, 78, 216, 0.08)',
              borderRadius: 4,
              pointerEvents: 'none',
            }}
          >
            Assinatura aqui
          </div>
        )}
      </div>

      <div
        style={{
          maxWidth: 440,
          margin: '12px auto 0',
          display: 'flex',
          alignItems: 'center',
          gap: 12,
        }}
      >
        <label style={{ fontSize: 13, fontWeight: 600, whiteSpace: 'nowrap' }}>
          Tamanho da assinatura
        </label>
        <input
          type="range"
          min={5}
          max={60}
          step={1}
          value={widthPct}
          onChange={(e) => onChangeWidth(Number(e.target.value))}
          style={{ flex: 1 }}
        />
      </div>
    </div>
  )
}
