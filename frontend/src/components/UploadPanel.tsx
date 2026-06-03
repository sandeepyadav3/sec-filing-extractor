import { useRef, useState } from 'react'
import { uploadFiling } from '../api/filings'
import type { FilingDetail } from '../types/api'

interface Props {
  onUploaded: (filing: FilingDetail) => void
}

export function UploadPanel({ onUploaded }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [companyName, setCompanyName] = useState('')
  const [ticker, setTicker] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [dragOver, setDragOver] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const pickFile = (f: File | null) => {
    if (!f) return
    const ext = f.name.toLowerCase()
    if (!ext.endsWith('.pdf') && !ext.endsWith('.html') && !ext.endsWith('.htm')) {
      setError('Only PDF, HTML, or HTM files are supported')
      return
    }
    setError(null)
    setFile(f)
  }

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file || !companyName.trim()) {
      setError('Company name and file are required')
      return
    }
    setLoading(true)
    setError(null)
    try {
      const result = await uploadFiling(file, companyName.trim(), ticker)
      onUploaded(result)
      setFile(null)
      setCompanyName('')
      setTicker('')
      if (inputRef.current) inputRef.current.value = ''
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <form className="upload-panel" onSubmit={onSubmit}>
      <h2>Upload 10-K</h2>
      <p className="upload-hint">
        PDF or HTML filing. Extraction uses an LLM — verify numbers against the
        official document.
      </p>

      <label className="field">
        <span>Company name</span>
        <input
          value={companyName}
          onChange={(e) => setCompanyName(e.target.value)}
          placeholder="e.g. Apple Inc."
          disabled={loading}
        />
      </label>

      <label className="field">
        <span>Ticker (optional)</span>
        <input
          value={ticker}
          onChange={(e) => setTicker(e.target.value)}
          placeholder="e.g. AAPL"
          disabled={loading}
        />
      </label>

      <div
        className={`dropzone ${dragOver ? 'dropzone--active' : ''} ${file ? 'dropzone--has-file' : ''}`}
        onDragOver={(e) => {
          e.preventDefault()
          setDragOver(true)
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragOver(false)
          pickFile(e.dataTransfer.files[0] ?? null)
        }}
        onClick={() => inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.html,.htm"
          hidden
          onChange={(e) => pickFile(e.target.files?.[0] ?? null)}
        />
        {file ? (
          <span className="file-name">{file.name}</span>
        ) : (
          <span>Drop a file here or click to browse</span>
        )}
      </div>

      {error && <p className="error">{error}</p>}

      <button type="submit" className="btn-primary" disabled={loading || !file}>
        {loading ? 'Extracting…' : 'Upload & extract'}
      </button>
    </form>
  )
}
