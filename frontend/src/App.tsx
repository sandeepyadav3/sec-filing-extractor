import { useCallback, useEffect, useState } from 'react'
import { getFiling, listFilings } from './api/filings'
import { DashboardView } from './components/DashboardView'
import { ExtractionCard } from './components/ExtractionCard'
import { VerificationPanel } from './components/VerificationPanel'
import { FilingsList } from './components/FilingsList'
import { ReExtractAllButton } from './components/ReExtractAllButton'
import { UploadPanel } from './components/UploadPanel'
import type { FilingDetail, FilingListItem, ReextractAllResponse } from './types/api'
import './App.css'

type AppView = 'filings' | 'dashboard'

export default function App() {
  const [view, setView] = useState<AppView>('filings')
  const [filings, setFilings] = useState<FilingListItem[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [detail, setDetail] = useState<FilingDetail | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [dashboardRefreshKey, setDashboardRefreshKey] = useState(0)

  const refreshList = useCallback(async () => {
    try {
      const items = await listFilings()
      setFilings(items)
      setLoadError(null)
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Failed to load filings')
    }
  }, [])

  const loadDetail = useCallback(async (id: string) => {
    try {
      const d = await getFiling(id)
      setDetail(d)
      setLoadError(null)
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Failed to load filing')
    }
  }, [])

  useEffect(() => {
    void refreshList()
  }, [refreshList])

  useEffect(() => {
    if (selectedId) void loadDetail(selectedId)
    else setDetail(null)
  }, [selectedId, loadDetail])

  const onUploaded = (filing: FilingDetail) => {
    void refreshList()
    setSelectedId(filing.id)
    setDetail(filing)
    setView('filings')
  }

  const onSelect = (id: string) => setSelectedId(id)

  const onDeleted = () => {
    setSelectedId(null)
    setDetail(null)
    void refreshList()
  }

  const onDetailUpdated = (filing: FilingDetail) => {
    setDetail(filing)
    void refreshList()
  }

  const onReextractAllComplete = async (result: ReextractAllResponse) => {
    await refreshList()
    if (selectedId) await loadDetail(selectedId)
    if (result.failed > 0) {
      setLoadError(
        `Re-extract all finished: ${result.succeeded} succeeded, ${result.failed} failed.`,
      )
    } else if (result.total > 0) {
      setLoadError(null)
    }
    setDashboardRefreshKey((k) => k + 1)
  }

  return (
    <div className="app">
      <header className="app-header">
        <div className="app-header-row">
          <div>
            <h1>sandeep-segmental</h1>
            <p className="tagline">10-K financial field extraction</p>
          </div>
          <div className="app-header-actions">
            <nav className="app-nav" aria-label="Main">
              <button
                type="button"
                className={view === 'filings' ? 'app-nav-btn app-nav-btn--active' : 'app-nav-btn'}
                onClick={() => setView('filings')}
              >
                Filings
              </button>
              <button
                type="button"
                className={
                  view === 'dashboard' ? 'app-nav-btn app-nav-btn--active' : 'app-nav-btn'
                }
                onClick={() => setView('dashboard')}
              >
                Dashboard
              </button>
            </nav>
            <ReExtractAllButton
              filings={filings}
              onComplete={(result) => void onReextractAllComplete(result)}
              onError={(msg) => setLoadError(msg)}
            />
          </div>
        </div>
      </header>

      {loadError && <p className="banner banner--error app-banner">{loadError}</p>}

      {view === 'dashboard' ? (
        <main className="dashboard-main">
          <DashboardView refreshKey={dashboardRefreshKey} />
        </main>
      ) : (
        <main className="app-main">
          <aside className="sidebar">
            <UploadPanel onUploaded={onUploaded} />
            <FilingsList
              filings={filings}
              selectedId={selectedId}
              onSelect={onSelect}
              onDeleted={onDeleted}
            />
          </aside>

          <section className="detail-pane">
            {!selectedId && (
              <div className="detail-empty">
                <p>Select a filing or upload a new 10-K to view extracted metrics.</p>
              </div>
            )}
            {selectedId && detail && (
              <>
                <header className="detail-header">
                  <div className="detail-header-main">
                    <h2>{detail.company_name}</h2>
                    {detail.ticker && <span className="ticker-pill">{detail.ticker}</span>}
                    <span className={`status-badge status-badge--${detail.status}`}>
                      {detail.status}
                    </span>
                  </div>
                </header>
                {detail.status === 'processing' && (
                  <p className="banner">Processing…</p>
                )}
                {detail.status === 'failed' && detail.error_message && (
                  <p className="banner banner--error">{detail.error_message}</p>
                )}
                {detail.financials && (
                  <ExtractionCard
                    filingId={detail.id}
                    financials={detail.financials}
                    extractionMeta={detail.extraction_meta}
                  />
                )}
                {detail.status === 'done' && !detail.financials && (
                  <p className="banner">No financial data was extracted.</p>
                )}
                {detail.status === 'done' && (
                  <VerificationPanel filing={detail} onSaved={onDetailUpdated} />
                )}
              </>
            )}
          </section>
        </main>
      )}

      <footer className="app-footer">
        Verify all figures against the official SEC filing before making decisions.
      </footer>
    </div>
  )
}
