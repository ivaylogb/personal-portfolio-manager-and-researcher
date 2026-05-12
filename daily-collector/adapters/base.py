"""
Adapter protocols.

Each data type (transcripts, prices, fundamentals, etc.) defines a Protocol
that any provider — free or paid — must implement. The orchestrator reads
config/data-sources.yaml and instantiates the configured provider, never
caring which one it actually got.

This is the seam that makes paid sources drop-in replacements.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol, Optional


# ────────────────────────────────────────────────────────────────────
# Shared result types
# ────────────────────────────────────────────────────────────────────

@dataclass
class TranscriptResult:
    ticker: str
    period: str          # e.g. "Q1-2026"
    text: str
    source: str          # which adapter produced this
    url: Optional[str] = None
    retrieved_at: Optional[datetime] = None
    confidence: float = 1.0   # 1.0 for verbatim, <1 for transcribed audio

    def __bool__(self) -> bool:
        return bool(self.text and self.text.strip())


@dataclass
class EarningsEvent:
    ticker: str
    date: date
    timing: str          # "BMO" | "AMC" | "DMH" (during market hours)
    period: str          # "Q1-2026"
    eps_estimate: Optional[float] = None
    revenue_estimate: Optional[float] = None
    eps_actual: Optional[float] = None
    revenue_actual: Optional[float] = None


@dataclass
class PriceBar:
    ticker: str
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: int


# ────────────────────────────────────────────────────────────────────
# Protocols (interfaces)
# ────────────────────────────────────────────────────────────────────

class TranscriptAdapter(Protocol):
    """Fetches earnings call transcripts for a given ticker + period."""

    name: str

    def fetch(
        self,
        ticker: str,
        period: str,
        *,
        url_hint: Optional[str] = None,
        audio_path: Optional[str] = None,
    ) -> Optional[TranscriptResult]:
        """
        Returns TranscriptResult if found, else None (caller falls back).

        url_hint:    direct link to a transcript page (Fool, SA, IR site)
        audio_path:  local audio file for Whisper-style adapters
        """
        ...


class CalendarAdapter(Protocol):
    """Fetches upcoming and recent earnings events."""

    name: str

    def upcoming(self, tickers: list[str], days_ahead: int = 7) -> list[EarningsEvent]:
        ...

    def recent(self, tickers: list[str], days_back: int = 2) -> list[EarningsEvent]:
        ...


class PriceAdapter(Protocol):
    """Fetches historical OHLCV price data."""

    name: str

    def history(
        self, ticker: str, start: date, end: date
    ) -> list[PriceBar]:
        ...


# ────────────────────────────────────────────────────────────────────
# Registry — populated by adapter modules at import time
# ────────────────────────────────────────────────────────────────────

_REGISTRY: dict[str, dict[str, object]] = {
    "transcripts": {},
    "calendar": {},
    "prices": {},
    "options": {},
    "fundamentals": {},
    "news": {},
    "filings": {},
    "estimates": {},
}


def register(category: str, name: str, instance: object) -> None:
    """Adapters call this at import time to make themselves discoverable."""
    if category not in _REGISTRY:
        raise ValueError(f"Unknown adapter category: {category}")
    _REGISTRY[category][name] = instance


def get(category: str, name: str) -> object:
    if name not in _REGISTRY.get(category, {}):
        available = list(_REGISTRY.get(category, {}).keys())
        raise KeyError(
            f"No adapter '{name}' registered for {category}. "
            f"Available: {available}"
        )
    return _REGISTRY[category][name]


def list_available(category: str) -> list[str]:
    return list(_REGISTRY.get(category, {}).keys())
