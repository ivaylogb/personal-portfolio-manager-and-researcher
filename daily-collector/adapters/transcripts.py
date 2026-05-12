"""
Transcript adapters.

Each adapter accepts a URL (or audio path) and produces a TranscriptResult.
URL *discovery* — finding the right transcript page for a ticker+period —
lives in the orchestrator (collect.py), which uses Anthropic's web_search
tool. That's a much more robust approach than scraping index pages, which
break when sites change layout or serve different HTML to bots.

Tier 0 free strategies:
  1. motley_fool       — scrape Fool transcript article (orchestrator finds URL)
  2. seeking_alpha_free — scrape SA article if URL provided (often paywalled)
  3. whisper_local     — DIY: transcribe a local audio file via openai-whisper

Tier 4 paid:
  4. aiera             — stubbed; biggest single unlock when key lands
"""

from __future__ import annotations

import logging
import os
import re
from datetime import datetime, timezone
from typing import Optional

import requests

from adapters.base import TranscriptAdapter, TranscriptResult, register

log = logging.getLogger(__name__)

# Browser-ish UA — Fool/SA serve different HTML to obviously-bot UAs.
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36"
)


def _now_utc() -> datetime:
    """datetime.utcnow() is deprecated in 3.12+; use tz-aware now."""
    return datetime.now(timezone.utc)


def _scrape_paragraphs(html: str) -> str:
    """
    Extract concatenated <p> text from typical article HTML.
    Tries article-body / article-content classes first, then <article>,
    then falls back to all <p> in the document.
    """
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        log.error("beautifulsoup4 not installed.")
        return ""
    soup = BeautifulSoup(html, "html.parser")
    body = (
        soup.find("div", class_=re.compile("article-body|article-content", re.I))
        or soup.find("article")
        or soup
    )
    paragraphs = [p.get_text(" ", strip=True) for p in body.find_all("p")]
    return "\n\n".join(p for p in paragraphs if p)


# ────────────────────────────────────────────────────────────────────
# 1. Motley Fool — scrape a transcript article URL
# ────────────────────────────────────────────────────────────────────

class MotleyFoolTranscriptAdapter:
    """
    Given a URL on fool.com, parses the transcript article body. URL
    discovery is the orchestrator's responsibility (see collect.py:
    discover_transcript_urls). If no URL is provided here, returns None
    and the chain falls through to the next adapter.
    """

    name = "motley_fool"

    def fetch(
        self,
        ticker: str,
        period: str,
        *,
        url_hint: Optional[str] = None,
        audio_path: Optional[str] = None,
    ) -> Optional[TranscriptResult]:
        if not (url_hint and "fool.com" in url_hint):
            return None
        try:
            resp = requests.get(
                url_hint, headers={"User-Agent": USER_AGENT}, timeout=20
            )
            resp.raise_for_status()
        except Exception as e:
            log.debug(f"Fool fetch failed for {url_hint}: {e}")
            return None

        text = _scrape_paragraphs(resp.text)
        if len(text) < 800:
            # Fool transcripts are typically 30k+ chars. <800 = paywall page,
            # error page, or non-transcript article.
            log.debug(f"Fool page too short ({len(text)} chars), skipping")
            return None

        return TranscriptResult(
            ticker=ticker,
            period=period,
            text=text,
            source=self.name,
            url=url_hint,
            retrieved_at=_now_utc(),
            confidence=1.0,
        )


# ────────────────────────────────────────────────────────────────────
# 2. Seeking Alpha (free tier) — best-effort, often paywalled
# ────────────────────────────────────────────────────────────────────

class SeekingAlphaFreeTranscriptAdapter:
    name = "seeking_alpha_free"

    def fetch(
        self,
        ticker: str,
        period: str,
        *,
        url_hint: Optional[str] = None,
        audio_path: Optional[str] = None,
    ) -> Optional[TranscriptResult]:
        if not (url_hint and "seekingalpha.com" in url_hint):
            return None
        try:
            resp = requests.get(
                url_hint, headers={"User-Agent": USER_AGENT}, timeout=20
            )
            if resp.status_code in (401, 403, 429):
                # Paywalled or rate-limited — fall through silently
                return None
            resp.raise_for_status()
        except Exception as e:
            log.debug(f"SA fetch failed: {e}")
            return None

        text = _scrape_paragraphs(resp.text)
        if len(text) < 800:
            return None

        return TranscriptResult(
            ticker=ticker,
            period=period,
            text=text,
            source=self.name,
            url=url_hint,
            retrieved_at=_now_utc(),
            confidence=1.0,
        )


# ────────────────────────────────────────────────────────────────────
# 3. Whisper local — transcribe audio file when present
# ────────────────────────────────────────────────────────────────────

class WhisperLocalTranscriptAdapter:
    """
    Last-resort free option: transcribe a local audio file via openai-whisper.

    Notes on real-world usability:
      - Most large-cap companies use webcast services that don't expose
        directly downloadable audio. So Whisper is mostly a *manual* path —
        download the IR replay yourself, then call this adapter with the
        file path.
      - Cost: free (runs locally).
      - Quality: ~95% with `base` or `small` model on clean audio.
      - Speed:  ~1x realtime on CPU; ~5-10x faster on Apple Silicon / GPU.
      - Requires `ffmpeg` on PATH.
    """

    name = "whisper_local"

    def fetch(
        self,
        ticker: str,
        period: str,
        *,
        url_hint: Optional[str] = None,
        audio_path: Optional[str] = None,
    ) -> Optional[TranscriptResult]:
        if not audio_path:
            return None
        if not os.path.exists(audio_path):
            log.warning(f"Whisper: audio file not found: {audio_path}")
            return None
        try:
            import whisper
        except ImportError:
            log.error(
                "openai-whisper not installed. "
                "pip install openai-whisper (and ensure ffmpeg is on PATH)"
            )
            return None

        model_name = os.environ.get("WHISPER_MODEL", "base")
        try:
            log.info(f"Whisper: loading model '{model_name}'…")
            model = whisper.load_model(model_name)
            log.info(f"Whisper: transcribing {audio_path}…")
            result = model.transcribe(audio_path, fp16=False)
        except Exception as e:
            log.error(f"Whisper transcription failed: {e}")
            return None

        text = (result.get("text") or "").strip()
        if not text:
            return None

        return TranscriptResult(
            ticker=ticker,
            period=period,
            text=text,
            source=self.name,
            url=audio_path,
            retrieved_at=_now_utc(),
            # Whisper has small word-level errors and no speaker tags
            confidence=0.85,
        )


# ────────────────────────────────────────────────────────────────────
# 4. Aiera (paid) — stub. Implement when AIERA_API_KEY lands.
# ────────────────────────────────────────────────────────────────────

class AieraTranscriptAdapter:
    """
    Paid MCP. Largest single unlock for transcript quality:
      - Real-time during the live call (no 24-48hr lag)
      - Structured Q&A tagging (speaker roles, prepared vs Q&A sections)
      - Archive across thousands of tickers
      - Direct MCP support in the Anthropic financial-services repo

    When AIERA_API_KEY lands:
      1. Verify the API surface against current Aiera docs
      2. Implement fetch() against their REST endpoint
      3. Set transcripts.primary = aiera in config/data-sources.yaml
      4. motley_fool drops to fallback
    """

    name = "aiera"

    def fetch(
        self,
        ticker: str,
        period: str,
        *,
        url_hint: Optional[str] = None,
        audio_path: Optional[str] = None,
    ) -> Optional[TranscriptResult]:
        if not os.environ.get("AIERA_API_KEY"):
            return None  # silent skip — caller falls through

        # ── IMPLEMENT WHEN KEY LANDS ──
        # Pseudocode (verify against current Aiera docs):
        #
        #   resp = requests.get(
        #       "https://api.aiera.com/v1/transcripts",
        #       params={"ticker": ticker, "period": period},
        #       headers={"Authorization": f"Bearer {api_key}"},
        #       timeout=30,
        #   )
        #   resp.raise_for_status()
        #   payload = resp.json()
        #   text = payload["transcript"]["text"]
        #   return TranscriptResult(
        #       ticker=ticker, period=period, text=text,
        #       source="aiera", url=payload.get("url"),
        #       retrieved_at=_now_utc(), confidence=1.0,
        #   )

        raise NotImplementedError(
            "Aiera adapter not yet wired. AIERA_API_KEY is set; implement "
            "fetch() against current Aiera API docs."
        )


# ────────────────────────────────────────────────────────────────────
# Register
# ────────────────────────────────────────────────────────────────────

register("transcripts", "motley_fool", MotleyFoolTranscriptAdapter())
register("transcripts", "seeking_alpha_free", SeekingAlphaFreeTranscriptAdapter())
register("transcripts", "whisper_local", WhisperLocalTranscriptAdapter())
register("transcripts", "aiera", AieraTranscriptAdapter())
