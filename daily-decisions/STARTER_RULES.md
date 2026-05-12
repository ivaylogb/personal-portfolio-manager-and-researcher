# Starter rules pack

Sensible defaults you can paste straight into `portfolio.yaml` (under
each ticker's `rules:` field). Edit the prices to match your reading
of fair value / current setup. The point isn't to use these literally —
it's to bootstrap the file so the decision view does something useful
on Day 1, then you replace them as your reads sharpen.

**How to apply:** find the ticker in `portfolio.yaml`, expand its
compact one-line form into multi-line, paste the rules block, edit
prices. Like:

```yaml
# Before (one-liner)
- { ticker: CEG  , thesis_tag: power_nuclear, kind: stock }

# After
- ticker: CEG
  thesis_tag: power_nuclear
  kind: stock
  rules:
    - { type: catalyst_proximity, days: 7,  notes: "Earnings within a week" }
    - { type: enter_if_drop_pct,  drop_pct: -10, on_no_news: true,
        notes: "Buy a dip if it's pure noise" }
```

---

## Universal earnings flags

For tickers with upcoming prints, you almost always want a heads-up. Add
this to **every** ticker you actually care about (held + actively watching):

```yaml
- { type: catalyst_proximity, days: 7,  notes: "Earnings this week — review setup" }
```

Optionally a wider 14-day "start thinking" flag:

```yaml
- { type: catalyst_proximity, days: 14, notes: "Earnings two weeks out — start positioning" }
```

---

## ai_compute_silicon — NVDA, AVGO, AMD, MRVL, ARM, INTC

Volatility is high, earnings are massive catalysts, peer co-movement is real.

**Watch-only (no position yet):**
```yaml
rules:
  - { type: enter_if_drop_pct, drop_pct: -8, on_no_news: true,
      notes: "Buy noise pullbacks (>8% on no news)" }
  - { type: catalyst_proximity, days: 7, notes: "Earnings setup review" }
```

**Held (e.g. NVDA core position):**
```yaml
rules:
  - { type: trim_if_above_pct, pct_from_cost: 100, notes: "Trim 25% on a double" }
  - { type: exit_if_below,     price: <your stop>, notes: "25-30% drawdown stop" }
  - { type: unusual_8k,        severity: high, notes: "CEO/CFO change, mega-deal" }
  - { type: catalyst_proximity, days: 7,  notes: "Print review" }
```

---

## ai_capex_equipment — TSM, ASML, AMAT, LRCX, KLAC, AMKR, ALAB, CRDO, ONTO

These move on the same WFE/HBM cycle. Big peer correlation pre-print
(see AMAT setup discussion in HANDOFF). Earnings reactions are the dominant
return driver.

**Watch-only:**
```yaml
rules:
  - { type: enter_if_drop_pct, drop_pct: -10, on_no_news: true,
      notes: "Cycle-fear pullback entry" }
  - { type: catalyst_proximity, days: 14, notes: "Two-week heads-up" }
```

**Held (e.g. AMAT into 5/14):**
```yaml
rules:
  - { type: trim_if_above,     price: <pre-print high + 5%>, notes: "Trim if it gaps higher into print" }
  - { type: catalyst_proximity, days: 7, notes: "Use event-impact-skill before the print" }
```

---

## ai_memory_storage — MU, SNDK, WDC

Memory cycle is parabolic right now (per morning brief: MU +44%, SNDK +47%
over 10 days). Late-cycle behavior — risk of mean reversion is rising.

```yaml
rules:
  # If you're long: lock in some
  - { type: trim_if_above_pct, pct_from_cost: 50,  notes: "Trim 25% on +50%" }
  - { type: trim_if_above_pct, pct_from_cost: 100, notes: "Trim more on +100%" }
  - { type: catalyst_proximity, days: 7, notes: "Memory cycle prints are violent" }
```

---

## ai_networking_optical — ANET, CIEN, COHR, LITE, GLW

GLW dispersion is the standout (per brief: +23% with no peer co-movement).
For watching:

```yaml
rules:
  - { type: enter_if_drop_pct, drop_pct: -8, on_no_news: true,
      notes: "Pullback entry; thesis = AI fabric buildout" }
  - { type: catalyst_proximity, days: 7, notes: "Earnings review" }
```

---

## ai_datacenter_physical — VRT, ETN, GEV, DLR

These are the picks-and-shovels names. Less news-volatile but still worth
catalyst flags.

```yaml
rules:
  - { type: enter_if_drop_pct, drop_pct: -7, on_no_news: true, notes: "Pullback entry" }
  - { type: catalyst_proximity, days: 7, notes: "Earnings review" }
```

---

## power_nuclear — CEG, VST, TLN, NEE, BWXT, OKLO, CCJ

Group hasn't ripped on the 10-day window per the morning brief. CEG prints
Monday (5/11). VST already printed (covered by VST → CEG read-through).

**CEG (watching, leaning toward entry on weakness):**
```yaml
rules:
  - { type: catalyst_proximity, days: 1, notes: "Print Monday BMO" }
  - { type: enter_if_below, price: 280.00, notes: "Enter on weakness toward 200d MA" }
  - { type: enter_if_drop_pct, drop_pct: -7, on_no_news: true,
      notes: "Buy a noise dip post-print" }
```

**OKLO/RGTI (binary speculative):**
```yaml
rules:
  - { type: catalyst_proximity, days: 14, notes: "Pre-revenue: it's all qualitative" }
  - type: manual_review_if
    condition: "NRC licensing milestone, customer LOI, government contract"
    notes: "Re-read thesis on any catalyst"
```

---

## ai_software — PLTR, SNOW, DDOG, MDB

DDOG just printed (+49% on the report). High earnings beta on these.

```yaml
rules:
  - { type: trim_if_above_pct, pct_from_cost: 50, notes: "Trim 25% on +50% post-print rip" }
  - { type: enter_if_drop_pct, drop_pct: -10, on_no_news: true, notes: "Cycle-fear dips" }
  - { type: catalyst_proximity, days: 7, notes: "SaaS multiples whip on prints" }
```

---

## saas_comeback — NOW, ORCL, CRM, TEAM, WDAY, ADBE, INTU

ORCL and TEAM ran +20% / +30% on 10-day. Mature SaaS — multiples expansion
trade.

```yaml
rules:
  - { type: enter_if_drop_pct, drop_pct: -8, on_no_news: true, notes: "Multiple-compression dip" }
  - { type: catalyst_proximity, days: 7, notes: "Earnings review" }
```

---

## cyber_security — CRWD, PANW, NET, ZS, S, OKTA, FTNT

NET's the layoff-dip example. Defensive growth — pullbacks tend to be bought.

**Held (e.g. NET):**
```yaml
rules:
  - { type: add_if_below, price: 65.00, notes: "Add half-position on further weakness" }
  - { type: trim_if_above_pct, pct_from_cost: 100, notes: "Trim on a double" }
  - { type: exit_if_below, price: 50.00, notes: "Stop on thesis break" }
  - { type: unusual_8k, severity: high, notes: "CEO change / further layoffs / restatement" }
  - { type: catalyst_proximity, days: 7, notes: "Earnings review" }
```

**Watching:**
```yaml
rules:
  - { type: enter_if_drop_pct, drop_pct: -10, on_no_news: true, notes: "Buy noise dips" }
  - { type: catalyst_proximity, days: 7, notes: "Earnings review" }
```

---

## megacap_tech — MSFT, GOOGL, META, AMZN, AAPL, TSLA

Less alpha here on individual rules — they're whole-market beta. Use sparingly.

```yaml
rules:
  - { type: catalyst_proximity, days: 7, notes: "Megacap prints set the tape" }
  - { type: unusual_8k, severity: high, notes: "Major guidance / management change" }
```

---

## macro_etfs — SPY, QQQ, SMH, URA, IWM, XLF

ETFs only support price-action rules (no earnings, no 8-Ks). Useful as
hedge/sector triggers.

```yaml
rules:
  - { type: enter_if_drop_pct, drop_pct: -7, notes: "Hedge add on broad drawdown" }
```

---

## speculative_quantum — IONQ, RGTI

Pure narrative. Catalyst-flag only.

```yaml
rules:
  - { type: catalyst_proximity, days: 14, notes: "Binary news event likely" }
  - type: manual_review_if
    condition: "New government / enterprise contract or roadmap milestone"
    notes: "Asymmetric catalyst — re-read thesis"
```

---

## Quick-start: minimal rules everyone should have

If you just want **something** in there before tomorrow morning, add this
to NET, VST, NVDA, CEG, AMAT (the names with prints/news this week):

```yaml
rules:
  - { type: catalyst_proximity, days: 7, notes: "Print review trigger" }
```

That alone will surface CEG (Monday), AMAT (Wednesday), and any held
position with earnings within a week. Iterate from there.
