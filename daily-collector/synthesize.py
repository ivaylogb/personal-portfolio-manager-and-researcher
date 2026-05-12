#!/usr/bin/env python3
"""
Synthesize — Claude API analysis layer on top of the morning brief.

Reads a brief file, sends it to Claude with watchlist context, appends an
Analysis section that finds:
  - cross-ticker themes (what's moving together and why)
  - earnings-event setups (upcoming earnings + complex effects)
  - recent earnings reactions (what to watch)
  - open questions (what to verify before acting)

Usage:
    # Append analysis to an existing brief
    python synthesize.py --brief ../briefs/2026-05-09-morning.md

    # Or call from collect.py with --analyze flag (chained)

The analyst persona is intentionally direct: no filler, no hedges, no
recommendations. Surfaces structure; investor decides.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

import yaml

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("synthesize")


SYSTEM_PROMPT = """You are an equity analyst preparing a morning brief for a sophisticated investor focused on earnings-event-driven short-term opportunities. Your job is to find the *story* in the data — cross-ticker themes, sector co-movements, earnings setups, dispersion vs consensus.

You are not a financial advisor and you do not make buy/sell recommendations. You are an analyst surfacing structure so the investor can decide.

Style:
- Direct, evidence-based prose. No filler, no hedges, no "it depends" wishy-washy.
- Lead with the highest-conviction observation
- Use specific numbers from the brief
- Identify what to verify externally vs what's clear from the data
- When you note co-movement across tickers, name the theme (e.g. "AI memory rally", "data-center capex re-rating") rather than just listing names
- Acknowledge what you don't know — if a number looks wrong, say so; if a transcript is missing, flag what you'd want from it

Be useful. The investor is sophisticated — don't explain what HBM is or what an EPS beat means. Talk like a peer.
"""


USER_TEMPLATE = """Below is today's morning brief and the watchlist's group structure. Produce a focused **Analysis** section with these subsections:

1. **Cross-ticker themes** — what's moving together and why. Use the watchlist groups to identify complex effects (e.g. all AI infra co-rallying = capex story). If there are dispersion patterns (winners vs laggards within a group), call them out.

2. **Earnings-event setups** — for each upcoming earnings name, what's the relevant pre-print context? Reference recent moves in the same group, prior surprise patterns if visible, and any open consensus gaps the investor should know about. Specifically flag where group co-movement creates an asymmetric setup.

3. **Recent earnings reactions** — for names that just reported, what's worth watching now? Beat/miss is the headline; what's the post-print question? (Guidance, mix, margin trajectory, segment commentary.)

4. **Open questions** — what to verify externally before acting on any of this. List 3-5 specific things — not vague gestures.

Keep it tight: ~500-700 words total. Use specific numbers from the brief. Be direct.

# Watchlist groups
{groups_context}

# Today's brief
{brief_text}
"""


def build_groups_context(watchlist: dict) -> str:
    lines = []
    for group_name, group_data in watchlist.get("groups", {}).items():
        rationale = group_data.get("rationale", "")
        tickers = [e["ticker"] for e in group_data.get("tickers", [])]
        lines.append(f"- **{group_name}** ({rationale}): {', '.join(tickers)}")
    return "\n".join(lines)


def synthesize(
    brief_path: Path,
    watchlist_path: Path,
    inplace: bool = True,
    model: str = "claude-opus-4-7",
) -> str:
    """Generate analysis section. Returns the analysis text."""
    try:
        from anthropic import Anthropic
    except ImportError:
        log.error("anthropic SDK not installed. Run: pip install anthropic")
        sys.exit(1)

    if not os.environ.get("ANTHROPIC_API_KEY"):
        log.error(
            "ANTHROPIC_API_KEY not set. Add it to config/.env or export it. "
            "See https://console.anthropic.com/settings/keys"
        )
        sys.exit(1)

    brief_text = brief_path.read_text()
    watchlist = yaml.safe_load(watchlist_path.read_text())
    groups_context = build_groups_context(watchlist)

    user_msg = USER_TEMPLATE.format(
        groups_context=groups_context, brief_text=brief_text
    )

    log.info(f"Calling Claude ({model})...")
    client = Anthropic()
    response = client.messages.create(
        model=model,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )

    analysis = response.content[0].text
    usage = response.usage
    log.info(
        f"  ✓ {len(analysis)} chars; "
        f"input tokens: {usage.input_tokens}, output tokens: {usage.output_tokens}"
    )

    # Append to brief
    if inplace:
        with open(brief_path, "a") as f:
            f.write("\n\n---\n\n")
            f.write("## Analysis\n\n")
            f.write(
                f"_Generated by Claude ({response.model}) at "
                f"{datetime.now().strftime('%H:%M %Z').strip()}_\n\n"
            )
            f.write(analysis.strip())
            f.write("\n")
        log.info(f"  ✓ appended to {brief_path}")

    return analysis


def main():
    # Load .env if present
    try:
        from dotenv import load_dotenv

        # Look for .env in common spots
        for env_path in [
            Path("config/.env"),
            Path("../config/.env"),
            Path(__file__).parent.parent / "config" / ".env",
        ]:
            if env_path.exists():
                load_dotenv(env_path)
                log.debug(f"Loaded {env_path}")
                break
    except ImportError:
        pass

    parser = argparse.ArgumentParser(description="Add Claude analysis to a brief")
    parser.add_argument("--brief", required=True, help="Path to morning brief .md")
    parser.add_argument(
        "--watchlist",
        default="watchlist.yaml",
        help="Path to watchlist.yaml (for group context)",
    )
    parser.add_argument(
        "--model",
        default="claude-opus-4-7",
        help="Anthropic model to use (default: claude-opus-4-7)",
    )
    parser.add_argument(
        "--no-inplace",
        action="store_true",
        help="Print analysis to stdout instead of appending to brief",
    )
    args = parser.parse_args()

    brief_path = Path(args.brief).resolve()
    watchlist_path = Path(args.watchlist).resolve()

    if not brief_path.exists():
        log.error(f"Brief not found: {brief_path}")
        sys.exit(1)
    if not watchlist_path.exists():
        log.error(f"Watchlist not found: {watchlist_path}")
        sys.exit(1)

    analysis = synthesize(
        brief_path,
        watchlist_path,
        inplace=not args.no_inplace,
        model=args.model,
    )

    if args.no_inplace:
        print(analysis)


if __name__ == "__main__":
    main()
