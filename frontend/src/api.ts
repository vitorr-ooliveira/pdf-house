import { BrandingConfig, HealthResponse, JobStatus, ThumbnailItem } from './types'

async function parseError(res: Response): Promise<string> {
  try {
    const data = await res.json()
    if (data?.detail) return String(data.detail)
  } catch {
    // ignore
  }
  return `Erro HTTP ${res.status} ao comunicar com o servidor.`
}

export async function fetchConfig(): Promise<BrandingConfig> {
  const res = await fetch('/api/config')
  if (!res.ok) throw new Error(await parseError(res))
  return res.json()
}

export async function fetchHealth(refresh = false): Promise<HealthResponse> {
  const res = await fetch(`/api/health${refresh ? '?refresh=true' : ''}`)
  if (!res.ok) throw new Error(await parseError(res))
  return res.json()
}

export async function fetchThumbnails(
  file: File
): Promise<{ pageCount: number; thumbnails: ThumbnailItem[] }> {
  const fd = new FormData()
  fd.append('file', file)
  const res = await fetch('/api/tools/thumbnails', { method: 'POST', body: fd })
  if (!res.ok) throw new Error(await parseError(res))
  return res.json()
}

export async function submitToolJob(endpoint: string, formData: FormData): Promise<string> {
  const res = await fetch(`/api/tools/${endpoint}`, {
    method: 'POST',
    body: formData,
  })
  if (!res.ok) throw new Error(await parseError(res))
  const data = await res.json()
  return data.jobId as string
}

export async function fetchJobStatus(jobId: string): Promise<JobStatus> {
  const res = await fetch(`/api/jobs/${jobId}`)
  if (!res.ok) throw new Error(await parseError(res))
  return res.json()
}
