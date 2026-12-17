import { ArrowLeft, ArrowRight, RotateCw, Trash2, Undo2 } from 'lucide-react'
import { ThumbnailItem } from '../types'

export interface PageState {
  page: number
  rotate: number
  removed: boolean
  selected: boolean
  dataUrl: string
}

interface PageOrganizerProps {
  mode: 'organize' | 'select'
  pages: PageState[]
  loading: boolean
  onChange: (next: PageState[]) => void
}

export function initPagesFromThumbnails(thumbs: ThumbnailItem[]): PageState[] {
  return thumbs.map((t) => ({
    page: t.page,
    rotate: 0,
    removed: false,
    selected: false,
    dataUrl: t.dataUrl,
  }))
}

export function PageOrganizer({ mode, pages, loading, onChange }: PageOrganizerProps) {
  if (loading) {
    return (
      <div className="alert-box info" style={{ marginTop: 14 }}>
        Gerando miniaturas das páginas para visualização...
      </div>
    )
  }

  if (pages.length === 0) return null

  const toggleSelect = (idx: number) => {
    if (mode !== 'select') return
    const copy = [...pages]
    copy[idx] = { ...copy[idx], selected: !copy[idx].selected }
    onChange(copy)
  }

  const rotatePage = (idx: number) => {
    const copy = [...pages]
    copy[idx] = { ...copy[idx], rotate: (copy[idx].rotate + 90) % 360 }
    onChange(copy)
  }

  const toggleRemove = (idx: number) => {
    const copy = [...pages]
    copy[idx] = { ...copy[idx], removed: !copy[idx].removed }
    onChange(copy)
  }

  const movePage = (idx: number, delta: -1 | 1) => {
    const target = idx + delta
    if (target < 0 || target >= pages.length) return
    const copy = [...pages]
    const [item] = copy.splice(idx, 1)
    copy.splice(target, 0, item)
    onChange(copy)
  }

  return (
    <div style={{ marginTop: 14 }}>
      <div style={{ fontSize: 13, color: 'var(--ink-muted)', marginBottom: 6 }}>
        {mode === 'organize'
          ? 'Use as setas para reordenar, gire em 90° ou exclua páginas indesejadas.'
          : 'Clique nas miniaturas para marcar ou desmarcar as páginas desejadas.'}
      </div>

      <div className="thumb-grid">
        {pages.map((p, idx) => (
          <div
            key={`${p.page}-${idx}`}
            className={`thumb-card ${p.selected ? 'selected' : ''} ${p.removed ? 'removed' : ''}`}
          >
            <div className="thumb-img-wrap" onClick={() => toggleSelect(idx)}>
              <img
                src={p.dataUrl}
                alt={`Página ${p.page}`}
                style={{ transform: `rotate(${p.rotate}deg)` }}
              />
            </div>

            <div className="thumb-controls">
              <span className="thumb-page-num">Pág. {p.page}</span>
              {mode === 'organize' ? (
                <div style={{ display: 'flex', gap: 3 }}>
                  <button
                    type="button"
                    className="icon-btn"
                    style={{ width: 25, height: 25 }}
                    onClick={() => movePage(idx, -1)}
                    disabled={idx === 0}
                    title="Mover para esquerda"
                  >
                    <ArrowLeft size={13} />
                  </button>
                  <button
                    type="button"
                    className="icon-btn"
                    style={{ width: 25, height: 25 }}
                    onClick={() => movePage(idx, 1)}
                    disabled={idx === pages.length - 1}
                    title="Mover para direita"
                  >
                    <ArrowRight size={13} />
                  </button>
                  <button
                    type="button"
                    className="icon-btn"
                    style={{ width: 25, height: 25 }}
                    onClick={() => rotatePage(idx)}
                    title="Girar 90°"
                  >
                    <RotateCw size={13} />
                  </button>
                  <button
                    type="button"
                    className="icon-btn"
                    style={{ width: 25, height: 25 }}
                    onClick={() => toggleRemove(idx)}
                    title={p.removed ? 'Restaurar página' : 'Excluir página'}
                  >
                    {p.removed ? <Undo2 size={13} /> : <Trash2 size={13} />}
                  </button>
                </div>
              ) : (
                <input
                  type="checkbox"
                  checked={p.selected}
                  onChange={() => toggleSelect(idx)}
                  aria-label={`Selecionar página ${p.page}`}
                />
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
