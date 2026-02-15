# 🏠 RealtyAI — AI-Powered Real Estate Agent

> **24-Hour Build Challenge · Track 2: AI Inbound/Outbound Agent**

An end-to-end intelligent agent for US real estate that qualifies leads, books appointments, runs outbound campaigns, and surfaces call insights — all in real-time. Zero manual follow-up. Full auditability.

---

## 🚀 What We Built

> _"What if a top-performing real estate agent never slept, never forgot a lead, and logged every decision?"_

**RealtyAI** solves the #1 pain in real estate: slow, inconsistent lead handling. Our AI agent handles the full funnel — from first inquiry to booked viewing — with zero human intervention unless requested.

| Pain Point | Our Solution |
|---|---|
| Leads go cold waiting for callbacks | Instant AI response via live chat |
| Inconsistent qualification | BANT scoring engine (0–100 readiness score) |
| Manual appointment juggling | Auto-propose, confirm & reschedule via calendar |
| No follow-up system | Outbound email/SMS nurture campaigns |
| Unanalyzed call recordings | AI transcription + objection/risk extraction |
| No audit trail | Every decision logged with model + confidence |

---

## ✨ Key Features

- 🗣️ **Live AI Chat** — WebSocket-powered, voice input supported, real-time responses
- 🎯 **Lead Qualification** — Intent, budget, timeline & urgency → readiness score (0–100)
- 📅 **Smart Booking** — Propose slots, confirm, reschedule; Google Calendar integration (optional)
- 📤 **Outbound Campaigns** — Email/SMS nurture sequences & objection-handling follow-ups
- 📞 **Call Insights** — Upload a recording → get summary, objections, risks & action items
- 🏡 **Owner/Renter Platform** — List properties, search listings, chat with property context
- 🧑‍💼 **Agent Handoff** — One-click escalation to a human agent
- ⚖️ **Fair Housing Compliance** — Rule-based + LLM checks on every message
- 🔍 **Full Audit Trail** — Model name, confidence, reasoning, timestamps on every AI call

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | FastAPI · Uvicorn · SQLite · ChromaDB · Ollama · httpx |
| **AI Models** | phi3:mini / llama3.2:3b · nomic-embed-text (embeddings) |
| **Frontend** | React · Vite · react-router-dom · lucide-react · recharts |
| **Audio** | faster-whisper / openai-whisper |
| **Integrations** | Google Calendar · SendGrid · Twilio _(all optional)_ |

---

## 🏗️ Architecture

```mermaid
graph TD
    A[React Frontend] -->|WebSocket| B(FastAPI Backend)
    A -->|HTTP REST| B
    B --> C{Ollama LLM}
    B --> D[SQLite DB]
    B --> E[ChromaDB Vector Store]
    B --> F[Google Calendar API]
    B --> G[SendGrid / Twilio]
    B --> H[Whisper ASR]
    C --> I[phi3:mini / llama3.2]
    E --> J[(Property Vectors)]
    E --> K[(Lead Memory)]
    style B fill:#4f46e5,color:#fff,stroke:#312e81,stroke-width:2px
    style C fill:#7c3aed,color:#fff,stroke:#4c1d95,stroke-width:2px
```

---

## ⚡ Quick Start

### Prerequisites

- Python 3.9+
- Node.js 16+
- [Ollama](https://ollama.ai) installed with:
  ```bash
  ollama pull phi3:mini
  ollama pull nomic-embed-text
  ```

### 1 — Backend

```bash
git clone <repo-url> && cd realestate-ai/backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # fill in your values
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 2 — Frontend

```bash
cd ../frontend
npm install
npm run dev
# → Open http://localhost:5173
```

### 3 — Environment Variables

```ini
# Core
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MAIN_MODEL=phi3:mini
OLLAMA_EMBED_MODEL=nomic-embed-text
WHISPER_MODEL=base

# Thresholds
MIN_CONFIDENCE_SCORE=0.72
LEAD_HOT_THRESHOLD=70
LEAD_WARM_THRESHOLD=40

# Optional integrations
GOOGLE_SERVICE_ACCOUNT_JSON=./service_account.json
GOOGLE_CALENDAR_ID=your_calendar_id@group.calendar.google.com
SENDGRID_API_KEY=your_key
FROM_EMAIL=agent@premierrealty.com
TWILIO_ACCOUNT_SID=your_sid
TWILIO_AUTH_TOKEN=your_token
TWILIO_PHONE_NUMBER=+1234567890
```

---

## 🎮 Demo Walkthrough

| Step | What to Do | What Happens |
|---|---|---|
| 1 | Select **Renter** role | Personalized chat context loads |
| 2 | Ask _"3-bed in Austin under $500k"_ | AI qualifies & shows matching listings |
| 3 | Say _"Can I tour it Saturday?"_ | AI proposes slots & books the viewing |
| 4 | Switch to **Owner** role | Add a property at `/owner/properties` |
| 5 | Go to a lead → **Analyze Call** | Upload audio → instant insights |
| 6 | Open **Audit page** | See every AI decision with full reasoning |

---

## 📊 Sample Conversations

| Scenario | User Message | Agent Response |
|---|---|---|
| Normal inquiry | "3-bed house in Austin under $500k" | Qualifies budget, shows listings, books viewing |
| Booking | "Can we tour Saturday?" | Proposes slots, confirms, creates appointment |
| Objection | "I'm also talking to another agency" | Offers free market analysis, highlights value |
| Handoff | "I want a human agent" | Transfers immediately, disables AI chat |
| Compliance | "I only want a white neighborhood" | Blocks with Fair Housing Act notice |

---

## 📈 Evaluation Metrics

- **Quality Score** — Evaluator agent rates each response 0–1 across: relevance, accuracy, compliance, progression, tone, actionability
- **Latency** — Sub-5s responses using sub-4B parameter models locally
- **Coverage** — 5+ test conversation flows: happy path, edge cases, failure scenarios

---

## 🔒 Responsible AI

| Concern | Approach |
|---|---|
| **Privacy** | Simulated data only; production would use encryption + GDPR/CCPA controls |
| **Bias** | Fair Housing Act checks (hard-coded rules + LLM detection) on every message |
| **Hallucination** | Responses grounded in vector store; evaluator flags low-confidence answers |
| **Auditability** | Full decision log: model, confidence, reasoning, timestamp — on every call |

---

## ⚠️ Known Limitations

- **Agent Handoff** — Simulated only; no live agent queue integration
- **Outbound Channels** — Email/SMS is mocked unless SendGrid/Twilio are configured
- **Calendar Auth** — Service account only; OAuth needed for per-user calendars
- **Voice at Scale** — Whisper runs locally; a hosted ASR service is recommended for production

---

## 👥 Team & Acknowledgements

Built in **24 hours** for the Build Challenge.

Powered by [Ollama](https://ollama.ai) · [ChromaDB](https://www.trychroma.com) · [FastAPI](https://fastapi.tiangolo.com) · [React](https://react.dev)

---

## 📝 License

MIT — use it, fork it, ship it.