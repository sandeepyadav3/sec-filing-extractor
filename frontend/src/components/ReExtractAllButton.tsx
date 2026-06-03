import { useMemo, useState } from 'react'
import { reExtractAllFilings } from '../api/filings'
import type { FilingListItem, ReextractAllResponse } from '../types/api'

interface Props {
  filings: FilingListItem[]
  onComplete: (result: ReextractAllResponse) => void
  onError?: (message: string) => void
}

export function ReExtractAllButton({ filings, onComplete, onError }: Props) {
  const [loading, setLoading] = useState(false)
  const [open, setOpen] = useState(false)
  const [description, setDescription] = useState('')

  const eligibleCount = useMemo(
    () => filings.filter((f) => f.status === 'done' || f.status === 'failed').length,
    [filings],
  )

  const closeModal = () => {
    if (!loading) {
      setOpen(false)
      setDescription('')
    }
  }

  const handleConfirm = async () => {
    const trimmed = description.trim()
    if (!trimmed) return
    setLoading(true)
    try {
      const result = await reExtractAllFilings({ description: trimmed })
      setOpen(false)
      setDescription('')
      onComplete(result)
    } catch (err) {
      onError?.(err instanceof Error ? err.message : 'Re-extract all failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="reextract-all-wrap">
      <button
        type="button"
        className="btn-secondary"
        disabled={loading || eligibleCount === 0}
        onClick={() => setOpen(true)}
        title={
          eligibleCount === 0
            ? 'No filings ready to re-extract'
            : `Re-extract ${eligibleCount} filing(s)`
        }
      >
        {loading ? 'Re-extracting all…' : 'Re-extract all'}
      </button>

      {open && (
        <div className="modal-overlay" role="presentation" onClick={closeModal}>
          <div
            className="modal-panel"
            role="dialog"
            aria-labelledby="reextract-modal-title"
            aria-modal="true"
            onClick={(e) => e.stopPropagation()}
          >
            <h3 id="reextract-modal-title">Re-extract all</h3>
            <p className="modal-hint">
              Describe what you changed in this refinement (prompt tweaks, approach, etc.).
              Accuracy will be snapshotted for each fiscal year with saved actuals.
            </p>
            <label className="field">
              <span>Refinement description</span>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="e.g. Emphasize Item 8 consolidated tables"
                rows={3}
                maxLength={500}
                disabled={loading}
                autoFocus
              />
            </label>
            <div className="modal-actions">
              <button
                type="button"
                className="btn-secondary"
                disabled={loading}
                onClick={closeModal}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn-primary"
                disabled={loading || !description.trim()}
                onClick={() => void handleConfirm()}
              >
                {loading ? 'Running…' : `Re-extract ${eligibleCount} filing(s)`}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
