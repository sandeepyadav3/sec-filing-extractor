import { useMemo } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { buildVerificationChartData, chartColor, formatPercent } from '../lib/dashboard'
import { FIELD_LABELS } from '../lib/compare'
import type { DashboardVerification } from '../types/api'

interface Props {
  verification: DashboardVerification
  fiscalYear: number
}

const METRIC_COUNT = Object.keys(FIELD_LABELS).length

export function DashboardVerificationSection({ verification, fiscalYear }: Props) {
  const { summary, companies } = verification
  const chartData = useMemo(() => buildVerificationChartData(companies), [companies])

  if (companies.length === 0) return null

  return (
    <section className="dashboard-verification" aria-labelledby="verification-heading">
      <header className="dashboard-verification-header">
        <h3 id="verification-heading">Verification &amp; coverage</h3>
        <p className="dashboard-subtitle">
          Fields found shows how many of the {METRIC_COUNT} metrics the LLM extracted for FY{' '}
          {fiscalYear}.
          Accuracy compares extractions to saved actuals for the same fiscal year.
        </p>
      </header>

      <div className="dashboard-stat-cards">
        <div className="dashboard-stat-card">
          <span className="dashboard-stat-label">Avg fields found</span>
          <span className="dashboard-stat-value">
            {summary.avg_fields_found_percent != null
              ? formatPercent(summary.avg_fields_found_percent)
              : '—'}
          </span>
        </div>
        <div className="dashboard-stat-card">
          <span className="dashboard-stat-label">Portfolio accuracy</span>
          <span className="dashboard-stat-value">
            {summary.portfolio_accuracy_percent != null
              ? formatPercent(summary.portfolio_accuracy_percent)
              : '—'}
          </span>
          {summary.companies_with_actuals === 0 && (
            <span className="dashboard-stat-hint">Save actuals on filings to measure</span>
          )}
        </div>
        <div className="dashboard-stat-card">
          <span className="dashboard-stat-label">Verified companies</span>
          <span className="dashboard-stat-value">
            {summary.companies_with_actuals} of {summary.companies}
          </span>
        </div>
      </div>

      {summary.companies_with_actuals_other_year > 0 && (
        <p className="dashboard-hint">
          {summary.companies_with_actuals_other_year} compan
          {summary.companies_with_actuals_other_year === 1 ? 'y has' : 'ies have'} actuals saved
          for a different fiscal year.
        </p>
      )}

      <div className="dashboard-chart">
        <ResponsiveContainer width="100%" height={360}>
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
              domain={[0, 100]}
              tick={{ fill: 'var(--muted)', fontSize: 11 }}
              tickFormatter={(v: number) => `${v}%`}
            />
            <Tooltip
              contentStyle={{
                background: 'var(--surface-2)',
                border: '1px solid var(--border)',
                borderRadius: 8,
              }}
              labelStyle={{ color: 'var(--text)' }}
              formatter={(value, name, item) => {
                const n = typeof value === 'number' ? value : Number(value)
                const row = item.payload as (typeof chartData)[0]
                if (name === 'Fields found') {
                  return [
                    `${row.fieldsFoundCount}/${METRIC_COUNT} fields (${formatPercent(n)})`,
                    name,
                  ]
                }
                if (name === 'Accuracy' && row.compared != null && row.matched != null) {
                  return [
                    `${row.matched}/${row.compared} fields match (${formatPercent(n)})`,
                    name,
                  ]
                }
                return [formatPercent(n), String(name)]
              }}
            />
            <Legend />
            <Bar
              dataKey="fieldsFound"
              name="Fields found"
              fill={chartColor(0)}
              radius={[4, 4, 0, 0]}
            />
            <Bar
              dataKey="accuracy"
              name="Accuracy"
              fill={chartColor(1)}
              radius={[4, 4, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <p className="dashboard-footnote">
        {companies.length} compan{companies.length === 1 ? 'y' : 'ies'} · FY {fiscalYear} ·
        accuracy bars appear only when actuals are saved for this year
      </p>
    </section>
  )
}
