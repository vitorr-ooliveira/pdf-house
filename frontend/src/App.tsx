import { useCallback, useEffect, useState } from 'react'
import { fetchConfig, fetchHealth } from './api'
import { Header } from './components/Header'
import { HealthModal } from './components/HealthModal'
import { ToolGrid } from './components/ToolGrid'
import { ToolWorkspace } from './components/ToolWorkspace'
import { TOOLS } from './tools'
import { BrandingConfig, HealthResponse, ToolDefinition, ToolId } from './types'

const DEFAULT_CONFIG: BrandingConfig = {
  appName: 'DocFlow Interno',
  subtitle: 'Central de documentos da empresa — 100% na rede interna',
  primaryColor: '#1E4ED8',
  logoUrl: '',
  maxUploadMb: 100,
  ttlMinutes: 15,
}

export function App() {
  const [config, setConfig] = useState<BrandingConfig>(DEFAULT_CONFIG)
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [selectedTool, setSelectedTool] = useState<ToolDefinition | null>(null)
  const [showHealthModal, setShowHealthModal] = useState(false)

  const refreshHealth = useCallback((forceRefresh = false) => {
    fetchHealth(forceRefresh).then(setHealth).catch(() => {})
  }, [])

  useEffect(() => {
    fetchConfig()
      .then((cfg) => {
        setConfig(cfg)
        document.title = `${cfg.appName} — Manipulação de Documentos`
        if (cfg.primaryColor) {
          document.documentElement.style.setProperty('--accent', cfg.primaryColor)
        }
      })
      .catch(() => {})
    refreshHealth(false)
  }, [refreshHealth])

  return (
    <div className="app-shell">
      <Header
        config={config}
        health={health}
        onGoHome={() => setSelectedTool(null)}
        onOpenHealth={() => setShowHealthModal(true)}
      />

      <main className="main-content">
        {selectedTool ? (
          <ToolWorkspace
            key={selectedTool.id}
            tool={selectedTool}
            config={config}
            health={health}
            onBack={() => setSelectedTool(null)}
            onSelectToolById={(id: ToolId) => {
              const found = TOOLS.find((t) => t.id === id)
              if (found) setSelectedTool(found)
            }}
          />
        ) : (
          <ToolGrid health={health} onSelectTool={setSelectedTool} />
        )}
      </main>

      <footer className="footer">
        {config.appName} • Processamento 100% local na rede interna • Arquivos temporários removidos
        após o download (TTL máx. {config.ttlMinutes} min)
      </footer>

      {showHealthModal && (
        <HealthModal
          health={health}
          onClose={() => setShowHealthModal(false)}
          onRefresh={() => refreshHealth(true)}
        />
      )}
    </div>
  )
}

export default App
