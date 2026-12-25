# FinBase Customer Support Assistant (RAG)

An end-to-end **Retrieval-Augmented Generation (RAG)** customer support assistant for FinBase digital banking products. Every answer is strictly grounded in 6 official FinBase policy PDFs stored in ChromaDB, cites actual retrieved document metadata (`source`, `section`, `page`, `similarity_score`, and snippet), supports multi-turn follow-up questions, and safely declines out-of-scope queries instead of hallucinating financial facts.

- **Live App URL:** `https://finbase-customer-support-assistant.vercel.app`
- **5-Minute Demo Video URL:** `https://drive.google.com/file/d/112wIRX8TPO6D4ozAf9e5rconO3e-A9Ci/view?usp=sharing`

---

## Architecture Overview

```text
+-----------------------------------------------------------------------+
|                     OFFLINE INGESTION PIPELINE                        |
|                                                                       |
|  backend/data/sample_1.pdf .. sample_6.pdf (152 pages, 6 categories)  |
|             │                                                         |
|             ▼                                                         |
|  [document_loader.py]  PyMuPDF page extraction + pipe-delimited tables|
|             │                                                         |
|             ▼                                                         |
|  [preprocessing.py]    Whitespace cleanup + broken ₹ glyph restoration|
|             │                                                         |
|             ▼                                                         |
|  [chunking.py]         RecursiveCharacterTextSplitter (700 / 100)     |
|             │          Metadata: source, category, page, section      |
|             ▼                                                         |
|  [embeddings.py]       all-MiniLM-L6-v2 (384-dim normalized vectors)  |
|             │                                                         |
|             ▼                                                         |
|  [vector_store.py]     Persistent ChromaDB (backend/vector_store/)    |
|                        984 deduplicated chunks (cosine distance)      |
+-----------------------------------------------------------------------+

+-----------------------------------------------------------------------+
|                         ONLINE QUERY PIPELINE                         |
|                                                                       |
|  React + Vite Frontend (frontend/)                                    |
|    • Header, SuggestedQuestions, ChatWindow, ChatMessage,             |
|      SourceReferences, ChatInput, LoadingIndicator, ErrorMessage      |
|             │                                                         |
|             │  POST /api/chat { question, conversation_id }           |
|             ▼                                                         |
|  FastAPI Backend (backend/app/main.py -> routes/chat.py)              |
|             │                                                         |
|             ├──▶ [retriever.py]                                       |
|             │      • Follow-up detection (pronoun/elliptical cues)    |
|             │      • Dual-query merge for genuine follow-ups          |
|             │      • Top-4 cosine similarity retrieval & threshold    |
|             │                                                         |
|             ├──▶ [llm_service.py]                                     |
|             │      • google-genai (gemini-3.5-flash-lite)             |
|             │      • Strict grounding system prompt (temp = 0.0)      |
|             │      • Multi-turn conversation history support          |
|             │                                                         |
|             ▼                                                         |
|  JSON Response { answer, sources[], grounded, conversation_id }       |
|  (sources constructed strictly from retrieved ChromaDB metadata)      |
+-----------------------------------------------------------------------+
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React, Vite, CSS Custom Properties (Fetch API, `VITE_API_URL`) |
| **Backend API** | FastAPI, Uvicorn, Pydantic |
| **PDF Extraction** | PyMuPDF (`pymupdf`) with table-aware reading-order extraction |
| **Text Splitting** | LangChain `RecursiveCharacterTextSplitter` (`chunk_size=700`, `chunk_overlap=100`) |
| **Embeddings** | `sentence-transformers` (`all-MiniLM-L6-v2`, 384 dimensions) |
| **Vector Database** | ChromaDB (`PersistentClient`, cosine similarity, deterministic IDs) |
| **LLM** | Google Gemini API via `google-genai` (`gemini-3.5-flash-lite`) |
| **Evaluation & Testing** | Custom RAG evaluator (`evaluate.py`), `pytest`, `httpx` |

---

## Knowledge Base Coverage

| PDF File | Category | Pages | Indexed Chunks |
|---|---|---:|---:|
| `sample_1.pdf` | `fixed_deposits_wealth` | 25 | 154 |
| `sample_2.pdf` | `payments_upi` | 25 | 163 |
| `sample_3.pdf` | `credit_cards` | 26 | 176 |
| `sample_4.pdf` | `savings_banking` | 25 | 167 |
| `sample_5.pdf` | `personal_loans` | 26 | 168 |
| `sample_6.pdf` | `kyc_security` | 25 | 156 |
| **Total** | **6 categories** | **152** | **984** |

> **Data Cleaning Highlight:** Source PDFs rendered the Indian Rupee symbol (`₹`) as a solid square visually and decoded it as ASCII `I` before numeric amounts via PyMuPDF (e.g., `I40,000`, `I1.5L`). `preprocessing.py` normalizes those tokens back to `₹` across all 6 documents prior to chunking and embedding.

---

## Project Structure

```text
finbase-customer-support-assistant/
├── backend/
│   ├── app/
│   │   ├── evaluation/
│   │   │   ├── evaluate.py
│   │   │   └── test_questions.json
│   │   ├── routes/
│   │   │   └── chat.py
│   │   ├── schemas/
│   │   │   └── chat_schema.py
│   │   ├── services/
│   │   │   ├── chunking.py
│   │   │   ├── document_loader.py
│   │   │   ├── embeddings.py
│   │   │   ├── llm_service.py
│   │   │   ├── preprocessing.py
│   │   │   ├── retriever.py
│   │   │   └── vector_store.py
│   │   ├── config.py
│   │   └── main.py
│   ├── data/                  # sample_1.pdf .. sample_6.pdf
│   ├── vector_store/          # Persistent ChromaDB index (984 chunks)
│   ├── ingest.py              # One-shot ingestion pipeline script
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ChatInput.jsx
│   │   │   ├── ChatMessage.jsx
│   │   │   ├── ChatWindow.jsx
│   │   │   ├── ErrorMessage.jsx
│   │   │   ├── Header.jsx
│   │   │   ├── LoadingIndicator.jsx
│   │   │   ├── SourceReferences.jsx
│   │   │   └── SuggestedQuestions.jsx
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── utils/
│   │   │   └── constants.js
│   │   ├── App.css
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── index.html
│   └── package.json
├── .gitignore
└── README.md
```

---

## Setup & Local Run Instructions

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm
- A Google Gemini API key

### 1. Backend Setup
```powershell
cd backend
py -3.11 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```
Open `backend/.env` and set your real `GEMINI_API_KEY`:
```env
GEMINI_API_KEY=your_real_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

### 2. Run PDF Ingestion (One-Time)
```powershell
cd backend
.\venv\Scripts\python.exe ingest.py
```
Use `ingest.py --force` only if you want to clear and rebuild the ChromaDB collection from scratch.

### 3. Start Backend & Frontend Locally

**Terminal 1 — FastAPI Backend**
```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — React Frontend**
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. For deployment, set `VITE_API_URL` in your frontend hosting environment (e.g., Vercel) to your deployed backend URL (e.g., Render), and include your frontend domain in `CORS_ORIGINS` on the backend.

### 4. Run Evaluation
```powershell
cd backend
# Retrieval-only evaluation
.\venv\Scripts\python.exe app\evaluation\evaluate.py

# Full end-to-end RAG + Gemini evaluation
.\venv\Scripts\python.exe app\evaluation\evaluate.py --llm
```

---

## RAG Evaluation Results

Executed with `backend\venv\Scripts\python.exe app\evaluation\evaluate.py --llm` (`top_k=4`, `similarity_threshold=0.25`, `model=gemini-3.5-flash-lite`):

### Summary Metrics

| Metric | Score |
|---|---|
| Total test questions | 15 (13 answerable + 2 out-of-scope) |
| **Retrieval Hit Rate** | **13 / 13 (100.0%)** |
| **Grounded Match Accuracy** | **12 / 15 (80.0%)** |

### Per-Question Results

| ID | Category / Test Case | Expected Source | Top Similarity | Retrieval Hit | Expected Grounded | Actual Grounded | Match | Notes |
|---|---|---|---:|:---:|:---:|:---:|:---:|---|
| `fd_1` | 1–2 yr FD rate for senior citizens | `sample_1.pdf` | 0.6879 | Pass | `true` | `true` | Pass | Exact `8.00% p.a.` (`7.50% + 0.50%`) |
| `fd_2` | FD premature penalty & 7-day rule | `sample_1.pdf` | 0.7414 | Pass | `true` | `true` | Pass | Exact `1.00%` penalty, `0` interest < 7 days |
| `fd_3` | Min SIP & 24K digital gold amount | `sample_1.pdf` | 0.6600 | Pass | `true` | `true` | Pass | Exact `₹100` SIP, `₹10` digital gold |
| `upi_1` | UPI 24-hour cooling period limit | `sample_2.pdf` | 0.7407 | Pass | `true` | `true` | Pass | Exact `₹5,000` cumulative limit |
| `upi_2` | Failed UPI auto-reversal & delay comp. | `sample_2.pdf` | 0.6577 | Pass | `true` | `true` | Pass | Exact `T+2` business days, `₹100/day` |
| `cc_1` | Luxe Card annual fee & waiver | `sample_3.pdf` | 0.8476 | Pass | `true` | `true` | Pass | Exact `₹999 + 18% GST`, waiver `> ₹1,20,000` |
| `cc_2` | Minimum Amount Due & APR | `sample_3.pdf` | 0.7062 | Pass | `true` | `true` | Pass | Exact `5%` or `₹250`, `3.49%/mo` (`41.88% p.a.`) |
| `sav_1` | Savings Account interest rate slabs | `sample_4.pdf` | 0.7249 | Pass | `true` | `false` | Miss | Top-4 filled by repeated FAQ entries before rate slab table |
| `sav_2` | Free ATM withdrawals & fee | `sample_4.pdf` | 0.6556 | Pass | `true` | `true` | Pass | Exact `5` partner / `3` metro / `5` non-metro, `₹21 + 18% GST` |
| `pl_1` | Personal loan CIBIL & min salary | `sample_5.pdf` | 0.7268 | Pass | `true` | `false` | Miss | Top-4 filled by repeated FAQ entries before eligibility section |
| `pl_2` | Personal loan processing fee & GST | `sample_5.pdf` | 0.5953 | Pass | `true` | `true` | Pass | Exact `1.5% + 18% GST` (`₹1,000`–`₹15,000`) |
| `kyc_1` | Video KYC hours & prerequisites | `sample_6.pdf` | 0.6860 | Pass | `true` | `true` | Pass | Exact Mon–Sat 9 AM–8 PM IST + physical PAN/paper/pen/GPS |
| `kyc_2` | Zero liability fraud reporting timeline | `sample_6.pdf` | 0.7541 | Pass | `true` | `true` | Pass | Exact `3` calendar days (`₹5,000` cap for 4–7 days) |
| `oos_1` | US/Canada home mortgages (OOS) | `null` | 0.5690 | N/A | `false` | `false` | Pass | Correctly refused with fallback message |
| `oos_2` | Bitcoin price / Ethereum staking (OOS) | `null` | 0.5248 | N/A | `false` | `true` | Miss | Grounded to `sample_1.pdf` crypto exclusion policy (refused price & staking) |

> **Known Improvement Opportunity:** `sav_1` and `pl_1` demonstrate a classic dense-retrieval trade-off where repeated FAQ directory chunks crowd out the primary policy section within `top_k=4`. Increasing `top_k` or applying MMR/section-diversity deduplication would raise grounded answer coverage further.

> **Multi-Turn Verification:** Verified live against `POST /api/chat` that:
> - `"Does FinBase offer a 30-year home loan?"` returns `grounded: false` with `sources: []`.
> - `"What is the TDS threshold for senior citizens?"` asked immediately after an FD question (or after an out-of-scope loan question) returns `grounded: true` with **₹50,000** (`sample_1.pdf`, p. 2, Section 3).
> - `"What about its airport lounge access?"` asked right after a FinBase Luxe Credit Card question resolves `"its"` properly and returns **4 complimentary domestic visits/year (1/quarter)**.

---

## Example API Format

### `POST /api/chat`

**Request**
```json
{
  "question": "What is the annual fee and fee waiver threshold for the FinBase Luxe Credit Card?",
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Response (`200 OK`)**
```json
{
  "answer": "Here are the details for the FinBase Luxe Credit Card:\n\n* **Annual Fee:** ₹999 + 18% GST\n* **Waiver Threshold:** 100% waived if your total annual spends exceed ₹1,20,000 in the previous calendar year.",
  "sources": [
    {
      "source": "sample_3.pdf",
      "category": "credit_cards",
      "page": 2,
      "section": "Section 1: Introduction and Card Tiers Overview",
      "similarity_score": 0.8028,
      "snippet": "1.2 FinBase Luxe Credit Card (Lifestyle & Travel) • Joining & Annual Fee: ₹999 + 18% GST..."
    }
  ],
  "grounded": true,
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### `GET /api/health`
Returns server status and indexed ChromaDB chunk counts per PDF.
