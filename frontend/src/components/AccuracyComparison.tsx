import {
  accuracySummary,
  compareFinancials,
  type MatchStatus,
} from '../lib/compare'
import { formatDisplayNumber } from '../lib/format'
import type { ActualFinancials, Financials } from '../types/api'

interface Props {
  financials: Financials
  actuals: ActualFinancials
}

function statusLabel(status: MatchStatus): string {
  switch (status) {
    case 'match':
      return 'Match'
    case 'mismatch':
      return 'Mismatch'
    case 'missing':
      return 'N/A'
  }
}

export function AccuracyComparison({ financials, actuals }: Props) {
  const rows = compareFinancials(financials, actuals)
  const summary = accuracySummary(rows)

  return (
    <div className="accuracy-comparison">
      <div className="accuracy-header">
        <h4>Extraction vs actual (FY {actuals.fiscal_year})</h4>
        {summary.percent !== null && (
          <span
            className={`accuracy-score ${
              summary.percent === 100
                ? 'accuracy-score--perfect'
                : summary.percent >= 80
                  ? 'accuracy-score--good'
                  : 'accuracy-score--low'
            }`}
          >
            {summary.matched}/{summary.compared} fields match ({summary.percent}%)
          </span>
        )}
      </div>
      <table className="comparison-table">
        <thead>
          <tr>
            <th>Field</th>
            <th>Extracted</th>
            <th>Actual</th>
            <th>Result</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key} className={`comparison-row--${row.status}`}>
              <td>{row.label}</td>
              <td className="mono">
                {formatDisplayNumber(row.extracted, row.unit)}
              </td>
              <td className="mono">{formatDisplayNumber(row.actual, row.unit)}</td>
              <td>
                <span className={`match-pill match-pill--${row.status}`}>
                  {statusLabel(row.status)}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
