# Glass for chips — thesis deep dive

_Generated 2026-05-10. Thesis-explorer methodology applied to "glass in semiconductors":
glass core substrates, glass interposers, EUV photomask blanks, optical fiber for AI fabric,
and high-purity fused silica for EUV scanner optics._

---

## TL;DR

**The thesis is real, multi-layered, and already starting.** Four distinct glass plays in
semis:

1. **Glass core substrates** replacing organic FCBGA substrates in advanced packaging —
   2026 is the "high-end adoption" year for AI accelerators >$20k. Absolics (SKC subsidiary)
   already shipping samples to AMD MI400; Intel + Samsung + TSMC all on roadmaps.

2. **Through-glass vias (TGV)** — the analog to TSVs for glass interposers. **Hardware
   bottleneck = LPKF's LIDE technology** (Laser-Induced Deep Etching). Every major glass
   substrate producer uses LPKF gear.

3. **EUV photomask blanks** — ultra-flat synthetic fused silica. **Hoya has 60-70% market
   share globally.** Less covered in US flow.

4. **Optical fiber for AI fabric** — the catalyst behind GLW's +23% on the 10-day. Nvidia-Corning
   multi-year deal announced May 6 includes equity stake + 10x capacity expansion. **Already
   discovered, now priced in.**

**The "haven't been discovered" answer:** **LPKF Laser & Electronics (LPK.DE / LPKFY OTC)** is
the cleanest pure-play, with a proprietary technology bottleneck and every major glass
substrate producer as a customer. **Liquidity is the friction**, not the thesis.

**For US-accessible names that aren't fully repriced:** **PLAB (Photronics), CAMT (Camtek),
FORM (Form Factor)**, and the ADRs **HOCPY (Hoya), DSCSY (DISCO), ASGLY (AGC)**.

**ONTO is already in your watchlist** — direct beneficiary of glass-substrate inspection demand
per their own published whitepaper. Worth raising the weight.

---

## 1. Thesis restatement

The classic FCBGA (Flip Chip Ball Grid Array) organic substrate has been the standard for
high-end packaging since the 90s. AI accelerators are pushing organic substrates past their
physical limits:

- **Power delivery:** AI chips need >1000A at low voltage; organic substrates have resistive losses
- **Thermal expansion:** Mismatch between silicon and organic causes warping at large package sizes
- **I/O density:** Pin counts are exploding; organic substrates can't keep up
- **Co-packaged optics:** Glass is the natural medium for embedded optical I/O

**Glass solves all four.** Glass core substrates have ~50x lower CTE mismatch, far better
electrical properties, and enable both higher I/O density AND embedded optics.

**The catch is manufacturing.** Glass is brittle. You can't drill or laser-ablate vias the way
you do in organic substrate (cracking). The process bottleneck is **TGV formation** — making
the through-vias without micro-cracks. LPKF's LIDE technology (laser + selective wet etch) is
the leading industrial solution; SCHOTT, Corning, AGC, Absolics, Mosaic, Plan Optik, Samtec all
license or partner on LIDE.

**Timeline (per multiple sources):**
- **2026:** "High-end adoption" — glass reserved for AI accelerators >$20k (MI400, Blackwell-NVL successors, AWS Trainium custom)
- **2027:** TSMC mini production at VisEra; AMD certifies Absolics
- **2027-28:** Small-volume trials at TSMC
- **2028-30:** Mass production
- **2030+:** Rapid growth (substrate market scales 5-10x)

## 2. The value chain — layer by layer

```
Raw materials (silica sand, dopants)
        ↓
Specialty glass production (low-CTE, ultra-flat, panel-format)
        ↓
TGV formation (laser + etch) ← the bottleneck
        ↓
Metallization & plating (RDL on glass)
        ↓
Bonding (temporary + permanent)
        ↓
Substrate fabrication (panel-level)
        ↓
Inspection & metrology
        ↓
Final packaging (assembly with silicon dies + chiplets)
        ↓
End customer (AI accelerator OEMs: NVIDIA, AMD, hyperscalers' custom silicon)
```

## 3. Public companies by layer — discovered vs not

### Layer 1: Specialty glass producers (raw glass)

| Ticker | Listing | Discovered? | Mechanism |
|---|---|---|---|
| **GLW (Corning)** | NYSE | ✅ Fully | Glass core substrates + optical fiber + Gorilla Glass; NVDA partnership May 6 |
| **HOCPY (Hoya)** | OTC ADR (TYO 7741) | ⚠️ Less covered | 60-70% market share in EUV photomask blanks; structural moat |
| **ASGLY (AGC Inc)** | OTC ADR (TYO 5201) | ⚠️ Less covered | Diversified Japanese glass; semis is a slice |
| **NPELY (NEG)** | OTC ADR (TYO 5214) | ⚠️ Less covered | Specialty low-CTE glass for substrates |
| **SCHOTT AG** | Private (Carl-Zeiss-Stiftung) | n/a | Not investable directly |
| **011790.KS (SKC)** | Korean KOSPI | ⚠️ Hard to access | Parent of Absolics; direct glass substrate exposure |

### Layer 2: TGV formation equipment (the bottleneck) — MOST UNDER-DISCOVERED

| Ticker | Listing | Discovered? | Mechanism |
|---|---|---|---|
| **LPK.DE (LPKF Laser)** | Frankfurt | ❌ **Genuinely under-discovered** | Proprietary LIDE technology; every major glass producer is a customer; small cap (~€200-300M); US OTC ticker **LPKFY** but illiquid |
| **MYCR.ST (Mycronic AB)** | Stockholm | ❌ Under-discovered | Mask writers + electronics assembly; specialty packaging |
| **Mosaic Microsystems** | Private | n/a | Custom TGV patterns; not investable |
| **Plan Optik AG** | Private | n/a | German; private |
| **6146.T (DISCO)** | TYO; ADR **DSCSY** | ⚠️ Less covered | Dicing equipment for panel-level packaging; quasi-monopoly in dicing |

### Layer 3: Etch / metallization / plating

| Ticker | Listing | Discovered? | Mechanism |
|---|---|---|---|
| **LRCX (Lam Research)** | Nasdaq | ✅ Fully (in watchlist) | Etching + plating systems; structural beneficiary |
| **AMAT (Applied Materials)** | Nasdaq | ✅ Fully (in watchlist) | Plating + deposition; **Applied also invested in Absolics directly** |
| **ENTG (Entegris)** | Nasdaq | ⚠️ Partial | Filtration + fluid handling for the process |
| **ESI (Element Solutions)** | NYSE | ❌ Under-discovered | Electronic chemicals + plating chemistry for advanced packaging |
| **MKSI (MKS Instruments)** | Nasdaq | ⚠️ Partial | Process control, vacuum, photonics; diversified |

### Layer 4: Bonding & assembly

| Ticker | Listing | Discovered? | Mechanism |
|---|---|---|---|
| **SMHN.DE (SUSS MicroTec)** | Frankfurt | ❌ Under-discovered | Temporary bonders/debonders; critical for panel-level processing |
| **EV Group** | Private | n/a | Bonder competitor to SUSS |
| **6857.T (ASML — wait, that's wrong, BE Semi)** | Euronext **BESI.AS** | ⚠️ Partial | Die bonding |
| **ASMI.AS (ASM International)** | Euronext | ⚠️ Partial | ALD deposition |

### Layer 5: Inspection & metrology — DIRECT GLASS-SUBSTRATE EXPOSURE

| Ticker | Listing | Discovered? | Mechanism |
|---|---|---|---|
| **ONTO (Onto Innovation)** | NYSE — **ALREADY IN YOUR WATCHLIST** | ⚠️ Under-weighted | Onto literally published "Through the Glass: Why TGV Demands Rigorous Analysis" — they're positioning the company explicitly on glass-substrate inspection |
| **KLAC (KLA)** | Nasdaq — in watchlist | ✅ Fully | Inspection + metrology incumbent |
| **CAMT (Camtek)** | Nasdaq | ❌ Less-covered | Israeli; AOI inspection; advanced packaging direct beneficiary |
| **FORM (Form Factor)** | Nasdaq | ❌ Less-covered | Probe cards for wafer + panel test; glass-scale test exposure |

### Layer 6: Photomask blanks & masks (also glass)

| Ticker | Listing | Discovered? | Mechanism |
|---|---|---|---|
| **HOCPY (Hoya)** | OTC ADR (TYO 7741) | ❌ **Significantly under-discovered in US flow** | 60-70% market share in EUV photomask blanks; the glass substrate inside every EUV photomask |
| **PLAB (Photronics)** | Nasdaq | ⚠️ Small-cap less-covered | US-listed photomask manufacturer; small cap (~$1.7B); AI capex tailwind matters disproportionately |
| **7912.T (Toppan)** | TYO | Foreign | JP photomask; less direct |

### Layer 7: Optical fiber (for AI fabric, not substrates)

| Ticker | Listing | Discovered? | Mechanism |
|---|---|---|---|
| **GLW (Corning)** | NYSE — **already in watchlist** | ✅ Fully | NVDA partnership; 10x optical capacity expansion; revenue target $35B by 2030 |
| **CIEN (Ciena)** | NYSE — already in watchlist | ✅ Fully | DCI fiber buildout |
| **COHR (Coherent)** | NYSE — already in watchlist | ✅ Fully | Lasers + transceivers |
| **LITE (Lumentum)** | Nasdaq — already in watchlist | ✅ Fully | Optical components |

### Layer 8: EUV optics (high-purity synthetic fused silica)

| Ticker | Listing | Discovered? | Mechanism |
|---|---|---|---|
| **Heraeus** | Private German | n/a | Synthetic fused silica for ASML EUV optics; not investable |
| **Carl Zeiss SMT** | Private (Zeiss group) | n/a | EUV scanner optics; not investable directly. **Carl Zeiss Meditec (AFX.DE)** is the listed medical entity, not SMT. |

## 4. The "discovered vs not" framing

| Category | Pricing status | Example |
|---|---|---|
| Already priced in | The NVDA-Corning deal pushed GLW from ~$148 to ~$185 in one day. The optical fiber story is now in consensus. | GLW |
| Partially discovered | Watchlist names with glass exposure are increasingly understood (ONTO, KLAC). Still room to run as glass volumes scale through 2027-28. | ONTO, KLAC, LRCX, AMAT |
| Genuinely under-discovered (US-listed) | Less liquid US-listed names with disproportionate AI capex leverage. | **PLAB, CAMT, FORM, ESI** |
| Genuinely under-discovered (ADR / foreign) | Foreign-listed direct exposures; require ADR access. Better quality but more friction. | **HOCPY (Hoya), DSCSY (DISCO), ASGLY (AGC)** |
| The single-best pure-play | Bottleneck technology, small cap, every glass-producer customer. **The most asymmetric.** | **LPKF (LPK.DE / LPKFY OTC)** |
| Not investable | Private companies dominating critical layers. | SCHOTT, Heraeus, Carl Zeiss SMT, Mosaic, Plan Optik |

## 5. The shortlist — ranked

### 1. LPKF Laser & Electronics (LPK.DE / LPKFY OTC) — the asymmetric pick

**Mechanism:** Proprietary LIDE (Laser-Induced Deep Etching) technology is THE industrial standard for through-glass via formation. Every major glass substrate producer — Corning, SCHOTT, AGC, Absolics, Mosaic, Plan Optik, Samtec, Xiamen Sky-semi — uses or licenses LIDE.

**Why under-discovered:**
- German-listed, no clean US exchange listing
- Small cap (~€200-300M)
- Not on most US AI-infra screens
- US OTC ticker LPKFY has thin liquidity

**Risk:**
- LIQUIDITY: bid/ask spreads on LPKFY OTC are wide; US retail will have execution friction
- COMPETITION: LIDE has competitors (Mosaic, femtosecond laser shops); LPKF's lead isn't permanent
- TIMELINE: glass substrates ramp 2027-30; near-term revenue is small

**Position sizing:** If you want exposure, treat as a speculative add — small position, accept the liquidity friction. Better as a 0.5-1% conviction bet than a core holding. Alternative: hold the thesis via more-liquid names below and skip LPKF specifically.

### 2. Hoya Corporation (HOCPY ADR / 7741.T)

**Mechanism:** 60-70% global market share in EUV photomask blanks. Every EUV scanner needs photomasks; every photomask sits on a Hoya glass blank. Structural moat.

**Why under-discovered (in US flow):**
- Japanese-listed, ADR-only access for US retail
- Quieter narrative than Corning's optical-fiber-for-AI story
- Diversified business (medical, life sciences) dilutes the semis purity

**Position:** Best quality / second-best asymmetry. ~0.5-1% position via HOCPY.

### 3. Photronics (PLAB) — US-listed photomask

**Mechanism:** US-listed photomask manufacturer. Small cap (~$1.7B). AI capex creates outsized leverage on small denominator.

**Why under-discovered:**
- Small cap; falls below institutional radar
- Photomask is "boring" relative to AI compute headlines
- Manufactures masks, doesn't make blanks (Hoya is the blank dominant)

**Position:** Cleanest US-listed glass-adjacent small-cap. Modest position OK.

### 4. Camtek (CAMT)

**Mechanism:** Israeli, US-listed. AOI (Automated Optical Inspection) for advanced packaging. Glass substrate inspection is a direct growth vector (panel-level inspection is different from wafer-level).

**Why under-discovered:**
- Small-mid cap (~$3-4B)
- Lives in shadow of KLA (KLAC)
- Israeli geopolitical premium discount

**Position:** Real US-listed exposure to glass substrate inspection demand.

### 5. Form Factor (FORM)

**Mechanism:** Probe cards for wafer + panel-level test. Glass substrates require new test approaches.

**Why under-discovered:** Small-cap test specialist; less narrative.

### 6. Onto Innovation (ONTO) — ALREADY IN WATCHLIST

**Mechanism:** Onto explicitly published a whitepaper "Through the Glass: Why the Rapid Development of TGV Demands Rigorous Analysis." They're positioning the company **directly** on glass-substrate inspection. Already in your watchlist with weight: low. **Worth raising to weight: med.**

### 7. Element Solutions (ESI)

**Mechanism:** Electronic chemicals for plating + circuit formation. RDL (redistribution layer) on glass uses ESI chemistry.

**Why under-discovered:** Specialty chemicals story; less covered than equipment names.

### 8. DISCO Corporation (DSCSY ADR / 6146.T)

**Mechanism:** Quasi-monopoly in dicing equipment. Panel-level packaging requires precision dicing of glass panels.

**Why under-discovered (US flow):** Japanese-listed, ADR access.

## 6. Watchlist diff

**Already in watchlist:**
- GLW (optical fiber) — already tagged ai_networking_optical
- ONTO, KLAC, LRCX, AMAT — already tagged ai_capex_equipment

**Suggested watchlist additions** (the "haven't been discovered" picks):

```yaml
# Under-discovered US-listed glass-for-chips names
- { ticker: PLAB , thesis_tag: ai_capex_equipment, kind: stock }   # Photomask manufacturer — small cap
- { ticker: CAMT , thesis_tag: ai_capex_equipment, kind: stock }   # Inspection — Israeli, US-listed
- { ticker: FORM , thesis_tag: ai_capex_equipment, kind: stock }   # Probe cards — test
- { ticker: ESI  , thesis_tag: ai_capex_equipment, kind: stock }   # Electronic chemicals
- { ticker: ENTG , thesis_tag: ai_capex_equipment, kind: stock }   # Filtration / fluid handling
- { ticker: MKSI , thesis_tag: ai_capex_equipment, kind: stock }   # Process control

# Speculative under-discovered (OTC ADR — liquidity friction)
- { ticker: LPKFY, thesis_tag: ai_capex_equipment, kind: stock, notes: "LPKF Laser; LIDE pure-play; OTC ADR low liquidity" }
- { ticker: HOCPY, thesis_tag: ai_capex_equipment, kind: stock, notes: "Hoya; 60-70% EUV photomask blank share; ADR" }
- { ticker: DSCSY, thesis_tag: ai_capex_equipment, kind: stock, notes: "DISCO; dicing monopoly; ADR" }
- { ticker: ASGLY, thesis_tag: ai_capex_equipment, kind: stock, notes: "AGC Inc; Japanese glass; ADR" }
```

**Suggested rule pattern for under-discovered names:**

```yaml
- ticker: PLAB
  thesis_tag: ai_capex_equipment
  kind: stock
  rules:
    - { type: catalyst_proximity, days: 7, notes: "Earnings — small-cap volatility" }
    - { type: enter_if_drop_pct, drop_pct: -8, on_no_news: true,
        notes: "Buy noise dips; structural AI photomask tailwind" }
    - type: manual_review_if
      condition: "Major customer concentration disclosure; EUV photomask demand commentary"
      notes: "Photomask demand = leading indicator for AI inference scale-out"

- ticker: LPKFY
  thesis_tag: ai_capex_equipment
  kind: stock
  notes: "OTC ADR low liquidity; consider native LPK.DE if you have EU brokerage access"
  rules:
    - { type: enter_if_drop_pct, drop_pct: -10, on_no_news: true,
        notes: "Wider threshold given vol regime + spread cost" }
    - type: manual_review_if
      condition: "LIDE adoption by additional glass producers; AMAT/LRCX glass-equipment commentary"
      notes: "The LIDE-adoption datapoint is the leading edge of the thesis"
```

## 7. What I'm explicitly NOT recommending

- **Don't chase GLW at $185.** The NVDA partnership is priced in. The next catalyst is execution on the capacity expansion — multi-quarter, not multi-week.
- **Don't add SCHOTT or Heraeus speculation.** They're private German. Not investable.
- **Don't try to time the SKC/Absolics IPO.** SKC is Korean-listed; Absolics is a subsidiary that may or may not be spun out. The IPO timeline is unknown.
- **Don't oversize illiquid OTC ADRs.** LPKFY, HOCPY, DSCSY, ASGLY — execution friction is real. Position sizes should be smaller than equivalent NYSE/Nasdaq names.

## 8. Timeline + monitoring

**2026 (this year):**
- Watch for Absolics shipment cadence to AMD MI400 / AWS Trainium custom
- Watch TSMC FOPLP-on-glass pilot announcements
- Watch ONTO + KLAC commentary on panel-level inspection demand
- Watch AMAT order flow (they invested in Absolics)

**2027-28:**
- TSMC mini production → mass production transition
- Volume substrate orders → meaningful LPKF / SUSS / DISCO revenue
- Photomask blank demand step-up as EUV inference accelerators scale

**2029-30:**
- Mass production of glass substrates for high-end AI
- Multi-vendor commercial market
- Either LPKF dominates (LIDE moat intact) or alternatives emerge

**Quarterly tells:**
- ONTO + KLAC bookings commentary
- TSMC + AMAT + LRCX glass-substrate commentary
- Absolics revenue / customer disclosures (when SKC reports)
- Corning revenue breakdown (substrates vs optical vs Gorilla)

## 9. Risk overlay

1. **Timeline risk.** Glass substrates have been "5 years away" for 10 years. 2026 is the first year with real shipments, but volume ramp could slip to 2028-29.
2. **Technology risk.** LIDE has competitors. Femtosecond laser shops (Workshop of Photonics, etc.) could leapfrog. LPKF's moat is real but not permanent.
3. **Customer concentration.** AMD MI400 + AWS Trainium are the early customers. If either delays or chooses organic substrate for cost reasons, glass volumes get pushed.
4. **Cost.** Glass substrates are 2-5x more expensive than organic. Only justified for high-end AI ($20k+ accelerators). Mass-market server CPUs stay organic.
5. **Brittleness.** Yield issues. Even with LIDE, defect density on glass is higher than mature organic processes. Manufacturing learning curve is real.
6. **Foreign-exchange / liquidity risk.** Many under-discovered names are foreign-listed or thinly-traded ADRs. Bid/ask + currency are real costs.

## 10. The honest meta

**The asymmetric trade in glass-for-chips is timing-sensitive.** Right now (mid-2026), the thesis is starting to be discovered. GLW already moved on the NVDA partnership. Hoya is starting to get attention. LPKF and Photronics are still mostly under the radar.

In 12 months, all of these names will either have rerated significantly (thesis confirms, volumes scale, multiples expand) or rolled back (thesis delayed, capex cycle softens). The asymmetric window is now, not 6 months from now.

But the trade is structurally multi-quarter to multi-year. Don't expect 5-day pops. Expect 6-18 month re-ratings with high intra-period volatility.

**The single most-actionable thing:** raise the weight on ONTO in your watchlist from low to med (they're directly positioned for glass-substrate inspection), and add PLAB + CAMT to the watchlist as small starter positions you'd build into on weakness.

---

## Sources

- [Glass Substrates Move Toward Mass Production — Digitimes](https://www.digitimes.com/news/a20260414VL204/chips-glass-substrate-demand-intel-production-semco.html)
- [Glass Substrate Bottleneck — TrendForce](https://insights.trendforce.com/p/glass-substrate-development)
- [Onto Innovation — "Through the Glass: TGV Analysis" whitepaper](https://ontoinnovation.com/resources/through-the-glass-why-the-rapid-development-of-tgv-demands-rigorous-analysis/)
- [LPKF LIDE Technology + Glass Core Substrates](https://lide.lpkf.com/en/technology)
- [Corning-NVIDIA Partnership Announcement — CoinCentral](https://coincentral.com/corning-glw-stock-jumps-12-after-nvidia-partnership-and-massive-revenue-upgrade/)
- [SKC Absolics Production Ramp — TrendForce](https://www.trendforce.com/news/2026/05/08/news-skc-said-to-speed-glass-substrate-mass-production-by-year-end-advances-new-non-embedding-tech-for-u-s-client/)
- [Absolics Shipping Samples to AMD MI400 — TweakTown](https://www.tweaktown.com/news/106023/amd-and-aws-are-speeding-up-timeline-for-next-gen-glass-substrates-to-compete-against-nvidia/index.html)
- [Intel Glass Substrate at NEPCON Japan 2026 — Economy.ac](https://economy.ac/news/2026/02/202602288429)

## Confidence

**High** on the value-chain map and player identification. **Medium** on the timeline (glass substrate ramps have slipped repeatedly before; 2026-2028 timing is consensus but not certain). **Low-medium** on specific entry prices for the under-discovered names — they're thinly traded and I don't have current pricing context for LPKF/Hoya/DISCO ADRs in this output.

## Caveats

- The under-discovered names are under-discovered partly *because they're hard to access* (foreign listings, OTC ADRs, low liquidity). Some of that pricing inefficiency is real edge; some is justified discount for friction. Be honest about which you're capturing.
- Glass substrate adoption is a thesis the semi-equipment industry has talked about for 10+ years. The 2026-2028 timeline is the most credible yet but could still slip. Sizing should reflect the timeline risk.
- AMAT's investment in Absolics is a real signal but already reflected in AMAT's price. Don't double-count this in expectations.
