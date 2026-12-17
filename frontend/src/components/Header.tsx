import { FileStack } from 'lucide-react'
import { BrandingConfig, HealthResponse } from '../types'

interface HeaderProps {
  config: BrandingConfig
  health: HealthResponse | null
  onGoHome: () => void
  onOpenHealth: () => void
}

export function Header({ config, health, onGoHome, onOpenHealth }: HeaderProps) {
  const isOk = health?.status === 'ok'

  return (
    <header className="topbar">
      <div className="topbar-inner">
        <button type="button" className="brand-btn" onClick={onGoHome}>
          {config.logoUrl ? (
            <img src={config.logoUrl} alt={config.appName} className="brand-logo" />
          ) : (
            <span className="brand-mark">
              <FileStack size={20} />
            </span>
          )}
          <span>
            <span className="brand-title">{config.appName}</span>
            <span className="brand-sub">{config.subtitle}</span>
          </span>
        </button>

        <div className="topbar-actions">
          <button
            type="button"
            className="status-pill"
            onClick={onOpenHealth}
            title="Diagnóstico dos motores do servidor (TI)"
          >
            <span className={`status-dot ${isOk ? 'ok' : 'degraded'}`} />
            <span>Status do Servidor</span>
          </button>
        </div>
      </div>
    </header>
  )
}
