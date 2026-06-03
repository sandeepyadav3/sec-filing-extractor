import type {
  ActualFinancials,
  FinancialFieldKey,
  Financials,
  FiscalPeriod,
  MetricValue,
  Scale,
} from '../types/api'
import { scaledValue } from './format'

const SCALE_MULTIPLIER: Record<Scale, number> = {
  ones: 1,
  thousands: 1_000,
  millions: 1_000_000,
  billions: 1_000_000_000,
}

export const FIELD_LABELS: Record<FinancialFieldKey, string> = {
  latest_debt_maturity: 'Latest debt maturity',
  best_segment_revenue: 'Best segment revenue',
  non_us_total_assets: 'Non-US total assets',
}

const YEAR_FIELDS = new Set<FinancialFieldKey>(['latest_debt_maturity'])

export type MatchStatus = 'match' | 'mismatch' | 'missing'

export function actualAbsolute(
  key: FinancialFieldKey,
  value: number | null,
  scale: Scale,
): number | null {
  if (value === null) return null
  if (YEAR_FIELDS.has(key)) return value
  return value * SCALE_MULTIPLIER[scale]
}

export function valuesMatch(
  key: FinancialFieldKey,
  extracted: MetricValue,
  actualValue: number | null,
  actualScale: Scale,
  tolerance = 0.001,
): MatchStatus {
  if (extracted.value === null || actualValue === null) return 'missing'

  if (extracted.unit === 'YEAR') {
    return Math.round(extracted.value) === Math.round(actualValue)
      ? 'match'
      : 'mismatch'
  }

  const ext = scaledValue(extracted)
  const act = actualAbsolute(key, actualValue, actualScale)
  if (ext === null || act === null) return 'missing'
  if (ext === act) return 'match'
  const denom = Math.max(Math.abs(ext), Math.abs(act), 1)
  return Math.abs(ext - act) / denom <= tolerance ? 'match' : 'mismatch'
}

export interface FieldComparison {
  key: FinancialFieldKey
  label: string
  unit: 'USD' | 'YEAR'
  extracted: number | null
  actual: number | null
  status: MatchStatus
}

export function findPeriodForActuals(
  financials: Financials,
  fiscalYear: number,
): FiscalPeriod | undefined {
  return financials.periods.find((p) => p.fiscal_year === fiscalYear)
}

export function compareFinancials(
  financials: Financials,
  actuals: ActualFinancials,
): FieldComparison[] {
  const period = findPeriodForActuals(financials, actuals.fiscal_year)
  return (Object.keys(FIELD_LABELS) as FinancialFieldKey[]).map((key) => {
    const field = period ? period[key] : null
    const unit = field?.unit ?? (YEAR_FIELDS.has(key) ? 'YEAR' : 'USD')
    return {
      key,
      label: FIELD_LABELS[key],
      unit,
      extracted: field ? scaledValue(field) : null,
      actual: actualAbsolute(key, actuals[key], actuals.scale),
      status: field
        ? valuesMatch(key, field, actuals[key], actuals.scale)
        : 'missing',
    }
  })
}

export function accuracySummary(rows: FieldComparison[]): {
  matched: number
  compared: number
  percent: number | null
} {
  const compared = rows.filter((r) => r.status !== 'missing')
  const matched = compared.filter((r) => r.status === 'match').length
  return {
    matched,
    compared: compared.length,
    percent: compared.length ? Math.round((matched / compared.length) * 100) : null,
  }
}
