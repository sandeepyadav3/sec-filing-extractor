import { useEffect, useMemo, useState } from 'react'
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { listRefinements } from '../api/refinements'
import { chartColor, formatPercent } from '../lib/dashboard'
import {
  buildRefinementTrendData,
  fiscalYearsFromRuns,
  formatAccuracyCell,
  formatDelta,
} from '../lib/refinement'
import type { RefinementRun } from '../types/api'

interface Props {
  refreshKey?: number
}

export function RefinementHistorySection({ refreshKey = 0 }: Props) {
  const [runs, setRuns] = useState<RefinementRun[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedYear, setSelectedYear] = useState<number | null>(null)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    void listRefinements()
      .then((res) => {
        if (!cancelled) {
          setRuns(res.runs)
          const years = fiscalYearsFromRuns(res.runs)
          setSelectedYear((prev) =>
            prev != null && years.includes(prev) ? prev : years[0] ?? null,
          )
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Failed to load refinements')
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [refreshKey])

  const availableYears = useMemo(() => fiscalYearsFromRuns(runs), [runs])
  const trendData = useMemo(() => {
    if (selectedYear == null) return []
    return buildRefinementTrendData(runs, selectedYear)
  }, [runs, selectedYear])

  const tableRows = useMemo(() => {
    if (selectedYear == null) return []
    return runs.map((run) => {
      const snap = run.year_snapshots.find((s) => s.fiscal_year === selectedYear)
      const date = new Date(run.created_at)
      return {
        id: run.id,
        date: date.toLocaleString(undefined, {
          dateStyle: 'medium',
          timeStyle: 'short',
        }),
        description: run.description,
        accuracy: snap?.portfolio_accuracy_percent ?? null,
        avgFieldsFound: snap?.avg_fields_found_percent ?? null,
        reextract: `${run.reextract.succeeded}/${run.reextract.total}`,
      }
    })
  }, [runs, selectedYear])

  const tableWithDelta = useMemo(() => {
    const chronological = [...tableRows].reverse()
    let prev: number | null = null
    return chronological
      .map((row) => {
        const delta =
          row.accuracy != null && prev != null ? row.accuracy - prev : null
        if (row.accuracy != null) prev = row.accuracy
        return { ...row, delta }
      })
      .reverse()
  }, [tableRows])

  if (loading) {
    return (
      <section className="refinement-history">
        <p className="banner">Loading refinement history…</p>
      </section>
    )
  }

  if (error) {
    return (
      <section className="refinement-history">
        <p className="banner banner--error">{error}</p>
      </section>
    )
  }

  if (runs.length === 0) {
    return (
      <section className="refinement-history" aria-labelledby="refinement-heading">
        <header className="dashboard-verification-header">
          <h3 id="refinement-heading">Refinement history</h3>
          <p className="dashboard-subtitle">
            Run Re-extract all with a description to start tracking how accuracy changes
            across prompt refinements.
          </p>
        </header>
        <div className="dashboard-empty">
          <p>No refinements recorded yet.</p>
        </div>
      </section>
    )
  }

  return (
    <section className="refinement-history" aria-labelledby="refinement-heading">
      <header className="dashboard-verification-header">
        <h3 id="refinement-heading">Refinement history</h3>
        <p className="dashboard-subtitle">
          Track portfolio accuracy and field coverage after each described Re-extract all run.
        </p>
      </header>

      {availableYears.length > 0 ? (
        <label className="field dashboard-field refinement-year-field">
          <span>Trend fiscal year</span>
          <select
            value={selectedYear ?? ''}
            onChange={(e) => setSelectedYear(Number(e.target.value))}
          >
            {availableYears.map((y) => (
              <option key={y} value={y}>
                FY {y}
              </option>
            ))}
          </select>
        </label>
      ) : (
        <p className="dashboard-hint">
          Save actuals on filings to record accuracy snapshots per fiscal year.
        </p>
      )}

      {trendData.length > 0 && selectedYear != null && (
        <div className="dashboard-chart">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={trendData} margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
              <XAxis
                dataKey="label"
                tick={{ fill: 'var(--muted)', fontSize: 11 }}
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
                  const row = item.payload as (typeof trendData)[0]
                  if (name === 'Accuracy') {
                    const delta =
                      row.delta != null ? ` (${formatDelta(row.delta)})` : ''
                    return [
                      row.accuracy != null
                        ? `${formatPercent(row.accuracy)}${delta}`
                        : '—',
                      name,
                    ]
                  }
                  if (name === 'Fields found') {
                    return [
                      row.avgFieldsFound != null
                        ? formatPercent(row.avgFieldsFound)
                        : '—',
                      name,
                    ]
                  }
                  return [String(value), String(name)]
                }}
                labelFormatter={(_label, payload) => {
                  const row = payload?.[0]?.payload as (typeof trendData)[0] | undefined
                  return row?.description ?? ''
                }}
              />
              <Legend />
              <Line
                type="monotone"
                dataKey="accuracy"
                name="Accuracy"
                stroke={chartColor(0)}
                strokeWidth={2}
                dot={{ r: 4 }}
                connectNulls
              />
              <Line
                type="monotone"
                dataKey="avgFieldsFound"
                name="Fields found"
                stroke={chartColor(1)}
                strokeWidth={2}
                dot={{ r: 4 }}
                connectNulls
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {selectedYear != null && trendData.length === 0 && availableYears.length > 0 && (
        <p className="dashboard-hint">
          No runs have accuracy data for FY {selectedYear}. Pick another year or save actuals
          for this fiscal year.
        </p>
      )}

      <div className="refinement-table-wrap">
        <table className="comparison-table refinement-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Description</th>
              <th>Accuracy (FY {selectedYear ?? '—'})</th>
              <th>Δ</th>
              <th>Avg fields found</th>
              <th>Re-extract</th>
            </tr>
          </thead>
          <tbody>
            {tableWithDelta.map((row) => (
              <tr key={row.id}>
                <td className="refinement-date">{row.date}</td>
                <td>{row.description}</td>
                <td className="mono">{formatAccuracyCell(row.accuracy)}</td>
                <td className="mono">{formatDelta(row.delta)}</td>
                <td className="mono">
                  {row.avgFieldsFound != null ? formatPercent(row.avgFieldsFound) : '—'}
                </td>
                <td className="mono">{row.reextract}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
