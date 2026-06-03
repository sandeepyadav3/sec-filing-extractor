import { useEffect, useState } from 'react'
import { saveActuals } from '../api/filings'
import { FIELD_LABELS } from '../lib/compare'
import type { ActualFinancialsInput, FinancialFieldKey, FilingDetail, Scale } from '../types/api'
import { AccuracyComparison } from './AccuracyComparison'

const SCALES: Scale[] = ['ones', 'thousands', 'millions', 'billions']

const FIELD_CONFIG = (Object.keys(FIELD_LABELS) as FinancialFieldKey[]).map((key) => ({
  key,
  label: FIELD_LABELS[key],
  isYear: key === 'latest_debt_maturity',
}))

function parseOptionalNumber(raw: string): number | null {
  const trimmed = raw.trim()
  if (!trimmed) return null
  const n = Number(trimmed.replace(/,/g, ''))
  return Number.isFinite(n) ? n : null
}

function numberToInput(v: number | null | undefined): string {
  if (v === null || v === undefined) return ''
  return String(v)
}

interface Props {
  filing: FilingDetail
  onSaved: (filing: FilingDetail) => void
}

export function VerificationPanel({ filing, onSaved }: Props) {
  const [companyName, setCompanyName] = useState(filing.company_name)
  const [scale, setScale] = useState<Scale>('thousands')
  const [fiscalYear, setFiscalYear] = useState('')
  const [values, setValues] = useState<Record<string, string>>({})
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [savedFlash, setSavedFlash] = useState(false)

  useEffect(() => {
    const a = filing.actuals
    setCompanyName(a?.company_name ?? filing.company_name)
    setScale(a?.scale ?? 'thousands')
    const newestFy = filing.financials?.periods[0]?.fiscal_year
    setFiscalYear(
      a?.fiscal_year != null
        ? String(a.fiscal_year)
        : newestFy != null
          ? String(newestFy)
          : '',
    )
    const next: Record<string, string> = {}
    for (const { key } of FIELD_CONFIG) {
      next[key] = numberToInput(a?.[key])
    }
    setValues(next)
    setError(null)
  }, [filing])

  const buildPayload = (): ActualFinancialsInput | null => {
    if (!companyName.trim()) {
      setError('Company name is required')
      return null
    }
    if (!fiscalYear.trim()) {
      setError('Fiscal year is required')
      return null
    }
    const fy = parseInt(fiscalYear, 10)
    if (Number.isNaN(fy)) {
      setError('Fiscal year must be a valid year')
      return null
    }
    const payload: ActualFinancialsInput = {
      company_name: companyName.trim(),
      scale,
      fiscal_year: fy,
      latest_debt_maturity: null,
      best_segment_revenue: null,
      non_us_total_assets: null,
    }
    for (const { key } of FIELD_CONFIG) {
      const raw = values[key] ?? ''
      if (raw.trim()) {
        const n = parseOptionalNumber(raw)
        if (n === null) {
          setError(`Invalid number for ${FIELD_LABELS[key]}`)
          return null
        }
        payload[key] = n
      }
    }
    return payload
  }

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const payload = buildPayload()
    if (!payload) return
    setSaving(true)
    setError(null)
    try {
      const updated = await saveActuals(filing.id, payload)
      onSaved(updated)
      setSavedFlash(true)
      setTimeout(() => setSavedFlash(false), 2000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Save failed')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="verification-panel">
      <h3>Verify accuracy</h3>
      <p className="verification-hint">
        Enter the correct figures from the official filing. USD fields use the scale
        selected below (as printed in the document). Debt maturity is a calendar year
        (e.g. 2028).
      </p>

      <form onSubmit={onSubmit} className="verification-form">
        <label className="field">
          <span>Company name</span>
          <input
            value={companyName}
            onChange={(e) => setCompanyName(e.target.value)}
            disabled={saving}
          />
        </label>

        <div className="verification-row">
          <label className="field">
            <span>Scale (USD fields)</span>
            <select
              value={scale}
              onChange={(e) => setScale(e.target.value as Scale)}
              disabled={saving}
            >
              {SCALES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Fiscal year</span>
            <input
              value={fiscalYear}
              onChange={(e) => setFiscalYear(e.target.value)}
              placeholder="e.g. 2024"
              disabled={saving}
            />
          </label>
        </div>

        <div className="verification-metrics">
          {FIELD_CONFIG.map(({ key, label, isYear }) => (
            <label key={key} className="field">
              <span>{label}</span>
              <input
                type="text"
                inputMode="decimal"
                value={values[key] ?? ''}
                onChange={(e) =>
                  setValues((prev) => ({ ...prev, [key]: e.target.value }))
                }
                placeholder={isYear ? 'e.g. 2028' : 'e.g. 1250000'}
                disabled={saving}
              />
            </label>
          ))}
        </div>

        {error && <p className="error">{error}</p>}
        {savedFlash && <p className="success-msg">Actuals saved.</p>}

        <button type="submit" className="btn-primary" disabled={saving}>
          {saving ? 'Saving…' : 'Save actual values'}
        </button>
      </form>

      {filing.financials && filing.actuals && (
        <AccuracyComparison
          financials={filing.financials}
          actuals={filing.actuals}
        />
      )}
    </div>
  )
}
