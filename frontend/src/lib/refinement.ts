import type { RefinementRun } from '../types/api'
import { formatPercent } from './dashboard'

export interface RefinementTrendPoint {
  runIndex: number
  label: string
  description: string
  createdAt: string
  accuracy: number | null
  avgFieldsFound: number | null
  delta: number | null
  reextractLabel: string
}

export function fiscalYearsFromRuns(runs: RefinementRun[]): number[] {
  const years = new Set<number>()
  for (const run of runs) {
    for (const snap of run.year_snapshots) {
      years.add(snap.fiscal_year)
    }
  }
  return [...years].sort((a, b) => b - a)
}

export function buildRefinementTrendData(
  runs: RefinementRun[],
  fiscalYear: number,
): RefinementTrendPoint[] {
  const chronological = [...runs].reverse()
  let prevAccuracy: number | null = null
  const points: RefinementTrendPoint[] = []

  chronological.forEach((run, index) => {
    const snap = run.year_snapshots.find((s) => s.fiscal_year === fiscalYear)
    if (!snap) return
    const accuracy = snap.portfolio_accuracy_percent
    const delta =
      accuracy != null && prevAccuracy != null ? accuracy - prevAccuracy : null
    if (accuracy != null) prevAccuracy = accuracy

    const date = new Date(run.created_at)
    const label = date.toLocaleDateString(undefined, {
      month: 'short',
      day: 'numeric',
    })
    points.push({
      runIndex: index + 1,
      label,
      description: run.description,
      createdAt: run.created_at,
      accuracy,
      avgFieldsFound: snap.avg_fields_found_percent,
      delta,
      reextractLabel: `${run.reextract.succeeded}/${run.reextract.total} ok`,
    })
  })
  return points
}

export function formatDelta(delta: number | null): string {
  if (delta === null) return '—'
  const sign = delta > 0 ? '+' : ''
  return `${sign}${delta} pp`
}

export function formatAccuracyCell(accuracy: number | null): string {
  if (accuracy === null) return '—'
  return formatPercent(accuracy)
}
