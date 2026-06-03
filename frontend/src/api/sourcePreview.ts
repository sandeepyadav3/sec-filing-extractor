import type { FinancialFieldKey } from '../types/api'

const base = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

export interface SourcePreviewLine {
  text: string
  is_primary: boolean
}

export interface SourcePreviewResponse {
  lines: SourcePreviewLine[]
  image_available: boolean
  quote: string | null
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = (await res.json()) as { detail?: string }
      if (body.detail) detail = body.detail
    } catch {
      /* ignore */
    }
    throw new Error(detail)
  }
  return res.json() as Promise<T>
}

export function sourcePreviewImageUrl(
  filingId: string,
  fiscalYear: number,
  field: FinancialFieldKey,
): string {
  const params = new URLSearchParams({
    fiscal_year: String(fiscalYear),
    field,
  })
  return `${base}/api/filings/${filingId}/source-preview/image?${params}`
}

export async function fetchSourcePreview(
  filingId: string,
  fiscalYear: number,
  field: FinancialFieldKey,
): Promise<SourcePreviewResponse> {
  const params = new URLSearchParams({
    fiscal_year: String(fiscalYear),
    field,
  })
  const res = await fetch(`${base}/api/filings/${filingId}/source-preview?${params}`)
  return handleResponse<SourcePreviewResponse>(res)
}
