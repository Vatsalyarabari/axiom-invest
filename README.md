# Axiom Invest — MVP

AI-powered portfolio intelligence, before you trade. Built from
`Axiom_Invest_Refined_Spec_v1.1.docx` plus the feature brainstorm in this
project, adjusted per the decisions made in chat:

- **AI output style:** compliant research framing (no direct buy/sell calls,
  no price predictions) — enforced in code by `backend/app/services/ai_engine.py`.
- **AI engine:** your local Ollama fine-tune (`stock-advisor`), not a paid API.
- **Backend/auth:** real Supabase project (you'll need to create one — see below).
- **Brokerage connections:** manual holdings entry works for all 6 brokers
  today. IBKR and Questrade also support live sync (real free APIs). Wealthsimple,
  Robinhood (stocks), Schwab, and Fidelity have no usable public API without a
  paid aggregator (SnapTrade) or an unofficial/ToS-violating client — neither
  is used here.

## What's built

| Feature | Status |
|---|---|
| Brokerage aggregation (manual + IBKR/Questrade sync) | Working |
| AI financial advisor (portfolio-aware chat/analysis) | Working |
| Watchlist intelligence ("why did this move") | Working |
| Investment thesis pages (bull/bear/fair value) | Working |
| Godfather Tracker (real SEC 13F data, 5 investors) | Working |
| Portfolio health score (diversification/risk/concentration) | Working |
| AI news feed relevance | Working |
| Earnings assistant (beat/miss + summary) | Working |
| Portfolio simulation ("what if I bought $X") | Working |
| Investment journal + thesis recheck | Working |
| Paper trading ($100k CAD virtual account) | Working |

## 1. Create your Supabase project

1. Go to https://supabase.com, create a free project.
2. In the SQL editor, run `backend/supabase/schema.sql` (creates all tables, RLS policies, and seeds the 5 tracked investors).
3. Go to Settings > API. Copy the Project URL, `anon` public key, and `service_role` key.

## 2. Backend setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
cp .env.example .env           # fill in your Supabase values
uvicorn app.main:app --reload --port 8000
```

Visit http://localhost:8000/docs for the interactive API reference.

**Ollama**: make sure your existing `stock-advisor` model (from the StockAdvisor
project) is running — `ollama run stock-advisor` should work before you start
the backend. Set `OLLAMA_MODEL` in `.env` if you named it differently.

**Real brokerage sync (optional):**
- **IBKR**: download & run the Client Portal Gateway on this same machine,
  log in once at https://localhost:5000. No API key needed.
- **Questrade**: API Centre > register a personal app > generate a manual
  authorization token. Put it in `.env` as `QUESTRADE_REFRESH_TOKEN`.
- Everything else: add holdings manually on the Holdings page — this works
  today for every broker, no setup required.

## 3. Frontend setup

```bash
cd frontend
npm install
cp .env.local.example .env.local   # fill in your Supabase URL + anon key
npm run dev
```

Visit http://localhost:3000.

## Architecture notes

- **Compliance guardrails live in one place**: `backend/app/services/ai_engine.py`.
  Every AI-touching route goes through `generate_json()`, which enforces the
  banned-phrase list and mandatory disclaimer from the spec (section 6) before
  anything is saved or returned. If you ever swap in a bigger model, this
  validator is still the actual enforcement layer, not just a backstop.
- **Market data is abstracted** (`backend/app/market_data/`) so you can add a
  paid provider (Finnhub, Polygon) later by writing one new adapter class and
  changing `MARKET_DATA_PROVIDER` in `.env` — no route changes needed.
- **Rate limiting** uses an in-memory limiter (`slowapi`) for this MVP —
  fine for one process. Swap to a `redis://` storage URI in
  `backend/app/deps.py` before running multiple backend workers.
- **`stock_advisor.py`'s bug** (crashed on `TypeError: '<' not supported
  between 'str' and 'int'` from yfinance returning strings for some numeric
  fields) is fixed at the source here — see `safe_num()` in
  `backend/app/market_data/base.py`, used everywhere a provider field is
  used in a comparison.

## Known gaps / what's genuinely not done

- No real Supabase project is created — you need to do that (step 1 above).
- No Redis — rate limiting and caching are in-memory only (fine for single-user local use).
- Godfather Tracker 13F sync is triggered manually per investor; a real
  deployment would run this as a quarterly scheduled job.
- Wealthsimple/Robinhood/Schwab/Fidelity have no live sync — manual entry only.
- No mobile testing has been done (spec's 375px no-horizontal-scroll checklist item).
- No Canadian securities lawyer has reviewed the disclaimer text — the spec
  explicitly flags this as required before public launch.
