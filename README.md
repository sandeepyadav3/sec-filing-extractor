# SEC Filing Extractor

Upload **10-K** filings (PDF or HTML), extract three custom metrics with an LLM, and review results in a simple web UI.

Extracted fields per fiscal year:

- **Latest debt maturity** (calendar year)
- **Best segment revenue** (USD)
- **Non-US total assets** (USD)

**Stack:** FastAPI + MongoDB (Motor) + React (TypeScript) + OpenAI-compatible API.

> Verify extracted numbers against the official SEC filing before making financial decisions. LLM output can be wrong or incomplete.

After upgrading to the new field set, run **Re-extract all** on existing filings so MongoDB stores the updated schema (old extractions are not auto-migrated).

## Prerequisites

- Docker Desktop (MongoDB)
- Python 3.11+
- Node.js 18+
- OpenAI API key (or compatible endpoint)

## 1. MongoDB

From the project root:

```bash
docker compose up -d
```

## 2. Backend

```bash
cd backend
python -m venv .venv
```

**Windows (PowerShell):** `.\.venv\Scripts\Activate`  
**macOS/Linux:** `source .venv/bin/activate`

```bash
pip install -r requirements.txt
copy .env.example .env
```

On macOS/Linux use `cp .env.example .env`. Set `OPENAI_API_KEY` in `.env`.

**Important:** Use the virtualenv Python so dependencies (`openai`, `motor`, etc.) are found. Do not run bare `python -m uvicorn` if that points at a different global Python.

**Windows (PowerShell), from `backend/`:**

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Or use the helper script (no manual activate):

```powershell
.\run.ps1
```

If you see `WinError 10013` on startup, port **8000** is usually already in use. Stop the other process or run on another port:

```powershell
$env:PORT=8001; .\run.ps1
```

(Then set `VITE_API_BASE_URL=http://localhost:8001` in `frontend/.env`.)

**macOS/Linux:**

```bash
source .venv/bin/activate
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 3. Frontend

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open http://localhost:5173

## Extracted fields (v1)

- Revenue
- Net income
- Total assets
- Total liabilities
- Cash and equivalents

Each field includes fiscal year, confidence, scale (ones/thousands/millions/billions), and an optional source snippet.

Extraction sends ingested **full document text** to the LLM (from the start of the file, capped by `MAX_LLM_CHARS`). Increase `MAX_LLM_CHARS` in `backend/.env` if filings are clipped before Item 8 (default 100000).

## Tests

```bash
cd backend
.\.venv\Scripts\Activate
pytest
```

## API

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/filings` | Upload 10-K + metadata |
| `GET` | `/api/filings` | List filings |
| `GET` | `/api/dashboard` | Cross-company metrics for a fiscal year (`?fiscal_year=`); includes `verification` (fields-found % and accuracy vs saved actuals) |
| `GET` | `/api/filings/{id}` | Filing detail + financials |
| `PUT` | `/api/filings/{id}/actuals` | Save ground-truth values for accuracy verification |
| `POST` | `/api/filings/re-extract-all` | Re-ingest all eligible filings; JSON body `{ "description": "..." }` records a prompt refinement and snapshots accuracy per FY with actuals |
| `GET` | `/api/refinements` | List refinement runs (description, re-extract stats, per-year accuracy snapshots) |
| `POST` | `/api/filings/{id}/re-extract` | Re-ingest full file and re-run LLM (single filing) |
| `DELETE` | `/api/filings/{id}` | Delete filing |

## Future ideas

- Insight extractors (new products, predictions) via `insights[]` on each filing
- SEC EDGAR fetch by ticker/CIK
- XBRL cross-check, async jobs, OCR for scanned PDFs
