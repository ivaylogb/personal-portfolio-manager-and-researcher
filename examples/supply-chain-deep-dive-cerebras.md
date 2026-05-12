# Cerebras IPO — full supply-chain deep dive (second-order, less-obvious)

_Generated 2026-05-10. Companion to `cerebras-ipo-2026-05-10.md` (scenarios + direct read-throughs).
This deck walks the supply chain end-to-end and identifies the *non-obvious* names where the marginal dollar flows._

---

## TL;DR

The first deck covered direct competitors (NVDA, AMD), customers (AMZN, TSM), and obvious adjacencies (ALAB, CRDO, VRT). This deck goes one layer deeper — the **upstream materials**, the **cooling supercycle**, the **power-generation chain**, the **storage-for-AI layer**, the **AI-cloud comparables**, and the **sovereign-AI thesis** that Cerebras's UAE customer base implicitly tells.

**What's actually mispriced (the headline answer):** the **liquid-cooling supercycle**. The market knows VRT. The market is starting to wake up to nVent (NVT) and Modine (MOD). The fundamental case here is more durable and cleaner than NVDA-vs-CBRS narrative trades — 23kW per CS-3 system + 100kW racks coming = air cooling is dead, liquid is mandatory, and the names doing it are 2-3 companies wide. **MOD specifically: 42% DC revenue growth, spinning off legacy non-thermal business — pure-play set up.**

**Eight tickers worth adding to the watchlist** (justified below). Top three: **MOD, NVT, EQIX**.

**Five second-order theses worth thinking through**, ranked by importance:

1. Liquid cooling supercycle (most actionable)
2. Sovereign AI capex (most mispriced)
3. Open-source LLM serving wins (most strategic)
4. AI cloud pure-plays as an investable category (CRWV)
5. OpenAI co-design = NVDA CUDA-moat erosion (slow burn)

---

## 1. Cerebras-confirmed supply chain (from S-1)

| Layer | Confirmed supplier | Public exposure | Status |
| --- | --- | --- | --- |
| **Wafer manufacturing** | TSMC (sole source, 5nm) | TSM | In watchlist (high) |
| **Cooling** | Built-in closed-loop water + cold-plate | VRT, MOD, NVT | VRT in watchlist; MOD/NVT NOT |
| **Memory (cluster scale)** | HBM (likely SK Hynix + Micron) | MU | In watchlist (high) |
| **Power delivery** | Custom "engine block" (proprietary) | n/a | Cerebras-internal |
| **Networking (cluster fabric)** | Proprietary SwarmX + standard Ethernet/IB upstream | ANET, MRVL, COHR | All in watchlist |

The S-1 explicitly names TSMC as **sole-source** for wafer manufacturing — single-supplier risk for Cerebras, but for TSM it's pure incremental. The "engine block" is proprietary; not investable directly. Cooling is the layer with the cleanest investable signal and the biggest gap in the current watchlist.

## 2. The full supply chain, layer by layer

```
   Raw materials → Wafer fab → Wafer-scale equipment → Cooling → Power gen
                                                                    ↓
              Edge/observability ← Real estate ← AI cloud ← Storage ← Networking
```

### Layer 1: Raw materials (silicon, gases, photoresist)

Mostly foreign-listed (Shin-Etsu, SUMCO, Tokyo Ohka). The investable US names:

| Ticker | Exposure | Notes |
| --- | --- | --- |
| **LIN** (Linde) | Specialty gases for fab | Not pure-play; large diversified industrial |
| **APD** (Air Products) | Specialty gases | Same caveat |
| **ENTG** (Entegris) | Photoresist, filtration, fluid handling | Cleaner pure-play; AI capex beneficiary |

**Verdict:** Too far upstream. Real exposure but signal-to-noise low for daily monitoring. **Skip for watchlist.**

### Layer 2: Wafer fab + equipment (already well-covered)

- **TSM** ✓ — sole-source for Cerebras, direct beneficiary
- **ASML** ✓ — EUV; structural beneficiary, less direct to CBRS specifically
- **AMAT, LRCX, KLAC** ✓ — WFE; structural to AI inference TAM
- **AMKR, ONTO** ✓ — packaging/metrology; modest direct read

This layer is already in the watchlist and well-tracked.

### Layer 3: Wafer-scale-specific equipment (NEW)

The wafer-scale architecture is novel enough that some specialty equipment shifts apply:

| Ticker | Mechanism | Conviction |
| --- | --- | --- |
| **FORM** (Form Factor) | Probe cards for wafer test; wafer-scale = unique probe requirements | Low — too niche, small float |
| **CAMT** (Camtek) | Wafer inspection; foreign-listed | Skip (foreign) |
| **UCTT** (Ultra Clean) | Sub-systems for fab tools | Indirect |

**Verdict:** No clean adds here. The unique wafer-scale specialty doesn't translate to a clean public-equity bet.

### Layer 4: Cooling — THE ACTIONABLE LAYER

This is where the market is starting to wake up but isn't fully repriced. Cerebras CS-3 = 23kW per system, closed-loop water + cold plate. Multi-system clusters = multi-MW thermal load. Air cooling is dead at this density.

| Ticker | Mechanism | Conviction | Notes |
| --- | --- | --- | --- |
| **VRT** ✓ | Direct-to-chip CDU portfolio; NVIDIA + Intel partnerships; $15B backlog | High | Already in watchlist; expensive but durable |
| **MOD** (Modine) | 42% DC revenue growth Q2 FY26; spinning off legacy non-thermal via Reverse Morris Trust | **HIGH — proposed add** | Becoming pure-play thermal; structural rerate setup |
| **NVT** (nVent Electric) | ~30% DC revenue mix; NVIDIA partnership; cooling enclosures + power management | **HIGH — proposed add** | Cleaner DC story than diversified peers |
| **TT** (Trane) | Broader HVAC; smaller DC mix | Med | Too diversified for the AI cooling theme |
| **CARR** (Carrier) | HVAC | Med — diversified | Skip |
| **LII** (Lennox) | HVAC | Skip — minimal DC |

**Verdict:** Add **MOD** and **NVT** to the watchlist. New thesis tag: extend `ai_datacenter_physical` group.

### Layer 5: Power generation + transmission

CS-3 at 23kW, scaled across hyperscalers, plus on-site generation rising as grid timelines slip. The public exposures:

| Ticker | Mechanism | Conviction |
| --- | --- | --- |
| **ETN** ✓ | Electrical equipment for DCs; comprehensive | High — in watchlist |
| **GEV** ✓ | Grid + power equipment | High — in watchlist |
| **CMI** (Cummins) | Diesel + gas-engine standby gens; real DC market | **MED-HIGH — proposed add** |
| **CAT** (Caterpillar) | Large gens, also broader construction | Med (diluted) |
| **PWR** (Quanta Services) | Utility/transmission construction; AI-driven grid build | **MED — proposed add** |
| **MTZ** (MasTec) | Similar to PWR, smaller | Skip (overlap with PWR) |
| **BE** (Bloom Energy) | On-site fuel cells; rising AI-DC narrative | **LOW-MED — speculative** |
| **HUBB** (Hubbell) | Electrical components; less direct | Skip |

**Verdict:** Add **CMI, PWR**. **BE** as speculative_quantum-style bet (binary news-driven). Schneider/ABB are foreign, skip.

### Layer 6: Networking (already covered)

- **ANET, CIEN, COHR, LITE** ✓ — in watchlist
- **MRVL** ✓ — interconnect IP
- **CRDO, ALAB** ✓ — high-speed retimers/AECs
- **CSCO** — broader network; less DC pure-play, skip

This layer is well-covered.

### Layer 7: Storage for AI

High-throughput training + inference storage is the missing layer in the current watchlist:

| Ticker | Mechanism | Conviction |
| --- | --- | --- |
| **PSTG** (Pure Storage) | High-performance flash for AI; growing AI mix; public pure-play | **MED-HIGH — proposed add** |
| **NTAP** (NetApp) | Older comp, slower growth | Med (not pure) |
| **WDC** ✓, **SNDK** ✓, **MU** ✓ | Memory/storage — already in watchlist | High |

**Verdict:** Add **PSTG**. Pure-play AI storage exposure is missing.

### Layer 8: Real estate + colocation

- **DLR** ✓ — in watchlist
- **EQIX** (Equinix) — **NOT in watchlist; the other half of the colo pair-trade**

| Ticker | Mechanism | Conviction |
| --- | --- | --- |
| **EQIX** | Colocation pure-play; AI leasing momentum; complement to DLR | **HIGH — proposed add** |
| **IRM** (Iron Mountain) | DC growing but small share of total | Skip (diluted) |
| **APLD** (Applied Digital) | Speculative AI DC pure-play | Skip — too speculative |
| **IREN** | Bitcoin miner pivoting to AI; binary | Skip — speculative |

**Verdict:** Add **EQIX**. Same group as DLR. The pair-trade structure is genuinely useful (relative bull/bear on AI DC leasing).

### Layer 9: AI cloud pure-plays

Cerebras' IPO normalizes the category. CoreWeave is the only large public AI-cloud pure-play.

| Ticker | Mechanism | Conviction |
| --- | --- | --- |
| **CRWV** (CoreWeave) | Pure-play AI cloud; direct competitor/customer of Cerebras inference; volatile | **MED-HIGH — proposed add** |
| **NBIS** (Nebius) | Yandex spin; AI cloud | Med (international, complex) |
| **SMCI** (Super Micro) | AI server builder (NVIDIA-focused); accounting overhang historically | **MED — proposed add with caveat** |

**Verdict:** Add **CRWV**. **SMCI** is investable but warrants a note about the prior accounting-investigation overhang — not a clean watchlist add for a non-trader. Add with caveat.

### Layer 10: AI software, observability, edge

Largely covered:

- **DDOG, NET** ✓ — observability + edge
- **MDB** ✓ — vector DB
- **PLTR** ✓ — government/enterprise AI
- **DT** (Dynatrace), **ESTC** (Elastic) — observability adjacencies, skip (peripheral)

### Layer 11: Defense / sovereign AI (the less-obvious thesis)

Cerebras' UAE customer base (86% of 2025 revenue) tells a structural story: **sovereign AI compute is a real category.** The buyers are governments and government-adjacent entities — UAE, Saudi Humain, India IndiaAI, EU sovereign clouds. This is a *recurring* customer base, not one-off.

Public exposures to sovereign AI capex:

| Ticker | Mechanism | Conviction |
| --- | --- | --- |
| **PLTR** ✓ | Government AI software; direct sovereign AI play | High — in watchlist |
| **LMT** (Lockheed) | Defense AI; minor part of mix | Low (diluted) |
| **RTX** (Raytheon) | Defense; some AI exposure | Low |
| **KTOS** (Kratos) | Defense AI / drones; cleaner pure-play | Med — speculative |
| **AVAV** (AeroVironment) | Defense drones | Low (narrow) |
| **BAH** (Booz Allen) | Defense IT consulting | Low (services) |

**Verdict:** No clean adds here beyond what's in the watchlist. The sovereign AI thesis is best expressed via NVDA, AVGO, TSM (already covered), and PLTR (already covered). Adding LMT/RTX/KTOS dilutes the watchlist without much marginal signal.

---

## 3. The five less-obvious second-order theses

### A. Liquid cooling supercycle (most actionable)

Power density is rising 3-4x per generation: AI racks ~30kW today, 100+ kW next gen. Air cooling can't service this. Liquid (direct-to-chip + immersion) becomes mandatory.

- **Market:** $3.2B (2025) → $17.8B (2036), 16.9% CAGR per industry research
- **Competitive structure:** ~3-5 public players (VRT dominant, NVT and MOD rerating, plus diversified HVAC names)
- **Why mispriced:** market knows VRT; consensus on MOD/NVT is more divided. MOD's RMT spin-off is a structural cleanup catalyst — pure-play optics get rewarded.
- **Investable now:** **VRT (held it), MOD (add), NVT (add)**

### B. Sovereign AI capex (most mispriced)

The UAE concentration in Cerebras's customer base reads as a risk. Reframing: it's a leading indicator that **sovereign AI is a structural buyer category, not a one-off.** Saudi Humain, India IndiaAI, EU sovereign clouds, possibly Korea-Japan joint AI projects.

- **Why this matters:** sovereign buyers are price-insensitive (national-security framing), volume-large, and recurring. Different demand pattern than commercial.
- **Beneficiaries:** NVDA (sells to all sovereigns), AVGO, TSM, ASML primarily; PLTR for software side.
- **Why mispriced:** market still treats sovereign AI as Saudi/UAE one-offs rather than a category. Cerebras' IPO with UAE customers in the prospectus is the first major listing where this customer base is forced into investor consciousness.
- **Investable now:** No new tickers — express via existing watchlist holdings.

### C. Open-source LLM serving wins (most strategic)

Cerebras' positioning is explicitly the *fastest* open-weight model serving infrastructure (Llama 3.1 70B at 2,100 tok/s vs ~30-50 typical). This validates open-weight models as production-grade and is a counter-narrative to "closed models always win."

- **Beneficiaries:** META (Llama is the open-weight benchmark), HuggingFace ecosystem (private), open-source-aligned cloud (NET Workers AI)
- **Pressure on:** OpenAI/Anthropic commercial API pricing, by extension MSFT (Azure OpenAI), GOOGL (Gemini API)
- **Investable now:** META (already in watchlist), NET (already in watchlist). No new tickers needed; reframe what these positions are betting on.

### D. AI cloud pure-plays as a category (CRWV)

Pre-Cerebras, the "AI infra IPO" category was small and speculative. Cerebras normalizes it. Look for:

- **CRWV (CoreWeave):** Pure-play AI cloud; volatile but most direct exposure to AI inference cost curve.
- **Future IPOs:** Lambda Labs, Crusoe Energy, Together AI, Nebius (already public). Watch for filings.
- **Why this matters:** investable AI capacity beyond hyperscalers. The "AI cloud" line item that doesn't sit inside MSFT/AMZN/GOOGL.
- **Investable now:** Add **CRWV** to watchlist.

### E. OpenAI co-design = NVDA CUDA-moat erosion (slow burn)

Cerebras' prospectus discloses an OpenAI multi-year co-design deal. The implication: if next-gen GPT models are *designed for* Cerebras hardware specifically, NVDA's CUDA software-moat erodes at the margin. OpenAI also signed Stargate with NVDA, so it's hedged — but the precedent matters.

- **Why this matters strategically:** the assumption "all serious AI runs on NVDA" was already cracking with custom silicon (TPU, Trainium, MTIA). CBRS-OAI co-design is the next data point.
- **Why slow burn:** it's not a near-term thesis. NVDA volume holds for years even in this scenario. The narrative shift is real but takes 12-24 months to translate to relative-value trades.
- **Investable now:** No new tickers. Reweight your NVDA conviction over time as more co-design deals appear.

---

## 4. Watchlist additions — proposals + rationale

The eight tickers worth adding, ranked by conviction:

| Rank | Ticker | Group | Weight | Mechanism |
| --- | --- | --- | --- | --- |
| 1 | **MOD** | ai_datacenter_physical | high | Pure-play thermal post-RMT spin; 42% DC growth |
| 2 | **NVT** | ai_datacenter_physical | high | NVIDIA partnership; cleaner DC mix than peers |
| 3 | **EQIX** | ai_datacenter_physical | high | Colocation pair-trade with DLR; AI leasing momentum |
| 4 | **CRWV** | ai_software (or new ai_cloud) | med | Pure-play AI cloud; first proper public comp |
| 5 | **PSTG** | ai_memory_storage | med | High-performance flash for AI; storage layer missing |
| 6 | **CMI** | ai_datacenter_physical | med | Standby generators; on-site power growing |
| 7 | **PWR** | ai_datacenter_physical | low | Transmission construction; indirect grid-build read |
| 8 | **SMCI** | ai_compute_silicon (or own) | low (caveat) | AI server builder; flag past accounting overhang |

**Optional speculative additions:**
- **BE** (Bloom Energy) — fuel cells; binary on AI-DC adoption pace; speculative_quantum-style
- **KTOS** (Kratos) — defense AI; speculative

**Suggested rule-pattern for new additions** (most are watch-only initially):

```yaml
# In watching: section of portfolio.yaml
- ticker: MOD
  thesis_tag: ai_datacenter_physical
  kind: stock
  rules:
    - { type: catalyst_proximity, days: 7, notes: "RMT spin timeline + earnings prints" }
    - { type: enter_if_drop_pct, drop_pct: -8, on_no_news: true,
        notes: "Buy noise pullbacks pre-spin" }

- ticker: NVT
  thesis_tag: ai_datacenter_physical
  kind: stock
  rules:
    - { type: catalyst_proximity, days: 7, notes: "Earnings setup" }
    - { type: enter_if_drop_pct, drop_pct: -8, on_no_news: true, notes: "Buy noise dips" }

- ticker: EQIX
  thesis_tag: ai_datacenter_physical
  kind: stock
  rules:
    - { type: catalyst_proximity, days: 7, notes: "Earnings + AI leasing tone" }

- ticker: CRWV
  thesis_tag: ai_software
  kind: stock
  rules:
    - { type: catalyst_proximity, days: 14, notes: "High-vol newer name; wider window" }
    - type: manual_review_if
      condition: "Major hyperscaler partnership or contract loss"
      notes: "Volatility-driven; binary on relationships"

- ticker: PSTG
  thesis_tag: ai_memory_storage
  kind: stock
  rules:
    - { type: catalyst_proximity, days: 7, notes: "Earnings setup" }

- ticker: CMI
  thesis_tag: ai_datacenter_physical
  kind: stock
  rules:
    - { type: catalyst_proximity, days: 7, notes: "Earnings + DC backlog commentary" }

- ticker: PWR
  thesis_tag: ai_datacenter_physical
  kind: stock
  rules:
    - { type: catalyst_proximity, days: 7, notes: "Backlog growth = AI-DC build pace" }

- ticker: SMCI
  thesis_tag: ai_compute_silicon
  kind: stock
  notes: "Caveat: past auditor / accounting issues; volatility includes governance risk premium"
  rules:
    - type: manual_review_if
      condition: "Any auditor change, restatement, or governance disclosure"
      notes: "Accounting risk re-emerging"
    - { type: catalyst_proximity, days: 7, notes: "Earnings setup" }
```

---

## 5. The "where to look first" answer

If you're looking at one trade off this whole analysis, it's the **liquid cooling supercycle**:

- The fundamental case is structural (power density up 3-4x per AI gen)
- The market structure is concentrated (3-5 public players)
- The catalyst is multi-quarter (every AI capex cycle drives more cooling intensity)
- MOD's spin-off is a tangible near-term structural cleanup
- VRT is already at $71B mkt cap and 68x P/E — much of the obvious play is priced. MOD at $4-5B mkt cap with the spin-off is where the asymmetry sits.
- This thesis is robust to *any* CBRS scenario (including pulled IPO) because it's about AI-DC density broadly, not Cerebras specifically.

Second-best: **EQIX as the pair to your DLR position** if you have one. Colocation is a structural beneficiary of AI workloads needing physical homes; the two big public names move differently on different mix factors and the pair captures structure more cleanly than a single name.

Third: **CRWV** as the cleanest pure-play AI cloud vehicle if you want investable exposure to inference-as-a-service. Volatile, but uniquely positioned as the only large public comp for the AI-infra layer.

---

## 6. What I'm explicitly NOT recommending

- **Foreign-listed names** (Schneider Electric, ABB, Modine's foreign cooling peers, Tokyo Ohka, Shin-Etsu). Real exposures, but ADR liquidity / monitoring friction outweighs alpha.
- **Speculative DC names** beyond what's already in the watchlist (APLD, IREN). Too binary.
- **Defense AI deep cuts** (LMT, RTX, KTOS). Sovereign AI thesis is real but expressed cleanly via PLTR + NVDA already.
- **CBRS itself in the first 30 days.** Day-1 chasing on hot AI IPOs is a known loss pattern. Track but don't trade until lock-up dynamics clarify.

---

## Sources

- [Bloomberg — Cerebras to Boost IPO Price Range](https://www.bloomberg.com/news/articles/2026-05-08/ai-chipmaker-cerebras-is-said-to-plan-raising-ipo-price-range)
- [TechStackIPO — Cerebras IPO May 14, $3.5B Raise](https://www.techstackipo.com/ipo/cerebras)
- [Tech Insider — $510M Revenue, $87.9M Net Income, OpenAI Deal](https://tech-insider.org/cerebras-ipo-filing-510m-revenue-openai-deal-23b-valuation-2026/)
- [Digitimes — Cerebras / TSMC / G42 Supply Chain](https://www.digitimes.com/news/a20241002PD218/cerebras-tsmc-g42-supply-chain-ipo.html)
- [Cerebras Wafer-Scale Cluster datasheet (CS-3 power)](https://8968533.fs1.hubspotusercontent-na2.net/hubfs/8968533/Cerebras%20Wafer%20Scale%20Cluster%20datasheet%20-%20final.pdf)
- [Motley Fool — Liquid Cooling Supercycle](https://www.fool.com/investing/2026/04/01/predict-liquid-cooling-next-supercycle-ai-stock/)
- [Morningstar — AI DC Liquid Cooling Market $17.8B by 2036](https://www.morningstar.com/news/accesswire/1163831msn/ai-datacenter-liquid-cooling-market-to-reach-usd-178-billion-by-2036-as-hyperscale-ai-infrastructure-drives-thermal-management-transformation)
- [Vertiv investor relations — AI cooling commentary](https://investors.vertiv.com/news/news-details/2026/Vertiv-Expects-Powering-Up-for-AI-Digital-Twins-and-Adaptive-Liquid-Cooling-to-Shape-Data-Center-Design-and-Operations/default.aspx)

## Confidence

**Medium-high on the supply-chain map** (data is verifiable from S-1, vendor disclosures, public filings). **Medium on the watchlist additions** (mechanism is clear; valuation/timing assessments are judgment calls). **Low-medium on the second-order theses** (sovereign AI in particular is a structural narrative bet that takes years to validate).

## Caveats

- The supply-chain map is based on publicly-disclosed CS-3 architecture and Cerebras's S-1. Specific revenue from each layer's exposure to Cerebras is not independently calculable; magnitudes are mechanism-based, not fundamental-modeled.
- "Mispriced" claims are framed in terms of consensus narrative gaps, not absolute valuation models. They're a starting point for investigation, not a buy signal.
- New watchlist additions widen the universe — be deliberate about whether you want bandwidth on these or whether they distract from existing held names.
