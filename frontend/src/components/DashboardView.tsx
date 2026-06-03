import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { getDashboard } from '../api/dashboard'
import {
  buildChartData,
  chartColor,
  formatChartAxis,
  formatChartValue,
  type ChartDatum,
} from '../lib/dashboard'
import { DashboardVerificationSection } from './DashboardVerificationSection'
import { RefinementHistorySection } from './RefinementHistorySection'
import { FIELD_LABELS } from '../lib/compare'
import type { DashboardResponse, FinancialFieldKey } from '../types/api'

type ChartType = 'bar' | 'pie'

const METRIC_KEYS = Object.keys(FIELD_LABELS) as FinancialFieldKey[]

interface DashboardViewProps {
  refreshKey?: number
}

export function DashboardView({ refreshKey = 0 }: DashboardViewProps) {
  const [data, setData] = useState<DashboardResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [metric, setMetric] = useState<FinancialFieldKey>('best_segment_revenue')
  const [chartType, setChartType] = useState<ChartType>('bar')
  const [selectedYear, setSelectedYear] = useState<number | null>(null)

  const load = useCallback(async (year?: number) => {
    setLoading(true)
    setError(null)
    try {
      const res = await getDashboard(year)
      setData(res)
      setSelectedYear(res.fiscal_year)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard')
      setData(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  const chartData = useMemo(() => {
    if (!data) return []
    return buildChartData(data.companies, metric)
  }, [data, metric])

  const pieData = useMemo(
    () => chartData.filter((row): row is ChartDatum & { value: number } => row.hasValue),
    [chartData],
  )
  const missingMetricCount = chartData.filter((row) => !row.hasValue).length
  const pieTotal = pieData.reduce((sum, row) => sum + row.value, 0)

  const onYearChange = (year: number) => {
    setSelectedYear(year)
    void load(year)
  }

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <div>
          <h2>Portfolio dashboard</h2>
          <p className="dashboard-subtitle">
            Compare extracted metrics across uploaded companies for one fiscal year.
          </p>
        </div>
      </header>

      {error && <p className="banner banner--error">{error}</p>}

      <div className="dashboard-controls">
        <label className="field dashboard-field">
          <span>Fiscal year</span>
          <select
            value={selectedYear ?? ''}
            disabled={loading || !data?.available_years.length}
            onChange={(e) => onYearChange(Number(e.target.value))}
          >
            {!data?.available_years.length && <option value="">—</option>}
            {data?.available_years.map((y) => (
              <option key={y} value={y}>
                FY {y}
              </option>
            ))}
          </select>
        </label>

        <label className="field dashboard-field">
          <span>Metric</span>
          <select
            value={metric}
            disabled={loading}
            onChange={(e) => setMetric(e.target.value as FinancialFieldKey)}
          >
            {METRIC_KEYS.map((key) => (
              <option key={key} value={key}>
                {FIELD_LABELS[key]}
              </option>
            ))}
          </select>
        </label>

        <div className="dashboard-chart-toggle">
          <span className="dashboard-toggle-label">Chart</span>
          <div className="segmented">
            <button
              type="button"
              className={chartType === 'bar' ? 'segmented--active' : ''}
              onClick={() => setChartType('bar')}
            >
              Bar
            </button>
            <button
              type="button"
              className={chartType === 'pie' ? 'segmented--active' : ''}
              onClick={() => setChartType('pie')}
            >
              Pie
            </button>
          </div>
        </div>
      </div>

      {loading && <p className="banner">Loading dashboard…</p>}

      {!loading && data && data.companies.length === 0 && (
        <div className="dashboard-empty">
          <p>No completed extractions yet. Upload 10-K filings and wait for extraction to finish.</p>
        </div>
      )}

      {!loading && data && data.companies.length > 0 && (
        <>
          {missingMetricCount > 0 && chartType === 'bar' && (
            <p className="dashboard-hint">
              {missingMetricCount} compan{missingMetricCount === 1 ? 'y' : 'ies'} with no{' '}
              {FIELD_LABELS[metric].toLowerCase()} for FY {selectedYear} (shown without a bar).
            </p>
          )}
          {missingMetricCount > 0 && chartType === 'pie' && (
            <p className="dashboard-hint">
              Pie chart includes {pieData.length} of {chartData.length} companies — others are
              missing {FIELD_LABELS[metric].toLowerCase()} for FY {selectedYear}.
            </p>
          )}
          <div className="dashboard-chart">
            <ResponsiveContainer width="100%" height={360}>
              {chartType === 'bar' ? (
                <BarChart data={chartData} margin={{ top: 8, right: 16, left: 8, bottom: 64 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis
                    dataKey="name"
                    tick={{ fill: 'var(--muted)', fontSize: 11 }}
                    angle={-35}
                    textAnchor="end"
                    height={72}
                    interval={0}
                  />
                  <YAxis
                    tick={{ fill: 'var(--muted)', fontSize: 11 }}
                    tickFormatter={(v: number) => formatChartAxis(metric, v)}
                  />
                  <Tooltip
                    contentStyle={{
                      background: 'var(--surface-2)',
                      border: '1px solid var(--border)',
                      borderRadius: 8,
                    }}
                    labelStyle={{ color: 'var(--text)' }}
                    formatter={(value, _name, item) => {
                      const row = item.payload as ChartDatum
                      if (!row.hasValue) return ['No data', FIELD_LABELS[metric]]
                      const n = typeof value === 'number' ? value : Number(value)
                      return [formatChartValue(metric, n), FIELD_LABELS[metric]]
                    }}
                    labelFormatter={(label, payload) => {
                      const row = payload?.[0]?.payload as ChartDatum | undefined
                      return row?.ticker ? `${label} (${row.ticker})` : String(label)
                    }}
                  />
                  <Bar dataKey="value" name={FIELD_LABELS[metric]} radius={[4, 4, 0, 0]}>
                    {chartData.map((row, i) => (
                      <Cell
                        key={row.filingId}
                        fill={row.hasValue ? chartColor(i) : 'var(--muted)'}
                      />
                    ))}
                  </Bar>
                </BarChart>
              ) : (
                <PieChart>
                  <Pie
                    data={pieData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={120}
                    label={({ name, percent }) =>
                      `${name} (${((percent ?? 0) * 100).toFixed(0)}%)`
                    }
                    labelLine={{ stroke: 'var(--muted)' }}
                  >
                    {pieData.map((row, i) => (
                      <Cell key={row.filingId} fill={chartColor(i)} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      background: 'var(--surface-2)',
                      border: '1px solid var(--border)',
                      borderRadius: 8,
                    }}
                    formatter={(value) => {
                      const n = typeof value === 'number' ? value : Number(value)
                      const pct = pieTotal ? (n / pieTotal) * 100 : 0
                      return [
                        `${formatChartValue(metric, n)} (${pct.toFixed(1)}%)`,
                        FIELD_LABELS[metric],
                      ]
                    }}
                  />
                  <Legend />
                </PieChart>
              )}
            </ResponsiveContainer>
          </div>
          <p className="dashboard-footnote">
            {data.companies.length} compan{data.companies.length === 1 ? 'y' : 'ies'} · FY{' '}
            {selectedYear ?? '—'} ·{' '}
            {FIELD_LABELS[metric]}
            {metric === 'latest_debt_maturity' ? ' (year)' : ' (absolute USD)'}
          </p>
        </>
      )}

      {!loading && data?.verification && data.companies.length > 0 && (
        <DashboardVerificationSection
          verification={data.verification}
          fiscalYear={selectedYear ?? data.fiscal_year ?? 0}
        />
      )}

      <RefinementHistorySection refreshKey={refreshKey} />
    </div>
  )
}
