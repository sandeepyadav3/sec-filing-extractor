import { useEffect, useMemo, useState } from 'react'
import {
  fetchSourcePreview,
  sourcePreviewImageUrl,
  type SourcePreviewLine,
} from '../api/sourcePreview'
import { highlightSnippetForMetric } from '../lib/highlightSourceSnippet'
import type { FinancialFieldKey, MetricValue } from '../types/api'

interface Props {
  filingId: string
  fiscalYear: number
  fieldKey: FinancialFieldKey
  field: MetricValue
}

function HighlightedLine({ line, field }: { line: SourcePreviewLine; field: MetricValue }) {
  const { segments, matched } = useMemo(
    () => highlightSnippetForMetric(line.text, field),
    [line.text, field],
  )

  if (!line.is_primary) {
    return <span className="snippet-line">{line.text}</span>
  }

  return (
    <span className="snippet-line snippet-line--primary">
      {segments.map((segment, index) =>
        segment.kind === 'highlight' ? (
          <mark key={index} className="snippet-highlight" title="Extracted value">
            {segment.text}
          </mark>
        ) : (
          <span key={index}>{segment.text}</span>
        ),
      )}
      {!matched && field.value != null && (
        <span className="snippet-hint"> (value not found on this line)</span>
      )}
    </span>
  )
}

export function SourceSnippet({ filingId, fiscalYear, fieldKey, field }: Props) {
  const [preview, setPreview] = useState<Awaited<ReturnType<typeof fetchSourcePreview>> | null>(
    null,
  )
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [imageError, setImageError] = useState(false)

  const fallbackSnippet = field.source_snippet
  const localHighlight = useMemo(
    () => highlightSnippetForMetric(fallbackSnippet ?? '', field),
    [fallbackSnippet, field],
  )

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    setImageError(false)
    setPreview(null)

    void fetchSourcePreview(filingId, fiscalYear, fieldKey)
      .then((data) => {
        if (!cancelled) setPreview(data)
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Failed to load source preview')
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [filingId, fiscalYear, fieldKey])

  const imageUrl =
    preview?.image_available && !imageError
      ? sourcePreviewImageUrl(filingId, fiscalYear, fieldKey)
      : null

  return (
    <div className="snippet-panel">
      {loading && <p className="snippet-status">Loading source from filing…</p>}
      {error && <p className="snippet-status snippet-status--error">{error}</p>}

      {!loading && preview && preview.lines.length > 0 && (
        <blockquote className="snippet snippet--section">
          <p className="snippet-section-label">Source section</p>
          {preview.lines.map((line, index) => (
            <HighlightedLine key={index} line={line} field={field} />
          ))}
        </blockquote>
      )}

      {!loading && (!preview || preview.lines.length === 0) && fallbackSnippet && (
        <blockquote className="snippet">
          {localHighlight.segments.map((segment, index) =>
            segment.kind === 'highlight' ? (
              <mark key={index} className="snippet-highlight" title="Extracted value">
                {segment.text}
              </mark>
            ) : (
              <span key={index}>{segment.text}</span>
            ),
          )}
        </blockquote>
      )}

      {imageUrl && (
        <figure className="snippet-figure">
          <figcaption className="snippet-section-label">PDF excerpt</figcaption>
          <img
            className="snippet-preview-image"
            src={imageUrl}
            alt={`Source region for ${fieldKey}`}
            loading="lazy"
            onError={() => setImageError(true)}
          />
        </figure>
      )}

      {!loading && preview?.image_available && imageError && (
        <p className="snippet-status">Could not render PDF excerpt for this quote.</p>
      )}
    </div>
  )
}
