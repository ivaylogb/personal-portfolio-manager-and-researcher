#!/usr/bin/env python3
"""
holdings-watch — agentic monitoring layer over your portfolio.

Runs N times daily (manual or via the schedule skill). On each run:
  1. Loads portfolio.yaml (skips example positions)
  2. Loads state.json (last seen filings + last run timestamp)
  3. Pulls SEC filings since last run for each held ticker
  4. Pulls today's price action and detects sigma moves
  5. Writes a delta alert file to briefs/alerts/YYYY-MM-DD-HHMM.md
  6. Updates state.json

Idempotent: re-running within the same period only adds NEW filings.

Usage (run on your Mac):
    python3 holdings-watch/watch.py
    python3 holdings-watch/watch.py --portfolio path/to/portfolio.yaml
    python3 holdings-watch/watch.py --dry-run        # don't write state
    python3 holdings-watch/watch.py --since 7        # look back N days

Environment:
    EDGAR_USER_AGENT    Required. Format: "name email@example.com"
                        Set in config/.env or shell.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from dataclasses import asdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

# Allow running from project root or from inside holdings-watch/
HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(HERE))

from lib.portfolio import load as load_portfolio  # noqa: E402
from adapters.sec_edgar import EdgarClient, Filing  # noqa: E402
from adapters.price_triggers import detect_alerts, PriceAlert  # noqa: E402

log = logging.getLogger("holdings-watch")

DEFAULT_STATE_PATH = HERE / "state.json"
DEFAULT_ALERTS_DIR = PROJECT_ROOT / "briefs" / "alerts"


# ────────────────────────────────────────────────────────────────────
# State management
# ────────────────────────────────────────────────────────────────────

def load_state(path: Path) -> dict:
    if not path.exists():
        return {"last_run": None, "seen_filings": {}}
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        log.warning("state.json corrupted; starting fresh")
        return {"last_run": None, "seen_filings": {}}


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, default=str))


# ────────────────────────────────────────────────────────────────────
# Core run loop
# ────────────────────────────────────────────────────────────────────

def collect_new_filings(
    client: EdgarClient,
    tickers: List[str],
    *,
    since: date,
    seen: Dict[str, List[str]],
) -> Dict[str, List[Filing]]:
    """
    For each ticker, fetch filings since `since`, filter out ones already
    in `seen` (keyed by accession number).
    Returns {ticker: [new_filings]}.
    """
    new_by_ticker: Dict[str, List[Filing]] = {}
    for ticker in tickers:
        cik = client.cik_for(ticker)
        if cik is None:
            log.warning("No CIK for %s — skipping (ETF or delisted?)", ticker)
            continue
        try:
            filings = client.recent_filings(
                cik, since=since, forms=["8-K", "4"]
            )
        except Exception as e:
            log.warning("EDGAR fetch failed for %s: %s", ticker, e)
            continue
        seen_acc = set(seen.get(ticker, []))
        new = [f for f in filings if f.accession not in seen_acc]
        if new:
            new_by_ticker[ticker] = new
    return new_by_ticker


def write_alert_file(
    path: Path,
    *,
    run_at: datetime,
    portfolio_owner: str,
    new_filings: Dict[str, List[Filing]],
    price_alerts: List[PriceAlert],
    held_tickers: List[str],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    n_filings = sum(len(v) for v in new_filings.values())
    has_anything = bool(n_filings or price_alerts)

    lines = [
        f"# Holdings alert — {run_at:%Y-%m-%d %H:%M}",
        "",
        f"_Owner: {portfolio_owner or '(unset)'}_  "
        f"_Watched: {len(held_tickers)} tickers_  "
        f"_New filings: {n_filings}_  "
        f"_Price alerts: {len(price_alerts)}_",
        "",
    ]

    if not has_anything:
        lines += [
            "Nothing material since last run. Watching: "
            + ", ".join(held_tickers) + ".",
        ]
        path.write_text("\n".join(lines) + "\n")
        return

    # ── Price alerts (most actionable) ──
    if price_alerts:
        lines += ["## Unusual price moves", ""]
        for a in price_alerts:
            arrow = "▲" if a.direction == "up" else "▼"
            rb = f"  _{a.range_break.replace('_', ' ')}_" if a.range_break else ""
            lines.append(
                f"- **{a.ticker}** {arrow} {a.daily_return:+.2%} "
                f"({a.sigma:+.1f}σ) — close ${a.last_close:.2f} "
                f"`[{a.severity}]`{rb}"
            )
        lines.append("")

    # ── SEC filings, grouped by severity ──
    if new_filings:
        all_flat = [(t, f) for t, fs in new_filings.items() for f in fs]
        all_flat.sort(key=lambda tf: (
            {"high": 0, "med": 1, "low": 2}[tf[1].severity],
            -tf[1].filing_date.toordinal(),
        ))
        lines += ["## New SEC filings", ""]
        current_sev = None
        for ticker, f in all_flat:
            if f.severity != current_sev:
                if current_sev is not None:
                    lines.append("")  # spacer before next severity heading
                current_sev = f.severity
                lines.append(f"### {current_sev.upper()} severity")
                lines.append("")
            items = (
                "  items: " + ", ".join(f.items) if f.items else ""
            )
            lines.append(
                f"- **{ticker}** — {f.form} filed {f.filing_date}{items}\n"
                f"  [{f.accession}]({f.url})"
            )
        lines.append("")

    # ── Footer ──
    lines += [
        "---",
        "",
        f"_Generated by holdings-watch at {run_at:%Y-%m-%d %H:%M:%S}_  ",
        f"_Tickers monitored: {', '.join(held_tickers)}_",
    ]
    path.write_text("\n".join(lines) + "\n")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1] if __doc__ else "")
    ap.add_argument(
        "--portfolio",
        default=str(PROJECT_ROOT / "portfolio.yaml"),
        help="Path to portfolio.yaml",
    )
    ap.add_argument(
        "--alerts-dir",
        default=str(DEFAULT_ALERTS_DIR),
        help="Where to write alert files",
    )
    ap.add_argument(
        "--state",
        default=str(DEFAULT_STATE_PATH),
        help="Path to state.json",
    )
    ap.add_argument(
        "--since",
        type=int,
        default=None,
        help="Look back N days (overrides state.last_run if set)",
    )
    ap.add_argument(
        "--sigma",
        type=float,
        default=2.0,
        help="Sigma threshold for price alerts",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Don't write state.json or alert file (preview only)",
    )
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    # ── Load portfolio ──
    portfolio = load_portfolio(args.portfolio)
    if portfolio.contains_examples:
        log.warning(
            "portfolio.yaml still contains example positions. "
            "Real-world alerts are skipped on examples (see _status flag)."
        )
    held = portfolio.open_tickers(exclude_examples=True)
    if not held:
        log.error(
            "No real (non-example) positions in %s. "
            "Edit portfolio.yaml and remove _status: example from your real holdings.",
            args.portfolio,
        )
        return 2

    log.info("Watching %d tickers: %s", len(held), ", ".join(held))

    # ── User-Agent for SEC ──
    user_agent = os.environ.get("EDGAR_USER_AGENT", "").strip()
    if not user_agent or "@" not in user_agent:
        log.error(
            "EDGAR_USER_AGENT not set. SEC requires this. "
            'Example: export EDGAR_USER_AGENT="Your Name your@email.com"'
        )
        return 2

    # ── State ──
    state_path = Path(args.state)
    state = load_state(state_path)

    if args.since is not None:
        since = date.today() - timedelta(days=args.since)
    elif state.get("last_run"):
        try:
            since = datetime.fromisoformat(state["last_run"]).date() - timedelta(days=1)
        except ValueError:
            since = date.today() - timedelta(days=7)
    else:
        since = date.today() - timedelta(days=7)
    log.info("Looking back to %s", since)

    # ── EDGAR ──
    client = EdgarClient(
        user_agent=user_agent,
        cache_dir=str(HERE / ".cache" / "edgar"),
    )
    try:
        client.refresh_ticker_cache()
    except Exception as e:
        log.error("Failed to refresh EDGAR ticker cache: %s", e)
        return 3

    seen = state.get("seen_filings", {})
    new_filings = collect_new_filings(
        client, held, since=since, seen=seen,
    )
    n_new = sum(len(v) for v in new_filings.values())
    log.info("Found %d new filings across %d tickers", n_new, len(new_filings))

    # ── Price triggers ──
    log.info("Computing price triggers (sigma >= %s)...", args.sigma)
    price_alerts = detect_alerts(held, sigma_threshold=args.sigma)
    log.info("Found %d price alerts", len(price_alerts))

    # ── Write alert file ──
    run_at = datetime.now()
    alert_path = Path(args.alerts_dir) / f"{run_at:%Y-%m-%d-%H%M}.md"

    if args.dry_run:
        log.info("[dry-run] would write alert to %s", alert_path)
        log.info("[dry-run] price alerts: %d, new filings: %d", len(price_alerts), n_new)
    else:
        write_alert_file(
            alert_path,
            run_at=run_at,
            portfolio_owner=portfolio.owner,
            new_filings=new_filings,
            price_alerts=price_alerts,
            held_tickers=held,
        )
        log.info("Wrote alert to %s", alert_path)

    # ── Update state ──
    if not args.dry_run:
        for ticker, fs in new_filings.items():
            seen.setdefault(ticker, []).extend(f.accession for f in fs)
            # Trim to the most recent 200 per ticker to keep the file bounded
            seen[ticker] = seen[ticker][-200:]
        state["seen_filings"] = seen
        state["last_run"] = run_at.isoformat()
        save_state(state_path, state)
        log.info("Updated state at %s", state_path)

    return 0 if (n_new or price_alerts) else 0  # success either way


if __name__ == "__main__":
    sys.exit(main())
