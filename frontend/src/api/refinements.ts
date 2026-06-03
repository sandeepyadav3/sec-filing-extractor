import type { RefinementRunListResponse } from '../types/api'

const base = import.meta.env.VITE_API_BASE ?? ''

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    const detail = (body as { detail?: string }).detail
    throw new Error(detail ?? res.statusText)
  }
  return res.json() as Promise<T>
}

export async function listRefinements(): Promise<RefinementRunListResponse> {
  const res = await fetch(`${base}/api/refinements`)
  return handleResponse<RefinementRunListResponse>(res)
}
