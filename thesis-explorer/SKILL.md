---
name: thesis-explorer
description: "Investment-thesis landscape mapper. Use when the user has a thesis or theme (e.g. 'glassing for AI supply chain', 'reshoring beneficiaries', 'speed-to-power for hyperscalers') and wants to identify the investable players. Maps the value chain end-to-end, enumerates companies in each layer with positioning notes (pure-play vs diversified, customer concentration, technology moat), and narrows to a 5-10 name shortlist with thesis bullets. Use when the question is 'who benefits from X' or 'what's the right exposure to thesis Y'. Do NOT use for single-name due diligence (use /thesis or /earnings instead) or for screen-style 'find me cheap stocks' (use a screener)."
---

# thesis-explorer skill

Use this skill when the user has a **thesis or theme** and wants to know
**who to invest in**. The output is a value-chain map plus an investable
shortlist, not a single-name deep-dive.

This is **methodology-only** — no Python helpers. The skill drives Claude
through web search + watchlist intersection + structured analysis.

---

## Inputs

1. **Thesis statement** — what's the driver? Be precise.
   - Good: "Cooling capex for AI datacenters: liquid cooling adoption
     accelerates as rack power densities cross 100kW/rack; who supplies the
     full stack from cold plates to CDU to rejection?"
   - Weak: "AI cooling is hot right now"

2. **Time horizon** — 6mo / 12mo / 3yr+ ?
   - 6mo: focus on companies with imminent earnings catalysts
   - 12mo: focus on companies in active capex cycles
   - 3yr+: focus on structural beneficiaries; tolerate higher multiples

3. **Constraints** (optional but useful):
   - Market cap floor (e.g. ">$2B for liquidity")
   - Geography (US-listed only?)
   - Existing portfolio overlap to avoid (read from `portfolio.yaml`)
   - Excluded sectors (e.g. NU restriction is in `watchlist.yaml.excluded`)

## Outputs

A markdown report with five sections:

1. **Thesis restatement** — Claude's understanding of the driver, in one
   crisp paragraph. If this is wrong, the analysis is wrong; the user
   should correct here.

2. **Value-chain map** — the layers from upstream raw inputs to end-customer
   delivery, named explicitly. For "AI cooling" example:
   - Heat-transfer fluids (3M, Solvay, Chemours)
   - Cold plates / direct-to-chip (Asetek, Boyd, CoolIT, Vertiv)
   - CDU (cooling distribution units) (Vertiv, Schneider, Nvent, Boyd)
   - Rejection (CRAH, dry coolers, evap towers) (Trane, Munters, Carrier, Lennox)
   - Adjacent: power infrastructure (Eaton, Vertiv), monitoring (Schneider EcoStruxure)

3. **Player table** — for each named company, columns:
   | Ticker | Layer | Exposure | Pure-play? | Top customer concentration | Moat | Notes |
   - Exposure: estimated % of revenue from this thesis (1 / 2 / 3 / 4 buckets:
     <10%, 10-30%, 30-60%, >60%)
   - Pure-play?: yes / no (binary)
   - Customer concentration: top-3 customers as % of revenue, if disclosed
   - Moat: technology / scale / regulatory / switching cost / none
   - Notes: 1-2 lines on why-now or risk

4. **Shortlist (5-10 names)** — ranked by thesis-fit + investability. Each
   gets a 2-3 sentence bull case + the single biggest counter.

5. **Watchlist diff** — which shortlist names are already in
   `watchlist.yaml`, and which would be additions worth tracking.
   Suggest the watchlist group they'd belong to.

---

## Methodology (the actual procedure)

### Step 1 — restate the thesis precisely

Read the user's prompt. If the thesis is vague, ask ONE clarifying question
(via AskUserQuestion if available) before proceeding. Specifically clarify:
- What's the *new* development driving the thesis? (Innovation, regulation,
  cost curve, demand shift, etc.)
- What's the *time-to-monetization* — already in numbers, or speculative?

Then write a restatement in your own words. The user can correct it.

### Step 2 — map the value chain

Web-search the thesis to get the basic landscape. Look for:
- Industry primers and analyst initiation reports
- Trade publications (data center: SemiAnalysis, Light Reading; energy:
  S&P Global; specialty chemicals: ICIS)
- Recent strategic announcements (M&A, partnerships, expansions)

Build the layer list. Be deliberate about granularity — 4-6 layers is
typically right; 10+ usually means you're listing tickers, not layers.

### Step 3 — enumerate players per layer

For each layer, web-search to identify:
- Public companies playing in that layer
- Private companies (note them — relevant for partnership/M&A flow)
- International players (note jurisdiction risk)

Don't pre-filter on market cap; you'll filter in Step 4. Cast wide.

### Step 4 — assess each player

For each PUBLIC ticker:
- Look up basic financials (revenue, market cap, growth) via web search
  if not in user's data
- Estimate thesis exposure (% of revenue from the relevant business line)
- Note customer concentration (often disclosed in 10-K risk factors)
- Identify moat type (or its absence)

For diversified mega-caps (AAPL, MSFT, etc.) participating peripherally:
note their exposure but de-emphasize them — they're not actionable plays
on the thesis.

### Step 5 — rank and shortlist

Score each ticker on:
- Thesis exposure (higher = better, all else equal)
- Quality of business (margins, returns on capital, balance sheet)
- Valuation reasonableness for the growth on offer
- Catalyst proximity (earnings date, contract milestones, FDA decisions)

Top 5-10 = shortlist. Don't pad to a specific number — if only 3 names
are credible, say 3.

### Step 6 — write the bull case + biggest counter

For each shortlist name:
- 2-3 sentences on why this name captures the thesis
- ONE sentence on the biggest counter-argument (not a vague risk —
  the specific thing that would invalidate the bull case)

### Step 7 — diff against watchlist

Read `watchlist.yaml`. Mark which shortlist names are already tracked,
which are new. Suggest the watchlist group for any new additions.

If the thesis identifies a layer that's entirely missing from the
watchlist (e.g. "cooling" wasn't there at all), call that out — the
watchlist may need a new group.

---

## Honest limits

1. **Web search ≠ proprietary research.** Output quality is bounded by
   what's freely available. AlphaSense / S&P CIQ / FactSet would let you
   pull analyst consensus on revenue mix and customer concentration far
   more reliably. Without them, the exposure estimates are educated
   guesses, not fact.

2. **Bias toward US-listed.** Web search defaults to US-financial-press
   coverage. International players (Japanese, Taiwanese, European
   specialty names) are often under-represented in output. If the thesis
   has heavy international exposure (Japan tooling, Taiwanese semis),
   explicitly search Nikkei Asia, Reuters Asia, etc.

3. **Time-sensitive theses degrade fast.** A thesis-explorer report from
   3 months ago is stale on player positioning, M&A status, and customer
   relationships. Re-run quarterly for active theses.

4. **Don't make buy/sell recommendations.** Surface structure and let the
   user decide. Output framing should be "X is well-positioned because
   Y," not "buy X."

---

## Composition with the rest of the project

- **Input:** thesis from chat. Optional context from `watchlist.yaml`,
  `portfolio.yaml`.
- **Output:** markdown report saved to `briefs/themes/{slug}-{date}.md`
  (e.g. `briefs/themes/ai-cooling-2026-05-09.md`).
- **Hand-off:** the shortlist becomes input to:
  - `event-impact-skill` for any names with upcoming catalysts
  - `holdings-watch` (after you take positions) for ongoing monitoring
  - `daily-collector` watchlist additions for daily tracking

---

## Output template

```markdown
# Thesis: {one-line statement} — {date}

_Generated by thesis-explorer_

## Thesis restatement

{2-4 sentences. The driver, what's changing, time-to-monetization.}

## Value chain

1. **{Layer 1 name}** — {one-line description}
2. **{Layer 2 name}** — ...
...

## Players by layer

### {Layer 1}
| Ticker | Exposure | Pure-play | Concentration | Moat | Notes |
| --- | --- | --- | --- | --- | --- |
| ... |

### {Layer 2}
...

## Shortlist (ranked)

### 1. {TICKER} — {one-line summary}
- Thesis fit: {bullets}
- Bull case: {2-3 sentences}
- Biggest counter: {1 sentence}

### 2. {TICKER} — ...

## Watchlist diff

**Already tracked:** {list}
**Suggested additions:** {list with proposed groups}
**Possible new group:** {if applicable}

## Sources used
- {URL 1}
- {URL 2}
- ...

## Confidence

{low / med / high}, with one-line justification anchored in: number of
public players found, freshness of available data, depth of analyst
coverage, presence/absence of paid-source corroboration.
```
