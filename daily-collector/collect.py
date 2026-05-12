#!/usr/bin/env python3
"""
Daily collector — main orchestrator.

Reads:
    ../watchlist.yaml             — tickers to cover
    ../config/data-sources.yaml   — which adapter handles which data type
    ../config/.env                — credentials (paid sources, when present)

Produces:
    briefs/<YYYY-MM-DD>-morning.md

Usage:
    python collect.py --watchlist ../watchlist.yaml --output ../briefs/

Cron / GitHub Actions: see README.md for scheduling.

The orchestrator is intentionally light. Heavy lifting (provider-specific
quirks, retries, parsing) lives in adapters/. To swap a free provider for a
paid one, edit data-sources.yaml — this file is not touched.
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

import yaml

# Make adapter package importable regardless of cwd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from adapters import base  # noqa: E402  (after sys.path mutation)
import adapters  # noqa: E402, F401  (registers all adapters)

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("collect")

# yfinance logs ERROR for every ticker with no earnings (ETFs etc.) and is
# generally chatty. We filter ETFs out at the orchestrator level (below), so
# any remaining yfinance error is genuinely interesting — but the ones for
# transient lookups still spam. Knock its level down.
logging.getLogger("yfinance").setLevel(logging.CRITICAL)


# ────────────────────────────────────────────────────────────────────
# Config loading
# ────────────────────────────────────────────────────────────────────

@dataclass
class CollectorConfig:
    watchlist_path: Path
    sources_path: Path
    output_dir: Path
    days_ahead: int = 7
    days_back: int = 2

    tickers: list[str] = field(default_factory=list)
    groups: dict = field(default_factory=dict)
    routing: dict = field(default_factory=dict)


def load_config(args) -> CollectorConfig:
    cfg = CollectorConfig(
        watchlist_path=Path(args.watchlist).resolve(),
        sources_path=Path(args.sources).resolve(),
        output_dir=Path(args.output).resolve(),
        days_ahead=args.days_ahead,
        days_back=args.days_back,
    )

    with open(cfg.watchlist_path) as f:
        wl = yaml.safe_load(f)

    cfg.groups = wl.get("groups", {})
    for group in cfg.groups.values():
        for entry in group.get("tickers", []):
            cfg.tickers.append(entry["ticker"])

    with open(cfg.sources_path) as f:
        cfg.routing = yaml.safe_load(f)

    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    return cfg


def adapter_chain(routing: dict, category: str) -> list[object]:
    """
    Resolves data-sources.yaml routing to a list of adapter instances.
    Order: primary first, then fallbacks.
    """
    entry = routing.get(category) or {}
    primary = entry.get("primary")
    fallback = entry.get("fallback") or []

    chain = []
    for name in [primary, *fallback]:
        if not name:
            continue
        try:
            chain.append(base.get(category, name))
        except KeyError:
            log.warning(
                f"Routed {category} → '{name}' but no adapter registered. "
                f"Available: {base.list_available(category)}"
            )
    return chain


def is_reference_only(ticker: str, groups: dict) -> bool:
    """
    True if the ticker is marked weight: ref in the watchlist.
    Reference instruments (ETFs, indices) don't have earnings — skip them
    in the calendar pass to avoid yfinance noise and pointless requests.
    """
    for group in groups.values():
        for entry in group.get("tickers", []):
            if entry.get("ticker") == ticker:
                return entry.get("weight") == "ref"
    return False


def first_result(adapters_chain: list, method: str, *args, **kwargs):
    """Try each adapter in chain; return first non-empty result."""
    for adp in adapters_chain:
        try:
            result = getattr(adp, method)(*args, **kwargs)
        except NotImplementedError as e:
            log.debug(f"{adp.name}.{method}: not implemented — {e}")
            continue
        except Exception as e:
            log.warning(f"{adp.name}.{method} failed: {e}")
            continue
        if result:
            return result
    return None


# ────────────────────────────────────────────────────────────────────
# Collection passes
# ────────────────────────────────────────────────────────────────────

def collect_calendar(cfg: CollectorConfig):
    chain = adapter_chain(cfg.routing, "calendar")
    if not chain:
        log.error("No calendar adapter configured")
        return [], []

    # Skip ETFs/indices — they don't report earnings
    earnings_tickers = [
        t for t in cfg.tickers if not is_reference_only(t, cfg.groups)
    ]
    skipped = len(cfg.tickers) - len(earnings_tickers)
    log.info(
        f"  calendar fetch: {len(earnings_tickers)} tickers "
        f"({skipped} ref/ETF skipped)"
    )

    upcoming = first_result(chain, "upcoming", earnings_tickers, cfg.days_ahead) or []
    recent = first_result(chain, "recent", earnings_tickers, cfg.days_back) or []
    return upcoming, recent


def collect_transcripts(cfg: CollectorConfig, recent_events):
    """For each recent earnings event, attempt to fetch a transcript."""
    if not recent_events:
        return {}

    chain = adapter_chain(cfg.routing, "transcripts")
    if not chain:
        log.warning("No transcript adapter configured")
        return {}

    # URL discovery: ask Claude (with web_search) to find each transcript's
    # public URL. Adapters then scrape the discovered URL. This replaces the
    # earlier index-page-scraping approach that had a 0% success rate
    # because Fool's index page either lazy-loads or serves bot-different
    # HTML.
    log.info(f"  discovering URLs for {len(recent_events)} events…")
    discovered = _discover_transcript_urls(recent_events)
    log.info(f"  found {len(discovered)}/{len(recent_events)}")

    out = {}
    for event in recent_events:
        url_hint = discovered.get(event.ticker)
        if not url_hint:
            log.info(f"  ✗ {event.ticker}: no URL discovered")
            continue
        result = first_result(
            chain, "fetch", event.ticker, event.period, url_hint=url_hint
        )
        if result:
            out[event.ticker] = result
            log.info(
                f"  ✓ {event.ticker}: {result.source} "
                f"({len(result.text)} chars)"
            )
        else:
            log.info(f"  ✗ {event.ticker}: scrape failed for {url_hint}")
    return out


# ────────────────────────────────────────────────────────────────────
# Transcript URL discovery — Claude + web_search
# ────────────────────────────────────────────────────────────────────

_URL_PROMPT = """Search the web for a Motley Fool earnings call transcript page for ticker {ticker}, which reported around {date}.

Try queries like:
  - "fool.com {ticker} earnings call transcript {year}"
  - "{ticker} {period} earnings call transcript site:fool.com"

Reply with ONLY the URL (must start with https://www.fool.com/earnings/call-transcripts/). If you cannot find one, reply with the single word: NONE
"""

_FOOL_URL_RE = re.compile(
    r"https://www\.fool\.com/earnings/call-transcripts/[a-zA-Z0-9/\-]+/?"
)


def _discover_transcript_urls(events) -> dict[str, str]:
    """
    Returns ticker → Fool URL mapping. Empty dict if no API key, no SDK,
    or all searches fail.
    """
    if not os.environ.get("ANTHROPIC_API_KEY"):
        log.info("    (no ANTHROPIC_API_KEY — discovery skipped)")
        return {}
    try:
        from anthropic import Anthropic
    except ImportError:
        log.info("    (anthropic SDK not installed — discovery skipped)")
        return {}

    client = Anthropic()
    out: dict[str, str] = {}
    for ev in events:
        url = _search_fool_url(client, ev.ticker, ev.period, ev.date)
        if url:
            out[ev.ticker] = url
    return out


def _search_fool_url(client, ticker: str, period: str, event_date) -> Optional[str]:
    prompt = _URL_PROMPT.format(
        ticker=ticker,
        period=period,
        date=event_date.isoformat(),
        year=event_date.year,
    )
    try:
        resp = client.messages.create(
            model="claude-opus-4-7",
            max_tokens=300,
            tools=[
                {
                    "type": "web_search_20250305",
                    "name": "web_search",
                    "max_uses": 3,
                }
            ],
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as e:
        log.debug(f"    URL search failed for {ticker}: {e}")
        return None

    # The response is a sequence of content blocks; the model may emit
    # multiple text blocks across the tool-use loop. Scan every text block
    # for a Fool URL and return the first match.
    for block in resp.content:
        if getattr(block, "type", None) == "text":
            text = getattr(block, "text", "") or ""
            m = _FOOL_URL_RE.search(text)
            if m:
                return m.group(0)
    return None


def collect_price_action(cfg: CollectorConfig):
    """Compute % moves over the last N days for each watchlist ticker."""
    chain = adapter_chain(cfg.routing, "prices")
    if not chain:
        return {}

    end = date.today()
    start = end - timedelta(days=10)  # 10 calendar days ≈ 5-7 trading days
    moves = {}

    for ticker in cfg.tickers:
        bars = first_result(chain, "history", ticker, start, end) or []
        if len(bars) < 2:
            continue
        first_close = bars[0].close
        last_close = bars[-1].close
        pct = ((last_close - first_close) / first_close) * 100 if first_close else 0
        moves[ticker] = {
            "pct_change": pct,
            "last_close": last_close,
            "bars": bars,
        }
    return moves


# ────────────────────────────────────────────────────────────────────
# Brief rendering
# ────────────────────────────────────────────────────────────────────

def render_brief(cfg: CollectorConfig, upcoming, recent, transcripts, moves) -> str:
    today = date.today()
    lines = [
        f"# Morning brief — {today.isoformat()}",
        "",
        f"_Generated {datetime.now().strftime('%H:%M %Z')} via daily-collector_",
        "",
        "---",
        "",
    ]

    # ─── Upcoming earnings ───────────────────────────────────────
    lines.append(f"## Upcoming earnings (next {cfg.days_ahead} days)")
    lines.append("")
    if not upcoming:
        lines.append("_No upcoming earnings in watchlist this window._")
    else:
        for ev in upcoming:
            est = (
                f"  est EPS {ev.eps_estimate:.2f}"
                if ev.eps_estimate is not None
                else ""
            )
            lines.append(
                f"- **{ev.ticker}** — {ev.date.isoformat()} ({ev.timing}){est}"
            )
    lines.extend(["", "---", ""])

    # ─── Recent earnings ─────────────────────────────────────────
    lines.append(f"## Recent earnings (last {cfg.days_back} days)")
    lines.append("")
    if not recent:
        lines.append("_No recent earnings in watchlist this window._")
    else:
        for ev in recent:
            actual = (
                f"  actual EPS {ev.eps_actual:.2f}"
                if ev.eps_actual is not None
                else ""
            )
            est = (
                f" vs est {ev.eps_estimate:.2f}"
                if ev.eps_estimate is not None
                else ""
            )
            tx = transcripts.get(ev.ticker)
            tx_note = (
                f"  📄 transcript via {tx.source} ({len(tx.text)} chars)"
                if tx
                else "  ⚠️ transcript not yet collected"
            )
            lines.append(f"- **{ev.ticker}** — {ev.date.isoformat()}{actual}{est}")
            lines.append(f"    {tx_note}")
    lines.extend(["", "---", ""])

    # ─── Notable moves ───────────────────────────────────────────
    lines.append("## Notable price moves (10-day, watchlist)")
    lines.append("")
    if moves:
        sorted_moves = sorted(
            moves.items(), key=lambda kv: abs(kv[1]["pct_change"]), reverse=True
        )
        # Top 10 absolute movers
        for ticker, m in sorted_moves[:10]:
            arrow = "▲" if m["pct_change"] > 0 else "▼"
            lines.append(
                f"- **{ticker}**: {arrow} {m['pct_change']:+.2f}% "
                f"(last close ${m['last_close']:.2f})"
            )
    else:
        lines.append("_Price data unavailable._")
    lines.extend(["", "---", ""])

    # ─── Group context ───────────────────────────────────────────
    lines.append("## Watchlist coverage by group")
    lines.append("")
    for group_name, group_data in cfg.groups.items():
        tickers = [e["ticker"] for e in group_data.get("tickers", [])]
        upcoming_in_group = [ev for ev in upcoming if ev.ticker in tickers]
        if upcoming_in_group:
            ts = ", ".join(f"{ev.ticker} ({ev.date})" for ev in upcoming_in_group)
            lines.append(f"- **{group_name}**: {ts}")
    lines.extend(["", "---", ""])

    # ─── Footer / next-step prompt ───────────────────────────────
    lines.append("## Suggested follow-ups")
    lines.append("")
    lines.append("Open this brief in Claude Code and run, e.g.:")
    lines.append("")
    lines.append("```")
    if recent:
        lines.append(f"/earnings {recent[0].ticker} {recent[0].period}")
    if upcoming:
        lines.append(f"/earnings-preview {upcoming[0].ticker} {upcoming[0].period}")
    lines.append("/morning-note    # synthesize a trade-ideas note from the above")
    lines.append("```")
    lines.append("")

    return "\n".join(lines)


# ────────────────────────────────────────────────────────────────────
# Transcript output
# ────────────────────────────────────────────────────────────────────

def write_transcripts(cfg: CollectorConfig, transcripts):
    """Save full transcripts as separate files for `/earnings` to consume."""
    if not transcripts:
        return
    tx_dir = cfg.output_dir / "transcripts" / date.today().isoformat()
    tx_dir.mkdir(parents=True, exist_ok=True)
    for ticker, tx in transcripts.items():
        path = tx_dir / f"{ticker}_{tx.period}.md"
        with open(path, "w") as f:
            f.write(f"# {ticker} — {tx.period} earnings call\n\n")
            f.write(f"_Source: {tx.source}_  ")
            f.write(f"_URL: {tx.url or 'n/a'}_  ")
            f.write(f"_Confidence: {tx.confidence:.2f}_\n\n")
            f.write("---\n\n")
            f.write(tx.text)
        log.info(f"  wrote {path}")


# ────────────────────────────────────────────────────────────────────
# Entry point
# ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Daily market data collector")
    parser.add_argument("--watchlist", required=True, help="Path to watchlist.yaml")
    parser.add_argument(
        "--sources",
        default=str(Path(__file__).parent.parent / "config/data-sources.yaml"),
        help="Path to data-sources.yaml",
    )
    parser.add_argument("--output", default="./briefs/", help="Output dir for briefs")
    parser.add_argument("--days-ahead", type=int, default=7)
    parser.add_argument("--days-back", type=int, default=2)
    parser.add_argument(
        "--analyze",
        action="store_true",
        help="After collection, call Claude API to append an Analysis section",
    )
    parser.add_argument(
        "--analysis-model",
        default="claude-opus-4-7",
        help="Model for --analyze (default: claude-opus-4-7)",
    )
    args = parser.parse_args()

    # Load .env if present (silently no-op if dotenv unavailable)
    try:
        from dotenv import load_dotenv

        env_path = Path(args.sources).parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)
    except ImportError:
        pass

    cfg = load_config(args)

    log.info(f"Watchlist: {len(cfg.tickers)} tickers across {len(cfg.groups)} groups")
    log.info(f"Routing: transcripts → {cfg.routing.get('transcripts', {}).get('primary')}")

    log.info("=== Earnings calendar ===")
    upcoming, recent = collect_calendar(cfg)
    log.info(f"  upcoming: {len(upcoming)}, recent: {len(recent)}")

    log.info("=== Transcripts ===")
    transcripts = collect_transcripts(cfg, recent)
    write_transcripts(cfg, transcripts)

    log.info("=== Price action ===")
    moves = collect_price_action(cfg)
    log.info(f"  collected for {len(moves)} tickers")

    log.info("=== Rendering brief ===")
    brief = render_brief(cfg, upcoming, recent, transcripts, moves)
    today = date.today().isoformat()
    out_path = cfg.output_dir / f"{today}-morning.md"
    with open(out_path, "w") as f:
        f.write(brief)
    log.info(f"✓ wrote {out_path}")

    if args.analyze:
        log.info("=== Synthesizing analysis (Claude API) ===")
        try:
            from synthesize import synthesize

            synthesize(
                brief_path=out_path,
                watchlist_path=Path(args.watchlist).resolve(),
                inplace=True,
                model=args.analysis_model,
            )
        except Exception as e:
            log.error(f"Analysis failed: {e}")
            log.error("Brief was written; analysis section was not appended.")


if __name__ == "__main__":
    main()
