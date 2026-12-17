import { ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import { CATEGORY_LABELS, TOOLS } from '../tools'
import { HealthResponse, ToolCategory, ToolDefinition } from '../types'
import { ToolIcon } from './ToolIcon'

interface ToolGridProps {
  health: HealthResponse | null
  onSelectTool: (tool: ToolDefinition) => void
}

const CATEGORIES: Array<'all' | ToolCategory> = [
  'all',
  'organizar',
  'seguranca',
  'converter',
  'ocr_arquivamento',
  'editar',
]

export function ToolGrid({ health, onSelectTool }: ToolGridProps) {
  const [category, setCategory] = useState<'all' | ToolCategory>('all')

  const filtered =
    category === 'all' ? TOOLS : TOOLS.filter((t) => t.category === category)

  return (
    <div>
      <div className="hero-bar">
        <div>
          <h1>Manipulação de documentos sem sair da empresa</h1>
          <p>
            Escolha uma ferramenta abaixo. Todo o processamento ocorre no servidor interno com
            remoção automática após o download.
          </p>
        </div>
        <div className="privacy-badge">
          <ShieldCheck size={16} />
          <span>100% Intranet • Arquivos Efêmeros</span>
        </div>
      </div>

      <div className="filter-row" role="tablist" aria-label="Categorias de ferramentas">
        {CATEGORIES.map((cat) => (
          <button
            key={cat}
            type="button"
            role="tab"
            aria-selected={category === cat}
            className={`filter-pill ${category === cat ? 'active' : ''}`}
            onClick={() => setCategory(cat)}
          >
            {CATEGORY_LABELS[cat]}
          </button>
        ))}
      </div>

      <div className="tool-grid">
        {filtered.map((tool) => {
          const missingEngine =
            tool.requiredEngine && health && !health.engines[tool.requiredEngine]?.available
          return (
            <button
              key={tool.id}
              type="button"
              className="tool-card"
              onClick={() => onSelectTool(tool)}
            >
              <div className="tool-card-top">
                <span className="tool-icon-box" style={{ backgroundColor: tool.badgeColor }}>
                  <ToolIcon id={tool.id} size={20} />
                </span>
                {missingEngine && (
                  <span className="engine-warn-tag">Requer motor no servidor</span>
                )}
              </div>
              <div>
                <h3>{tool.title}</h3>
                <p>{tool.description}</p>
              </div>
            </button>
          )
        })}
      </div>
    </div>
  )
}
