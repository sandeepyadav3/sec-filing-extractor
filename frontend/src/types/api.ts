export type FilingStatus = 'pending' | 'processing' | 'done' | 'failed'

export type Scale = 'ones' | 'thousands' | 'millions' | 'billions'

export type MetricUnit = 'USD' | 'YEAR'

export interface MetricValue {
  value: number | null
  unit: MetricUnit
  scale: Scale
  source_snippet: string | null
  source_context?: string | null
  confidence: number
}

/** @deprecated Use MetricValue */
export type FieldValue = MetricValue

export interface FiscalPeriod {
  fiscal_year: number
  latest_debt_maturity: MetricValue
  best_segment_revenue: MetricValue
  non_us_total_assets: MetricValue
}

export interface Financials {
  periods: FiscalPeriod[]
  notes: string | null
  model: string
  extracted_at: string
}

export interface ActualFinancials {
  company_name: string
  scale: Scale
  fiscal_year: number
  latest_debt_maturity: number | null
  best_segment_revenue: number | null
  non_us_total_assets: number | null
  updated_at: string
}

export interface ActualFinancialsInput {
  company_name: string
  scale: Scale
  fiscal_year: number
  latest_debt_maturity: number | null
  best_segment_revenue: number | null
  non_us_total_assets: number | null
}

export interface FilingListItem {
  id: string
  company_name: string
  ticker: string | null
  original_filename: string
  status: FilingStatus
  error_message: string | null
  created_at: string
  has_financials: boolean
  has_actuals: boolean
}

export interface ExtractionMeta {
  section: 'full_document' | 'item8'
  excerpt_chars: number
  truncated?: boolean
  item8_start?: number | null
  item8_end?: number | null
  method?: 'item_bounds' | 'header_fallback' | null
}

export interface FilingDetail extends FilingListItem {
  mime_type: string
  financials: Financials | null
  actuals: ActualFinancials | null
  extraction_meta: ExtractionMeta | null
  insights: Record<string, unknown>[]
}

export type FinancialFieldKey =
  | 'latest_debt_maturity'
  | 'best_segment_revenue'
  | 'non_us_total_assets'

export interface DashboardCompanyRow {
  filing_id: string
  company_name: string
  ticker: string | null
  latest_debt_maturity: number | null
  best_segment_revenue: number | null
  non_us_total_assets: number | null
}

export interface ReextractResultItem {
  filing_id: string
  company_name: string
  status: 'success' | 'failed'
  error_message?: string | null
}

export interface ReextractAllRequest {
  description: string
}

export interface ReextractAllResponse {
  total: number
  succeeded: number
  failed: number
  results: ReextractResultItem[]
  refinement_id: string | null
}

export interface RefinementReextractStats {
  total: number
  succeeded: number
  failed: number
}

export interface RefinementYearSnapshot {
  fiscal_year: number
  portfolio_accuracy_percent: number | null
  portfolio_matched: number
  portfolio_compared: number
  avg_fields_found_percent: number | null
  companies_with_actuals: number
  companies: number
}

export interface RefinementRun {
  id: string
  description: string
  created_at: string
  model: string
  reextract: RefinementReextractStats
  year_snapshots: RefinementYearSnapshot[]
}

export interface RefinementRunListResponse {
  runs: RefinementRun[]
}

export interface DashboardVerificationRow {
  filing_id: string
  company_name: string
  ticker: string | null
  fields_found: number
  fields_found_percent: number
  has_actuals_for_year: boolean
  accuracy_percent: number | null
  matched: number | null
  compared: number | null
}

export interface DashboardVerificationSummary {
  companies: number
  companies_with_actuals: number
  companies_with_actuals_other_year: number
  avg_fields_found_percent: number | null
  portfolio_accuracy_percent: number | null
  portfolio_matched: number
  portfolio_compared: number
}

export interface DashboardVerification {
  summary: DashboardVerificationSummary
  companies: DashboardVerificationRow[]
}

export interface DashboardResponse {
  fiscal_year: number | null
  available_years: number[]
  companies: DashboardCompanyRow[]
  verification: DashboardVerification | null
}
