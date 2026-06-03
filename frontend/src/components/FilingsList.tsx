import { deleteFiling } from '../api/filings'
import type { FilingListItem } from '../types/api'
import { formatDate } from '../lib/format'

interface Props {
  filings: FilingListItem[]
  selectedId: string | null
  onSelect: (id: string) => void
  onDeleted: () => void
}

function statusClass(status: FilingListItem['status']): string {
  return `status-badge status-badge--${status}`
}

export function FilingsList({ filings, selectedId, onSelect, onDeleted }: Props) {
  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation()
    if (!confirm('Delete this filing?')) return
    try {
      await deleteFiling(id)
      onDeleted()
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Delete failed')
    }
  }

  if (filings.length === 0) {
    return (
      <div className="filings-list filings-list--empty">
        <p>No filings yet. Upload a 10-K to get started.</p>
      </div>
    )
  }

  return (
    <div className="filings-list">
      <h2>Filings</h2>
      <ul>
        {filings.map((f) => (
          <li
            key={f.id}
            className={`filing-row ${selectedId === f.id ? 'filing-row--selected' : ''}`}
          >
            <button
              type="button"
              className="filing-row-select"
              onClick={() => onSelect(f.id)}
            >
              <div className="filing-row-main">
                <strong>{f.company_name}</strong>
                {f.ticker && <span className="ticker">{f.ticker}</span>}
              </div>
              <div className="filing-row-sub">
                <span className="filename">{f.original_filename}</span>
                <span className={statusClass(f.status)}>{f.status}</span>
                {f.has_actuals && (
                  <span className="verified-badge">Verified</span>
                )}
              </div>
              <span className="filing-date">{formatDate(f.created_at)}</span>
            </button>
            <button
              type="button"
              className="btn-ghost btn-delete"
              onClick={(e) => handleDelete(e, f.id)}
              aria-label="Delete filing"
            >
              Delete
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}
