import type { DashboardResponse } from '../types/api'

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
  return res.json() as Promise<T>
}

export async function getDashboard(fiscalYear?: number): Promise<DashboardResponse> {
  const params = fiscalYear != null ? `?fiscal_year=${fiscalYear}` : ''
  const res = await fetch(`${base}/api/dashboard${params}`)
  return handleResponse<DashboardResponse>(res)
}
