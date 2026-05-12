"""
SEC EDGAR adapter — free, no API key.

Two endpoints:
  1. https://www.sec.gov/files/company_tickers.json
     - Maps ticker → CIK. Cached locally; refresh every 30 days.
  2. https://data.sec.gov/submissions/CIK{cik:010d}.json
     - Recent filings index per company. Includes form type, accession,
       filing date, primary document URL.

Rate limit: 10 req/s per IP. Holdings-watch is sequential and slow,
so we never approach this. We still throttle to be polite.

User-Agent: SEC requires this with a name + email. Configure in
personal-portfolio-manager-and-researcher config or env var. Without it: 403.

Notes:
  - The submissions endpoint returns the LAST 1000 filings (paged).
    Newest are in `filings.recent`. We only ever look at recent.
  - Filing dates are YYYY-MM-DD ISO strings.
  - 8-K item codes are in `items` field as comma-separated string.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Dict, List, Optional

import requests

log = logging.getLogger(__name__)

EDGAR_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
EDGAR_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
EDGAR_FILING_URL = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik:010d}&type={form}&dateb=&owner=include&count=10"

# Conservative throttle — 200ms = 5 req/s, well under the 10 req/s cap.
THROTTLE_SECONDS = 0.2

# 8-K Item codes that are usually material. Mapping to severity for ranking.
# Reference: SEC Form 8-K instructions.
ITEM_SEVERITY: Dict[str, str] = {
    # Section 1 — Registrant's Business and Operations
    "1.01": "high",   # Entry into a Material Definitive Agreement
    "1.02": "high",   # Termination of a Material Definitive Agreement
    "1.03": "high",   # Bankruptcy or Receivership
    "1.04": "high",   # Mine Safety
    # Section 2 — Financial Information
    "2.01": "high",   # Completion of Acquisition or Disposition of Assets
    "2.02": "med",    # Results of Operations (earnings) — covered elsewhere
    "2.03": "med",    # Material Direct Financial Obligation
    "2.04": "high",   # Triggering Events That Accelerate or Increase Obligation
    "2.05": "high",   # Costs Associated with Exit or Disposal Activities (layoffs)
    "2.06": "high",   # Material Impairments
    # Section 3 — Securities and Trading Markets
    "3.01": "high",   # Notice of Delisting or Failure to Satisfy Listing Rule
    "3.02": "med",    # Unregistered Sales of Equity Securities
    "3.03": "med",    # Material Modification to Rights of Security Holders
    # Section 4 — Matters Related to Accountants and Financial Statements
    "4.01": "high",   # Changes in Registrant's Certifying Accountant
    "4.02": "high",   # Non-Reliance on Previously Issued Financial Statements
    # Section 5 — Corporate Governance and Management
    "5.01": "high",   # Changes in Control
    "5.02": "high",   # Departure/Election of Officers (CEO change!)
    "5.03": "low",    # Amendments to Articles of Incorporation
    "5.04": "low",    # Temporary Suspension of Trading Under 401(k)
    "5.05": "low",    # Amendments to Code of Ethics
    "5.06": "med",    # Change in Shell Company Status
    "5.07": "low",    # Submission of Matters to Vote
    "5.08": "low",    # Shareholder Director Nominations
    # Section 6 — Asset-Backed Securities (skip, mostly trusts)
    # Section 7 — Reg FD
    "7.01": "med",    # Reg FD Disclosure (often material commentary)
    # Section 8 — Other Events
    "8.01": "med",    # Other Events (catch-all)
    # Section 9 — Financial Statements and Exhibits
    "9.01": "low",    # Financial Statements and Exhibits (just attachments)
}


@dataclass
class Filing:
    ticker: str
    cik: int
    form: str                # 8-K, 4, 13G/A, etc.
    filing_date: date
    accession: str           # e.g. 0001045810-26-000123
    primary_document: str    # e.g. nvda-20260507.htm
    items: List[str] = field(default_factory=list)  # 8-K item codes
    severity: str = "low"    # derived from items for 8-K, "med" otherwise

    @property
    def url(self) -> str:
        """Public URL for the primary filing document."""
        accession_no_dashes = self.accession.replace("-", "")
        return (
            f"https://www.sec.gov/Archives/edgar/data/"
            f"{self.cik}/{accession_no_dashes}/{self.primary_document}"
        )

    @property
    def filing_index_url(self) -> str:
        """URL for the filing index page (lists all docs in the filing)."""
        accession_no_dashes = self.accession.replace("-", "")
        return (
            f"https://www.sec.gov/Archives/edgar/data/"
            f"{self.cik}/{accession_no_dashes}/"
        )


class EdgarClient:
    """
    Thin EDGAR client. Handles ticker→CIK caching, throttling, and parsing.

    Usage:
        client = EdgarClient(user_agent="personal-portfolio-manager-and-researcher you@email.com")
        client.refresh_ticker_cache()        # call once on first use
        cik = client.cik_for("NVDA")
        filings = client.recent_filings(cik, since=date(2026, 5, 1))
    """

    def __init__(
        self,
        user_agent: str,
        cache_dir: str | Path = ".cache/edgar",
    ):
        if not user_agent or "@" not in user_agent:
            raise ValueError(
                "SEC requires a User-Agent with a contact email. "
                'Pass e.g. "personal-portfolio-manager-and-researcher you@example.com".'
            )
        self.user_agent = user_agent
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._ticker_to_cik: Optional[Dict[str, int]] = None

    # ───────────────────────────────────────────────────────────
    # ticker → CIK mapping
    # ───────────────────────────────────────────────────────────

    @property
    def _ticker_cache_path(self) -> Path:
        return self.cache_dir / "company_tickers.json"

    def refresh_ticker_cache(self, *, max_age_days: int = 30) -> None:
        """
        Download the master ticker→CIK file. Cached for max_age_days.
        New listings/delistings happen rarely, so 30 days is plenty.
        """
        cache_path = self._ticker_cache_path
        if cache_path.exists():
            age_days = (time.time() - cache_path.stat().st_mtime) / 86400
            if age_days < max_age_days:
                return

        log.info("Refreshing SEC ticker cache from %s", EDGAR_TICKERS_URL)
        r = requests.get(
            EDGAR_TICKERS_URL,
            headers={"User-Agent": self.user_agent, "Accept": "application/json"},
            timeout=30,
        )
        r.raise_for_status()
        cache_path.write_text(r.text)
        self._ticker_to_cik = None  # force reload

    def _load_ticker_map(self) -> Dict[str, int]:
        if self._ticker_to_cik is not None:
            return self._ticker_to_cik
        if not self._ticker_cache_path.exists():
            self.refresh_ticker_cache()
        raw = json.loads(self._ticker_cache_path.read_text())
        # Format: {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}, ...}
        self._ticker_to_cik = {
            row["ticker"].upper(): int(row["cik_str"])
            for row in raw.values()
        }
        return self._ticker_to_cik

    def cik_for(self, ticker: str) -> Optional[int]:
        """Return CIK for a ticker, or None if not found (e.g. ETF, delisted)."""
        return self._load_ticker_map().get(ticker.upper())

    # ───────────────────────────────────────────────────────────
    # Recent filings per company
    # ───────────────────────────────────────────────────────────

    def recent_filings(
        self,
        cik: int,
        *,
        since: date,
        forms: Optional[List[str]] = None,
    ) -> List[Filing]:
        """
        Return filings for a CIK on or after `since`. Optionally filter to
        specific form types (e.g. ["8-K", "4"]).
        """
        url = EDGAR_SUBMISSIONS_URL.format(cik=cik)
        time.sleep(THROTTLE_SECONDS)
        r = requests.get(
            url,
            headers={"User-Agent": self.user_agent, "Accept": "application/json"},
            timeout=30,
        )
        r.raise_for_status()
        data = r.json()
        ticker_list = data.get("tickers") or []
        ticker = ticker_list[0].upper() if ticker_list else ""
        recent = data.get("filings", {}).get("recent", {})
        if not recent:
            return []

        # Recent is a column-oriented dict: each key is a list of values aligned by index.
        n = len(recent.get("accessionNumber", []))
        filings = []
        for i in range(n):
            form = recent["form"][i]
            if forms and form not in forms:
                continue
            try:
                filing_date = date.fromisoformat(recent["filingDate"][i])
            except (KeyError, ValueError):
                continue
            if filing_date < since:
                # filings list is newest-first; once we go past `since`, stop
                break
            items_str = recent.get("items", [""] * n)[i] or ""
            items = [s.strip() for s in items_str.split(",") if s.strip()]
            severity = _severity_for(form, items)
            filings.append(Filing(
                ticker=ticker,
                cik=cik,
                form=form,
                filing_date=filing_date,
                accession=recent["accessionNumber"][i],
                primary_document=recent.get("primaryDocument", [""] * n)[i],
                items=items,
                severity=severity,
            ))
        return filings


def _severity_for(form: str, items: List[str]) -> str:
    """Map a filing to severity ranking for alert ordering."""
    if form == "8-K":
        # Pick highest severity among the items
        levels = [ITEM_SEVERITY.get(it, "low") for it in items]
        if "high" in levels:
            return "high"
        if "med" in levels:
            return "med"
        return "low"
    if form == "4":
        return "med"  # Form 4 = insider transaction, always worth a look
    if form in ("13D", "13G", "13D/A", "13G/A"):
        return "high"
    if form in ("10-K", "10-Q"):
        return "low"  # already covered by daily-collector earnings flow
    return "low"


# ────────────────────────────────────────────────────────────────────
# CLI / self-test
# ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    import os
    import sys

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    ap = argparse.ArgumentParser(description="EDGAR adapter self-test")
    ap.add_argument("ticker", nargs="?", default="NVDA")
    ap.add_argument("--days", type=int, default=30, help="Look back this many days")
    ap.add_argument(
        "--user-agent",
        default=os.environ.get(
            "EDGAR_USER_AGENT",
            "personal-portfolio-manager-and-researcher test@example.com",
        ),
    )
    args = ap.parse_args()

    client = EdgarClient(user_agent=args.user_agent)
    cik = client.cik_for(args.ticker)
    if not cik:
        print(f"❌ No CIK for {args.ticker}")
        sys.exit(1)
    print(f"✓ {args.ticker} → CIK {cik}")

    from datetime import timedelta
    since = date.today() - timedelta(days=args.days)
    filings = client.recent_filings(cik, since=since)
    print(f"\n{len(filings)} filings since {since}:")
    for f in filings[:20]:
        items_str = f" items={','.join(f.items)}" if f.items else ""
        print(f"  [{f.severity:4s}] {f.filing_date} {f.form:8s}{items_str}")
        print(f"         {f.url}")
