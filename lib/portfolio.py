"""
Shared portfolio loader.

Used by daily-collector, holdings-watch, and event-impact-skill.

Reads portfolio.yaml, normalizes types (handles quoted vs unquoted dates),
filters out example positions when needed, and exposes a small typed API.

Design notes:
  - Avg cost basis (no lot tracking) — simpler, matches retail use case.
  - thesis_tag is freeform but conventionally aligns with watchlist groups.
  - _status: example flag protects example data from triggering real alerts.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


@dataclass
class Position:
    ticker: str
    shares: float
    cost_basis: float                 # avg cost per share, USD
    entry_date: datetime.date
    thesis_tag: str = ""
    kind: str = "stock"               # "stock" | "etf" — ETFs skip earnings/8-K rules
    notes: str = ""
    is_example: bool = False
    rules: List[Dict[str, Any]] = field(default_factory=list)
    # closed positions only — None for open positions
    exit_date: Optional[datetime.date] = None
    exit_price: Optional[float] = None

    @property
    def is_closed(self) -> bool:
        return self.exit_date is not None

    @property
    def market_value(self) -> Optional[float]:
        """Cost-basis * shares. Real market value requires a price feed."""
        return self.shares * self.cost_basis if self.cost_basis else None


@dataclass
class WatchingEntry:
    """
    Non-held ticker on the daily decision sweep. Lighter than Position:
    no shares / cost_basis / entry_date required.
    """
    ticker: str
    thesis_tag: str = ""
    kind: str = "stock"                  # "stock" | "etf"
    notes: str = ""
    is_example: bool = False
    rules: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class JournalEntry:
    date: datetime.date
    ticker: str
    action: str                       # buy | sell | trim | add | open | close
    shares: float
    price: float
    rationale: str = ""
    is_example: bool = False


@dataclass
class Portfolio:
    positions: List[Position] = field(default_factory=list)
    watching: List[WatchingEntry] = field(default_factory=list)
    closed_positions: List[Position] = field(default_factory=list)
    journal: List[JournalEntry] = field(default_factory=list)
    contains_examples: bool = False
    owner: str = ""

    def open_tickers(self, *, exclude_examples: bool = True) -> List[str]:
        """Tickers in current open positions."""
        return [
            p.ticker for p in self.positions
            if not (exclude_examples and p.is_example)
        ]

    def watching_tickers(self, *, exclude_examples: bool = True) -> List[str]:
        return [
            w.ticker for w in self.watching
            if not (exclude_examples and w.is_example)
        ]

    def all_monitored_tickers(self, *, exclude_examples: bool = True) -> List[str]:
        """Union of open positions + watching, deduped, preserving order."""
        seen: set = set()
        out = []
        for t in self.open_tickers(exclude_examples=exclude_examples):
            if t not in seen:
                seen.add(t)
                out.append(t)
        for t in self.watching_tickers(exclude_examples=exclude_examples):
            if t not in seen:
                seen.add(t)
                out.append(t)
        return out

    def position(self, ticker: str) -> Optional[Position]:
        for p in self.positions:
            if p.ticker.upper() == ticker.upper():
                return p
        return None

    def watching_entry(self, ticker: str) -> Optional[WatchingEntry]:
        for w in self.watching:
            if w.ticker.upper() == ticker.upper():
                return w
        return None

    def by_thesis_tag(self, tag: str, *, exclude_examples: bool = True) -> List[Position]:
        return [
            p for p in self.positions
            if p.thesis_tag == tag and not (exclude_examples and p.is_example)
        ]


def _coerce_date(v) -> datetime.date:
    """Accept both YAML date and ISO-string forms. Raise on anything else."""
    if isinstance(v, datetime.date):
        return v
    if isinstance(v, str):
        try:
            return datetime.date.fromisoformat(v.strip())
        except ValueError as e:
            raise ValueError(f"Invalid date string {v!r} (expected YYYY-MM-DD)") from e
    raise TypeError(f"Date must be YYYY-MM-DD; got {type(v).__name__}: {v!r}")


def _coerce_float(v, *, default: float = 0.0) -> float:
    if v is None or v == "":
        return default
    return float(v)


def load(path: str | Path = "portfolio.yaml") -> Portfolio:
    """
    Load and normalize a portfolio file.

    Tolerant of:
      - Quoted vs unquoted dates
      - Missing optional fields (notes, _status)
      - Empty journal / closed_positions
      - Integer vs float share counts

    Strict on:
      - Missing required fields (ticker, shares, cost_basis, entry_date)
      - Malformed dates
      - Unknown action values in journal
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"portfolio.yaml not found at {path}")

    with path.open() as f:
        data = yaml.safe_load(f) or {}

    meta = data.get("meta") or {}

    positions = [
        _parse_position(p, kind="position", index=i)
        for i, p in enumerate(data.get("positions") or [])
    ]
    watching = [
        _parse_watching(w, index=i)
        for i, w in enumerate(data.get("watching") or [])
    ]
    closed_positions = [
        _parse_position(p, kind="closed_position", index=i)
        for i, p in enumerate(data.get("closed_positions") or [])
    ]
    journal = [
        _parse_journal(j, index=i)
        for i, j in enumerate(data.get("journal") or [])
    ]

    return Portfolio(
        positions=positions,
        watching=watching,
        closed_positions=closed_positions,
        journal=journal,
        contains_examples=bool(meta.get("contains_examples", False)),
        owner=str(meta.get("owner", "")),
    )


_VALID_ACTIONS = {"buy", "sell", "trim", "add", "open", "close"}


def _parse_position(d: dict, *, kind: str, index: int) -> Position:
    """`kind` here is the entry kind: 'position' or 'closed_position'."""
    where = f"{kind}[{index}]"
    required = {"ticker", "shares", "cost_basis", "entry_date"}
    missing = required - set(d.keys())
    if missing:
        raise ValueError(f"{where} missing required fields: {missing}")

    # Stock vs ETF kind (separate from the entry-kind above)
    asset_kind = str(d.get("kind", "stock")).lower()
    if asset_kind not in ("stock", "etf"):
        raise ValueError(
            f"{where} kind must be 'stock' or 'etf'; got {asset_kind!r}"
        )

    pos = Position(
        ticker=str(d["ticker"]).upper(),
        shares=_coerce_float(d["shares"]),
        cost_basis=_coerce_float(d["cost_basis"]),
        entry_date=_coerce_date(d["entry_date"]),
        thesis_tag=str(d.get("thesis_tag") or ""),
        kind=asset_kind,
        notes=str(d.get("notes") or ""),
        is_example=(d.get("_status") == "example"),
        rules=_validate_rules(d.get("rules") or [], where=where),
    )

    if kind == "closed_position":
        if "exit_date" not in d or "exit_price" not in d:
            raise ValueError(
                f"{where} (closed) missing exit_date or exit_price"
            )
        pos.exit_date = _coerce_date(d["exit_date"])
        pos.exit_price = _coerce_float(d["exit_price"])

    if pos.shares < 0:
        raise ValueError(f"{where} ({pos.ticker}) has negative shares: {pos.shares}")
    if pos.cost_basis < 0:
        raise ValueError(f"{where} ({pos.ticker}) has negative cost_basis: {pos.cost_basis}")

    return pos


def _parse_watching(d: dict, *, index: int) -> WatchingEntry:
    where = f"watching[{index}]"
    if "ticker" not in d:
        raise ValueError(f"{where} missing required field: ticker")
    kind = str(d.get("kind", "stock")).lower()
    if kind not in ("stock", "etf"):
        raise ValueError(f"{where} kind must be 'stock' or 'etf'; got {kind!r}")
    return WatchingEntry(
        ticker=str(d["ticker"]).upper(),
        thesis_tag=str(d.get("thesis_tag") or ""),
        kind=kind,
        notes=str(d.get("notes") or ""),
        is_example=(d.get("_status") == "example"),
        rules=_validate_rules(d.get("rules") or [], where=where),
    )


# Known rule types — kept here to avoid a circular import with lib.rules.
# When a new rule type is added in lib/rules.py, also add it here.
_KNOWN_RULE_TYPES = {
    "enter_if_below",
    "enter_if_drop_pct",
    "trim_if_above",
    "trim_if_above_pct",
    "exit_if_below",
    "add_if_below",
    "catalyst_proximity",
    "unusual_8k",
    "manual_review_if",
}


def _validate_rules(rules: List[Any], *, where: str) -> List[Dict[str, Any]]:
    """
    Light validation: each rule must be a dict with a known `type`.
    We don't validate type-specific params here — the rule classes do that
    on instantiation. This keeps the loader decoupled from rule internals.
    """
    if not isinstance(rules, list):
        raise ValueError(f"{where} rules must be a list; got {type(rules).__name__}")
    out: List[Dict[str, Any]] = []
    for i, r in enumerate(rules):
        sub = f"{where}.rules[{i}]"
        if not isinstance(r, dict):
            raise ValueError(f"{sub} must be a dict; got {type(r).__name__}")
        rtype = r.get("type")
        if not rtype:
            raise ValueError(f"{sub} missing required field: type")
        if rtype not in _KNOWN_RULE_TYPES:
            raise ValueError(
                f"{sub} unknown rule type {rtype!r}; "
                f"known: {sorted(_KNOWN_RULE_TYPES)}"
            )
        out.append(r)
    return out


def _parse_journal(d: dict, *, index: int) -> JournalEntry:
    where = f"journal[{index}]"
    required = {"date", "ticker", "action", "shares", "price"}
    missing = required - set(d.keys())
    if missing:
        raise ValueError(f"{where} missing required fields: {missing}")

    action = str(d["action"]).lower().strip()
    if action not in _VALID_ACTIONS:
        raise ValueError(
            f"{where} unknown action {action!r}; must be one of {sorted(_VALID_ACTIONS)}"
        )

    return JournalEntry(
        date=_coerce_date(d["date"]),
        ticker=str(d["ticker"]).upper(),
        action=action,
        shares=_coerce_float(d["shares"]),
        price=_coerce_float(d["price"]),
        rationale=str(d.get("rationale") or ""),
        is_example=(d.get("_status") == "example"),
    )


# ──────────────────────────────────────────────────────────────────────
# Self-test (run module directly to validate the default file)
# ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else "portfolio.yaml"
    p = load(path)

    print(f"Loaded {path}")
    print(f"  owner: {p.owner!r}")
    print(f"  contains_examples: {p.contains_examples}")
    print(f"  open positions: {len(p.positions)}")
    for pos in p.positions:
        marker = " (example)" if pos.is_example else ""
        rules = f" [{len(pos.rules)} rules]" if pos.rules else ""
        print(f"    {pos.ticker}: {pos.shares} sh @ ${pos.cost_basis} [{pos.thesis_tag}]{marker}{rules}")
    print(f"  watching: {len(p.watching)}")
    n_with_rules = sum(1 for w in p.watching if w.rules)
    print(f"    ({n_with_rules} with rules defined)")
    print(f"  closed positions: {len(p.closed_positions)}")
    print(f"  journal entries: {len(p.journal)}")
    real_tickers = p.open_tickers(exclude_examples=True)
    print(f"  real (non-example) open tickers: {real_tickers}")
    print(f"  monitored (positions ∪ watching): {len(p.all_monitored_tickers())}")
