export interface BrandingConfig {
  appName: string
  subtitle: string
  primaryColor: string
  logoUrl: string
  maxUploadMb: number
  ttlMinutes: number
}

export interface EngineInfo {
  name: string
  available: boolean
  path: string | null
  version: string | null
  details: Record<string, unknown>
  installHint: string
}

export interface HealthResponse {
  status: 'ok' | 'degraded'
  pythonVersion: string
  engines: {
    ghostscript: EngineInfo
    tesseract: EngineInfo
    libreoffice: EngineInfo
    verapdf?: EngineInfo
  }
}

export type ToolCategory =
  | 'organizar'
  | 'seguranca'
  | 'converter'
  | 'ocr_arquivamento'
  | 'editar'

export type ToolId =
  | 'merge'
  | 'split'
  | 'organize'
  | 'compress'
  | 'unlock'
  | 'protect'
  | 'images-to-pdf'
  | 'pdf-to-images'
  | 'office-to-pdf'
  | 'pdf-to-word'
  | 'pdf-to-excel'
  | 'ocr'
  | 'pdfa'
  | 'watermark'
  | 'page-numbers'
  | 'sign-visual'

export interface ToolDefinition {
  id: ToolId
  title: string
  description: string
  category: ToolCategory
  accept: string
  multiple: boolean
  requiredEngine?: 'ghostscript' | 'tesseract' | 'libreoffice'
  badgeColor: string
}

export interface ThumbnailItem {
  page: number
  width: number
  height: number
  dataUrl: string
}

export interface JobStatus {
  id: string
  tool: string
  status: 'queued' | 'running' | 'completed' | 'failed'
  progress: number
  message: string
  outputFilename: string | null
  downloadUrl: string | null
  error: string | null
  suggestedTool?: ToolId | null
}
