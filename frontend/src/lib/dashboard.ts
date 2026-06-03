import type {
  DashboardCompanyRow,
  DashboardVerificationRow,
  FinancialFieldKey,
} from '../types/api'

export interface ChartDatum {
  name: string
  value: number | null
  hasValue: boolean
  ticker: string | null
  filingId: string
}

const CHART_COLORS = [
  '#3d9cf5',
  '#3ecf8e',
  '#e8b84a',
  '#f07178',
  '#a78bfa',
  '#2dd4bf',
  '#fb923c',
  '#94a3b8',
]

export function chartColor(index: number): string {
  return CHART_COLORS[index % CHART_COLORS.length]
}

export function buildChartData(
  companies: DashboardCompanyRow[],
  metric: FinancialFieldKey,
): ChartDatum[] {
  return companies.map((c) => {
    const value = c[metric]
    return {
      name: c.company_name,
      value,
      hasValue: value != null,
      ticker: c.ticker,
      filingId: c.filing_id,
    }
  })
}

export function formatCompactUsd(value: number): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(value)
}

export function formatFullUsd(value: number): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(value)
}

export function isYearMetric(metric: FinancialFieldKey): boolean {
  return metric === 'latest_debt_maturity'
}

export function formatChartValue(metric: FinancialFieldKey, value: number): string {
  if (isYearMetric(metric)) return String(Math.round(value))
  return formatFullUsd(value)
}

export function formatChartAxis(metric: FinancialFieldKey, value: number): string {
  if (isYearMetric(metric)) return String(Math.round(value))
  return formatCompactUsd(value)
}

export interface VerificationChartDatum {
  name: string
  fieldsFound: number
  accuracy: number | null
  fieldsFoundCount: number
  matched: number | null
  compared: number | null
  filingId: string
}

export function formatPercent(value: number): string {
  return `${value}%`
}

export function buildVerificationChartData(
  rows: DashboardVerificationRow[],
): VerificationChartDatum[] {
  return rows.map((r) => ({
    name: r.company_name,
    fieldsFound: r.fields_found_percent,
    accuracy: r.accuracy_percent,
    fieldsFoundCount: r.fields_found,
    matched: r.matched,
    compared: r.compared,
    filingId: r.filing_id,
  }))
}
