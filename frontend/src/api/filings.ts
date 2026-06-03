import type {
  ActualFinancialsInput,
  FilingDetail,
  FilingListItem,
  ReextractAllRequest,
  ReextractAllResponse,
} from '../types/api'

const base = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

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
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

export async function listFilings(): Promise<FilingListItem[]> {
  const res = await fetch(`${base}/api/filings`)
  return handleResponse<FilingListItem[]>(res)
}

export async function getFiling(id: string): Promise<FilingDetail> {
  const res = await fetch(`${base}/api/filings/${id}`)
  return handleResponse<FilingDetail>(res)
}

export async function uploadFiling(
  file: File,
  companyName: string,
  ticker?: string,
): Promise<FilingDetail> {
  const form = new FormData()
  form.append('file', file)
  form.append('company_name', companyName)
  if (ticker?.trim()) form.append('ticker', ticker.trim())

  const res = await fetch(`${base}/api/filings`, {
    method: 'POST',
    body: form,
  })
  return handleResponse<FilingDetail>(res)
}

export async function reExtractFiling(id: string): Promise<FilingDetail> {
  const res = await fetch(`${base}/api/filings/${id}/re-extract`, {
    method: 'POST',
  })
  return handleResponse<FilingDetail>(res)
}

export async function reExtractAllFilings(
  payload: ReextractAllRequest,
): Promise<ReextractAllResponse> {
  const res = await fetch(`${base}/api/filings/re-extract-all`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  return handleResponse<ReextractAllResponse>(res)
}

export async function saveActuals(
  id: string,
  payload: ActualFinancialsInput,
): Promise<FilingDetail> {
  const res = await fetch(`${base}/api/filings/${id}/actuals`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  return handleResponse<FilingDetail>(res)
}

export async function deleteFiling(id: string): Promise<void> {
  const res = await fetch(`${base}/api/filings/${id}`, { method: 'DELETE' })
  return handleResponse<void>(res)
}
