-- Axiom Invest — Supabase schema (run this in the Supabase SQL editor)
-- Mirrors spec section 9, plus tables for the extra features chosen for
-- this build (accounts/brokerage source tracking, godfather tracker,
-- investment journal). auth.users is managed by Supabase Auth already;
-- public.users below stores app-specific profile fields keyed to the same id.

create extension if not exists "pgcrypto";

-- ── Users (app profile, 1:1 with auth.users) ─────────────────────────────
create table if not exists public.users (
  id uuid primary key references auth.users(id) on delete cascade,
  name text not null,
  email text unique not null,
  country text not null check (country in ('CA', 'US')),
  email_verified boolean default false,
  onboarding_done boolean default false,
  investment_experience text, -- beginner | intermediate | advanced (denormalized for fast prompt lookups)
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ── Investment profile (onboarding questionnaire) ────────────────────────
create table if not exists public.investment_profiles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references public.users(id) on delete cascade unique,
  experience_level text,        -- beginner | intermediate | advanced
  risk_tolerance text,          -- conservative | balanced | growth | aggressive
  investment_goal text,         -- long_term_growth | dividend | safe_wealth | aggressive | learning
  time_horizon text,             -- under_1yr | 1_3yr | 3_5yr | 5_plus_yr
  monthly_contribution integer,
  preferred_assets text[],       -- stocks | etfs | both
  restricted_industries text[],
  loss_scenario_answer text,     -- A | B | C | D
  profile_complete boolean default false,
  onboarding_step integer default 0, -- resume point for partial completion (spec 8.2)
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ── Brokerage accounts (source of holdings) ──────────────────────────────
-- source = 'manual' works for every broker today. 'ibkr' and 'questrade' sync
-- automatically via their real free APIs when the user supplies credentials.
-- 'wealthsimple' | 'robinhood' | 'schwab' | 'fidelity' are recorded as labels
-- only — no live sync exists for these without a paid aggregator (SnapTrade)
-- or an unofficial/ToS-violating client, neither of which this build uses.
create table if not exists public.accounts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references public.users(id) on delete cascade,
  source text not null check (source in ('manual', 'ibkr', 'questrade', 'wealthsimple', 'robinhood', 'schwab', 'fidelity')),
  label text not null,           -- user-facing name, e.g. "My TFSA"
  sync_enabled boolean default false,
  last_synced_at timestamptz,
  created_at timestamptz default now()
);

-- ── Holdings (manual or synced) ───────────────────────────────────────────
create table if not exists public.holdings (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references public.users(id) on delete cascade,
  account_id uuid references public.accounts(id) on delete cascade,
  ticker text not null,
  quantity numeric(14, 4) not null check (quantity > 0),
  avg_price numeric(12, 4) not null,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- ── Stock snapshots (cache of provider data for history/audit) ──────────
create table if not exists public.stock_snapshots (
  id uuid primary key default gen_random_uuid(),
  ticker text not null,
  exchange text,
  price numeric(12, 4),
  currency text default 'USD',
  market_cap bigint,
  pe_ratio numeric(8, 2),
  dividend_yield numeric(6, 4),
  revenue_growth numeric(6, 4),
  profit_margin numeric(6, 4),
  sector text,
  country text,
  provider text,
  snapshot_time timestamptz not null default now(),
  unique (ticker, snapshot_time)
);

-- ── Watchlist ─────────────────────────────────────────────────────────────
create table if not exists public.watchlist (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references public.users(id) on delete cascade,
  ticker text not null,
  note text,
  created_at timestamptz default now(),
  unique (user_id, ticker)
);

-- ── AI insights (saved research cards) ────────────────────────────────────
create table if not exists public.ai_insights (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references public.users(id) on delete cascade,
  kind text not null check (kind in ('portfolio_analysis', 'idea', 'stock_analysis', 'news', 'earnings', 'godfather_move')),
  ticker text,                   -- null for portfolio-level insights
  confidence text check (confidence in ('high', 'medium', 'low')),
  content jsonb not null,        -- validated AI output (see ai_engine.py)
  status text default 'active' check (status in ('active', 'saved', 'dismissed', 'simulated')),
  created_at timestamptz default now()
);

-- ── Investment journal ────────────────────────────────────────────────────
create table if not exists public.journal_entries (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references public.users(id) on delete cascade,
  ticker text not null,
  action text not null check (action in ('buy', 'sell', 'watch')),
  reasons text[] not null,       -- e.g. ["Cloud growth", "AI expansion", "Long-term conviction"]
  notes text,
  entry_price numeric(12, 4),
  created_at timestamptz default now(),
  last_reviewed_at timestamptz,
  last_review_verdict text,      -- AI's most recent "thesis still valid / weakened" summary
  last_review_content jsonb
);

-- ── Godfather Tracker: notable investors + their disclosed 13F holdings ──
create table if not exists public.tracked_investors (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,      -- "Warren Buffett", "Michael Burry", ...
  entity_name text not null,      -- "Berkshire Hathaway Inc", "Scion Asset Management", ...
  cik text not null unique        -- SEC EDGAR CIK number
);

create table if not exists public.investor_holdings_snapshot (
  id uuid primary key default gen_random_uuid(),
  investor_id uuid references public.tracked_investors(id) on delete cascade,
  ticker text not null,
  cusip text,
  shares bigint not null,
  value_usd bigint,
  filing_period date not null,    -- 13F reporting period end date
  filed_at timestamptz,
  created_at timestamptz default now(),
  unique (investor_id, ticker, filing_period)
);

-- ── Paper trading (spec section 7) ────────────────────────────────────────
create table if not exists public.paper_accounts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references public.users(id) on delete cascade unique,
  virtual_cash_cad numeric(14, 2) default 100000.00,
  created_at timestamptz default now()
);

create table if not exists public.paper_trades (
  id uuid primary key default gen_random_uuid(),
  account_id uuid references public.paper_accounts(id) on delete cascade,
  ticker text not null,
  action text not null check (action in ('buy', 'sell')),
  quantity integer not null check (quantity > 0),
  price_at_trade numeric(12, 4) not null,
  total_value numeric(14, 2) not null,
  trade_reason text,
  created_at timestamptz default now()
);

create table if not exists public.paper_positions (
  id uuid primary key default gen_random_uuid(),
  account_id uuid references public.paper_accounts(id) on delete cascade,
  ticker text not null,
  quantity_held integer not null default 0,
  avg_cost numeric(12, 4),
  unique (account_id, ticker)
);

-- ── Row Level Security ────────────────────────────────────────────────────
alter table public.users enable row level security;
alter table public.investment_profiles enable row level security;
alter table public.accounts enable row level security;
alter table public.holdings enable row level security;
alter table public.watchlist enable row level security;
alter table public.ai_insights enable row level security;
alter table public.journal_entries enable row level security;
alter table public.paper_accounts enable row level security;
alter table public.paper_trades enable row level security;
alter table public.paper_positions enable row level security;
-- stock_snapshots and tracked_investors/investor_holdings_snapshot are shared
-- reference data, not user-scoped — read-only to all authenticated users,
-- writes only via the service_role key from backend ingest jobs.
alter table public.stock_snapshots enable row level security;
alter table public.tracked_investors enable row level security;
alter table public.investor_holdings_snapshot enable row level security;

create policy user_isolation on public.users for all using (auth.uid() = id);
create policy user_isolation on public.investment_profiles for all using (auth.uid() = user_id);
create policy user_isolation on public.accounts for all using (auth.uid() = user_id);
create policy user_isolation on public.holdings for all using (auth.uid() = user_id);
create policy user_isolation on public.watchlist for all using (auth.uid() = user_id);
create policy user_isolation on public.ai_insights for all using (auth.uid() = user_id);
create policy user_isolation on public.journal_entries for all using (auth.uid() = user_id);
create policy user_isolation on public.paper_accounts for all using (auth.uid() = user_id);
create policy user_isolation on public.paper_trades for all using (
  auth.uid() = (select user_id from public.paper_accounts where id = account_id)
);
create policy user_isolation on public.paper_positions for all using (
  auth.uid() = (select user_id from public.paper_accounts where id = account_id)
);

create policy public_read on public.stock_snapshots for select using (true);
create policy public_read on public.tracked_investors for select using (true);
create policy public_read on public.investor_holdings_snapshot for select using (true);

-- Seed the five tracked investors (Godfather Tracker). CIKs are the real SEC
-- EDGAR filer IDs for each entity's 13F filings.
insert into public.tracked_investors (name, entity_name, cik) values
  ('Warren Buffett', 'Berkshire Hathaway Inc', '0001067983'),
  ('Michael Burry', 'Scion Asset Management LLC', '0001649339'),
  ('Bill Ackman', 'Pershing Square Capital Management LP', '0001336528'),
  ('Cathie Wood', 'ARK Investment Management LLC', '0001697748'),
  ('Ray Dalio', 'Bridgewater Associates LP', '0001350694')
on conflict (name) do nothing;
