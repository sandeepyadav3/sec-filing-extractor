import { useState } from 'react'
import type { ExtractionMeta, FinancialFieldKey, Financials, MetricValue } from '../types/api'
import { FIELD_LABELS } from '../lib/compare'
import { formatConfidence, formatMetric } from '../lib/format'
import { SourceSnippet } from './SourceSnippet'

const FIELD_CONFIG = (Object.keys(FIELD_LABELS) as FinancialFieldKey[]).map((key) => ({
  key,
  label: FIELD_LABELS[key],
}))

function MetricRow({
  filingId,
  fiscalYear,
  fieldKey,
  label,
  field,
}: {
  filingId: string
  fiscalYear: number
  fieldKey: FinancialFieldKey
  label: string
  field: MetricValue
}) {
  const [showSnippet, setShowSnippet] = useState(false)
  const lowConfidence = field.confidence < 0.7
  const missing = field.value === null

  return (
    <div className={`metric ${missing ? 'metric--missing' : ''} ${lowConfidence ? 'metric--low' : ''}`}>
      <div className="metric-header">
        <span className="metric-label">{label}</span>
        <span className="metric-value">{formatMetric(field)}</span>
      </div>
      <div className="metric-meta">
        {field.unit === 'USD' && (
          <span className="metric-scale">({field.scale})</span>
        )}
        {field.unit === 'YEAR' && <span className="metric-scale">(year)</span>}
        <span className={`metric-confidence ${lowConfidence ? 'metric-confidence--low' : ''}`}>
          {formatConfidence(field.confidence)}
        </span>
      </div>
      {(field.source_snippet || field.source_context) && (
        <button
          type="button"
          className="snippet-toggle"
          onClick={() => setShowSnippet((s) => !s)}
        >
          {showSnippet ? 'Hide source' : 'Show source'}
        </button>
      )}
      {showSnippet && (field.source_snippet || field.source_context) && (
        <SourceSnippet
          filingId={filingId}
          fiscalYear={fiscalYear}
          fieldKey={fieldKey}
          field={field}
        />
      )}
    </div>
  )
}

function countMissingInPeriod(period: Financials['periods'][0]): number {
  return FIELD_CONFIG.filter(({ key }) => period[key].value === null).length
}

function countMissingAcrossPeriods(financials: Financials): number {
  return financials.periods.reduce((sum, p) => sum + countMissingInPeriod(p), 0)
}

interface Props {
  filingId: string
  financials: Financials
  extractionMeta?: ExtractionMeta | null
}

export function ExtractionCard({ filingId, financials, extractionMeta }: Props) {
  const notes = financials.notes?.trim() ?? ''
  const missingCount = countMissingAcrossPeriods(financials)
  const hasMissingFields = missingCount > 0

  return (
    <div className="extraction-card">
      <div className="extraction-meta">
        <span>Model: {financials.model}</span>
        <span>Extracted: {new Date(financials.extracted_at).toLocaleString()}</span>
        <span>{financials.periods.length} fiscal year(s)</span>
        {extractionMeta && (
          <span>
            Sent {extractionMeta.excerpt_chars.toLocaleString()} chars
            {extractionMeta.section === 'full_document'
              ? ' from full document'
              : ' from Item 8'}
            {extractionMeta.truncated ? ' (truncated to max length)' : ''}
          </span>
        )}
      </div>

      {notes && (
        <div
          className={`extraction-notes-callout ${hasMissingFields ? 'extraction-notes-callout--warn' : ''}`}
          role="note"
        >
          <p className="extraction-notes-title">LLM extraction notes</p>
          {hasMissingFields && (
            <p className="extraction-notes-summary">
              {missingCount} metric value(s) could not be extracted across all years.
            </p>
          )}
          <p className="extraction-notes-body">{notes}</p>
        </div>
      )}

      {!notes && hasMissingFields && (
        <div className="extraction-notes-callout extraction-notes-callout--warn" role="note">
          <p className="extraction-notes-title">Incomplete extraction</p>
          <p className="extraction-notes-body">
            Some metrics could not be extracted for one or more years. Try a different
            file format or verify the filing contains readable financial statements.
          </p>
        </div>
      )}

      {financials.periods.map((period) => (
        <section key={period.fiscal_year} className="fiscal-period-section">
          <h4 className="fiscal-period-heading">Fiscal year {period.fiscal_year}</h4>
          <div className="metrics-grid">
            {FIELD_CONFIG.map(({ key, label }) => (
              <MetricRow
                key={key}
                filingId={filingId}
                fiscalYear={period.fiscal_year}
                fieldKey={key}
                label={label}
                field={period[key]}
              />
            ))}
          </div>
        </section>
      ))}
    </div>
  )
}
