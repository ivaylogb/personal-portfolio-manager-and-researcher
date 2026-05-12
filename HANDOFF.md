# Handoff — personal-portfolio-manager-and-researcher

This file is for whichever agent (or future-you) picks up this project
next. Read this first, then `README.md` for install/usage, then look at
the latest brief in `briefs/`.

---

## What this is

A daily earnings-event-driven equity research tool. Four layers:

1. **Daily collector** (`daily-collector/collect.py`) — pulls the earnings
   calendar, recent earnings results, transcripts (via Anthropic web_search
   to discover URLs + scraping), and 10-day price action for a watchlist.
   Writes a markdown brief to `briefs/YYYY-MM-DD-morning.md`.

2. **Synthesis** (`daily-collector/synthesize.py`) — appends an `Analysis`
   section to the brief. Calls Claude to surface cross-ticker themes,
   earnings-event setups, and open questions. Triggered by `--analyze`
   flag on the collector.

3. **Holdings-watch** (`holdings-watch/watch.py`) — agentic monitoring
   layer. Pulls SEC 8-K + Form 4 filings since last run + price triggers
   on held tickers. Writes structured markdown to `briefs/alerts/`.

4. **Daily-decisions** (`daily-decisions/decide.py`) — rules engine view.
   Loads `portfolio.yaml`, evaluates user-defined rules against current
   market context, produces a per-ticker decision view.

Plus two methodology skills (markdown-only, no code):
- **event-impact-skill** — past-event → price-move hypothesis generator
- **thesis-explorer** — investment-thesis landscape mapper

## Why it's structured this way (the swap-in pattern)

`config/data-sources.yaml` is the routing layer — it says which adapter
handles each data type, with fallback chain. `install-kit/mcp-config-template.json`
is the connection layer. Code (in `daily-collector/adapters/*.py`)
implements a Protocol per data type.

When paid creds land (Aiera transcripts, Daloopa fundamentals, FactSet,
S&P CIQ, AlphaSense — all stubbed), the workflow is: implement the
adapter, register it, change one line in `data-sources.yaml`. Code
unchanged. This was a deliberate architectural call early on.

## Capabilities (as built)

**Working:**
- Calendar fetch via yfinance (~40-60 tickers, ~40-50 sec)
- Transcript URL discovery via Claude + web_search (~70-90% hit rate for
  Motley Fool URLs)
- Transcript scraping for Motley Fool (~47-48k char clean pulls)
- Price action: 10-day windows, MultiIndex-safe
- Synthesis via Claude API
- SEC EDGAR adapter (requires `EDGAR_USER_AGENT` env var)
- Price-trigger detection (sigma + range break)
- Rules engine with 9 rule types
- Per-ticker daily decision view

**Known gaps:**
- Whisper IR-replay fallback exists but no automatic IR audio URL
  discovery is built (manual use only)
- Aiera adapter stubbed (will flip to primary when API key lands)
- Period inference (`adapters/calendar.py:_infer_period`) is
  calendar-FY only — companies with non-standard fiscal years (NVDA,
  AMAT, ORCL, CRM, ARM) will have wrong fiscal-quarter labels but the
  date is always authoritative.
- GitHub Actions cron not set up — currently manual local runs via
  `morning.sh`.

## How to run

```bash
# One-time setup
cp portfolio.example.yaml portfolio.yaml
cp watchlist.example.yaml watchlist.yaml
cp config/.env.example config/.env
# Edit portfolio.yaml + watchlist.yaml with your actual data
# Edit config/.env with your ANTHROPIC_API_KEY and EDGAR_USER_AGENT

# Daily run (all three pipelines)
./morning.sh

# Individual components
python3 daily-collector/collect.py --watchlist watchlist.yaml --output briefs/ --analyze
python3 holdings-watch/watch.py
python3 daily-decisions/decide.py
```

## Decisions made (with reasons)

- **Adapter Protocol pattern.** Avoids vendor lock-in to free sources.
  When paid providers land, single-line YAML change.

- **URL discovery in orchestrator, not adapters.** Earlier version had
  Fool index-page scraping in MotleyFool adapter — 0% success rate
  (lazy-loaded HTML). Moved discovery to orchestrator using web_search.

- **Whisper out of default fallback chain.** Adapter exists for manual
  use, but no automatic IR audio URL discovery means it never fires in
  the chain. Avoiding pretend-functionality.

- **Rules-based, not recommendation-based.** The engine evaluates
  user-defined conditions. It does not generate buy/sell calls. This is
  a deliberate design choice — see DISCLAIMER.md.

- **Real broker data trumps the framework.** No live market-data feed;
  the framework can't reliably report intraday or just-closed prices.
  Use your broker as the source of truth; use the framework to organize
  your thinking.

## File map (key files)

```
personal-portfolio-manager-and-researcher/
├── README.md                          architecture + install
├── HANDOFF.md                         this file
├── LICENSE                            MIT
├── DISCLAIMER.md                      not financial advice
├── SECURITY.md                        report vulnerabilities here
├── morning.sh                         daily run wrapper
├── requirements.txt
├── portfolio.example.yaml             schema demo (gitignore portfolio.yaml)
├── watchlist.example.yaml             starter (gitignore watchlist.yaml)
│
├── config/
│   ├── data-sources.yaml              routing — change to swap providers
│   └── .env.example                   secrets template
│
├── install-kit/
│   ├── install.md                     Claude Code plugin setup
│   └── mcp-config-template.json       MCP server config
│
├── lib/
│   ├── portfolio.py                   shared portfolio + rules loader
│   └── rules.py                       rules engine
│
├── daily-collector/
│   ├── collect.py                     orchestrator + URL discovery
│   ├── synthesize.py                  Claude analysis layer
│   ├── requirements.txt
│   ├── templates/morning_brief.md
│   └── adapters/                      prices / calendar / transcripts
│
├── holdings-watch/
│   ├── watch.py                       agentic monitor
│   ├── README.md
│   └── adapters/sec_edgar.py + price_triggers.py
│
├── daily-decisions/
│   ├── decide.py                      orchestrator
│   ├── RULES.md                       full rule catalog
│   └── STARTER_RULES.md               paste-ready rule patterns
│
├── event-impact-skill/
│   ├── SKILL.md                       methodology
│   ├── helpers.py                     pure-function math
│   └── examples/                      worked examples (populate locally)
│
├── thesis-explorer/
│   └── SKILL.md                       methodology-only skill
│
└── examples/                          worked methodology examples
    ├── sample-morning-brief.md
    ├── thesis-explorer-glass-for-chips.md
    ├── scenario-analysis-cerebras-ipo.md
    ├── supply-chain-deep-dive-cerebras.md
    └── social-signal-pressure-test-wyfi.md
```

## Tone preferences (if writing for yourself or an LLM operating this)

- Direct, evidence-based prose. No hedging, no filler.
- Lead with conviction; flag uncertainty cleanly when present.
- Don't generate buy/sell recommendations — the framework surfaces
  structure; the operator decides.
- Be honest about what the framework can vs. can't do. It is not a
  real-time market data feed. Trust the operator's broker over the
  framework's price snapshots.
