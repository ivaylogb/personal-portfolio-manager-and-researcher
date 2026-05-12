---
name: event-impact
description: "Past-event → price-move hypothesis generator for upcoming earnings or catalyst events. Use whenever the user asks for an earnings preview, event setup analysis, or 'what does X usually do after earnings' / 'how does Y trade into a print'. Pulls historical analogous events for the ticker plus sector peers, computes T-5/T-1/T+1/T+5/T+20 returns, clusters by setup conditions (own pre-runup, peer co-movement, surprise direction/magnitude), and synthesizes a probability-weighted scenario. Triggers on tickers with a known upcoming catalyst date — earnings, FDA decision, investor day, contract decision. Do NOT use for general 'should I buy X' questions or for tickers with no upcoming catalyst."
---

# event-impact skill

Use this skill when a **specific upcoming catalyst** (earnings, FDA decision,
investor day, contract decision, etc.) is being analyzed and the question is
"given the setup, what's the likely price reaction?"

This is **conditional** statistics — not "AMAT averages +2% on earnings,"
but "AMAT averages +X% on earnings *when peers ran +15% into the print*,"
which is a much sharper signal.

---

## Inputs

1. **Ticker** — the name catching the event (e.g. AMAT)
2. **Event date** — when the event hits (e.g. 2026-05-14)
3. **Event type** — `earnings | catalyst | other` (only `earnings` is fully
   automated in v1; others require manual analog selection)
4. **Optional: peer set** — list of tickers used for co-movement analysis. If
   not provided, the skill infers from the watchlist's group containing the
   ticker (e.g. AMAT → ai_capex_equipment → [TSM, ASML, LRCX, KLAC, ...])
5. **Optional: setup features** — explicitly named conditions to match on
   (e.g. "peer ran >15%", "ticker flat into print"). If not provided, the
   skill auto-extracts from current price action.

## Outputs

A structured hypothesis with:

1. **Current setup snapshot** — quantified pre-event price action for the
   ticker and its peers
2. **Historical analog count** — how many past events match the current
   setup (n)
3. **T+1 reaction distribution** — mean, median, p25, p75, win rate
4. **T+5 and T+20 drift distributions** — does the initial move tend to
   persist or reverse?
5. **Notable analogs** — top 3-5 historical instances most similar to
   today's setup, with one-line context for each
6. **Probability-weighted scenarios** — bull / base / bear with explicit
   conditioning ("If beat ≥10%: T+1 historically averaged +X%; if
   beat <10%: averaged -Y%")
7. **Confidence** — explicitly low/med/high based on analog count, setup
   distinctness, and data-quality caveats

---

## Methodology (the actual procedure)

### Step 1 — define the event window

For an event on date T:

- **Pre-event run-up:** return from T-21 close to T-1 close (one month
  pre-event). Captures positioning into the print.
- **Reaction:** return from T-1 close to T+1 close. The market's immediate
  reading.
- **Short drift:** return from T+1 close to T+5 close. Confirmation or fade.
- **Long drift:** return from T+1 close to T+20 close. Conviction-test.

For BMO (before market open) earnings, T+1 = same day's close. For AMC
(after market close), T+1 = next trading day's close. The
`adapters/calendar.py` field `time_of_day` carries this.

### Step 2 — gather historical events for the ticker

Use `helpers.historical_event_dates(ticker, kind="earnings")` to get all
prior earnings dates with their actual vs expected EPS. yfinance covers
the last ~8-12 quarters reliably; older history requires a paid source.
Fewer than 8 events = explicit `confidence: low`.

### Step 3 — gather peer history for the same windows

For each peer in the peer set, compute their pre-event run-up (T-21 to T-1)
where T is the *target ticker's* event date. This tells you whether the
group was running into each historical print.

### Step 4 — characterize each historical event with setup features

For each historical event, compute:

- `pre_runup_bucket`: bearish (<-5%), neutral (-5% to +5%), bullish (5-15%),
  euphoric (>15%)
- `peer_runup_bucket`: same buckets, applied to the average peer pre-runup
- `surprise_direction`: beat | miss | inline (|surprise| < 1%)
- `surprise_magnitude`: small (1-5%), medium (5-15%), large (>15%) — by
  absolute % surprise on EPS

### Step 5 — find analogs to current setup

Compute the same setup features for the **upcoming** event using current
prices (and any consensus estimate). Filter historical events to those
matching on `pre_runup_bucket` AND `peer_runup_bucket`. Don't condition on
surprise direction (it's unknown for the upcoming event).

If fewer than 3 strict matches: relax to `pre_runup_bucket` only. If still
fewer than 3: report `confidence: low` with the unfiltered base rates.

### Step 6 — summarize the analog cluster

For the matched analogs, compute:

- `n_analogs`
- `t_plus_1`: {mean, median, p25, p75, win_rate (% > 0)}
- `t_plus_5`: same
- `t_plus_20`: same
- `surprise_split`: among analogs, what % beat / miss / in-line and what
  was the avg T+1 in each (this powers the bull/base/bear scenarios)

### Step 7 — write the hypothesis

Use the cluster summary plus the upcoming-event setup to write the output.
Be explicit about:

- Which setup features matched
- How many analogs
- Where the analog set is thin (n < 5 → flag prominently)
- The dominant outcome and its driver

---

## Helper functions (`helpers.py`)

```python
from event_impact_skill.helpers import (
    event_window_returns,        # ticker, T -> {pre_runup, reaction, short_drift, long_drift}
    historical_event_dates,      # ticker -> [(date, actual_eps, est_eps), ...]
    peer_runup,                  # peer_tickers, T, window=21 -> avg pre-runup
    bucket_runup,                # float -> "bearish"|"neutral"|"bullish"|"euphoric"
    cluster_by_setup,            # events list -> dict[bucket_key, list of events]
    summarize_returns,           # list of returns -> {mean, median, p25, p75, win_rate}
    infer_peers_from_watchlist,  # ticker, watchlist_path -> [peer tickers]
)
```

All helpers are pure functions; the orchestration lives in this file (as
prose Claude follows).

---

## Caveats — be honest about these in every output

1. **Sample size is small.** 8-12 quarters per ticker minus filters
   commonly leaves <5 analogs. Report n explicitly.
2. **Surprise field comes from yfinance** which mixes GAAP vs adjusted
   inconsistently for utilities. For non-utility tickers it's usually fine.
   When the calculated surprise looks suspicious (>30% or so), flag it as
   "yfinance surprise; verify against company adjusted figures."
3. **Peer co-movement is a correlated regressor with market beta** — be
   careful not to claim causal information. The skill reports
   *conditional descriptive* statistics, not causal estimates.
4. **Survivorship / regime changes** — historical earnings reactions in
   2020-2022 (COVID, ZIRP) may not generalize to 2026. Flag if analogs
   cluster in a single regime.
5. **Pre-revenue speculative names** (OKLO, RGTI, IONQ) have effectively
   no useful EPS-based history; for these, the skill should fall back to
   "binary qualitative event" framing rather than EPS-conditional stats.

---

## Composition with other skills

- **`/morning-note`** can call into this for any upcoming-earnings ticker
  in the brief
- **`/catalysts`** uses event-impact for catalyst calendar items, not just
  earnings (manual analog set required)
- **holdings-watch** can invoke this on price-trigger alerts when an
  earnings date is within 14 days

---

## Output template (markdown)

```markdown
# {TICKER} {EVENT_TYPE} setup — {EVENT_DATE}

_Generated by event-impact-skill_

## Current setup
- Pre-event run-up (T-21→T-1): {value}% → {bucket}
- Peer pre-runup (avg of {N} peers): {value}% → {bucket}
- Peer set used: {ticker_list}
- Consensus: ${EPS_est}

## Analog cluster
- Matched {N_analogs} historical events (filter: {filter_description})
- Total ticker history available: {N_total}
- Confidence: {low|med|high}

## Distributions
| Window | Mean | Median | P25 | P75 | Win rate |
| --- | --- | --- | --- | --- | --- |
| T+1   | ... | ... | ... | ... | ... |
| T+5   | ... | ... | ... | ... | ... |
| T+20  | ... | ... | ... | ... | ... |

## Surprise-conditional scenarios
- **If beat ≥{X}% (n={M}):** T+1 avg {Y}%, T+20 avg {Z}%
- **If miss (n={M}):** T+1 avg {Y}%, T+20 avg {Z}%
- **If in-line (n={M}):** T+1 avg {Y}%, T+20 avg {Z}%

## Notable analogs
1. {Date} — {description in one line}
2. ...

## Caveats
- {data quality}
- {sample size}
- {regime}
```
