#!/usr/bin/env bash
#
# morning.sh — full daily run.
#
# Runs in order:
#   1. daily-collector  → briefs/YYYY-MM-DD-morning.md  (calendar + prices + transcripts + Opus analysis)
#   2. holdings-watch   → briefs/alerts/YYYY-MM-DD-HHMM.md  (SEC + price triggers since last run)
#   3. daily-decisions  → briefs/decisions/YYYY-MM-DD.md  (rules engine view)
#
# Outputs go to briefs/. Logs (stdout + stderr) go to briefs/logs/morning-YYYY-MM-DD.log.
#
# Usage:
#   ./morning.sh                  # run all three
#   ./morning.sh --skip-collector # skip step 1 (e.g. if it already ran today)
#   ./morning.sh --no-analyze     # run collector without Opus synthesis (fast)
#
# Required env vars (set in shell or config/.env):
#   ANTHROPIC_API_KEY    for daily-collector synthesis (Opus)
#   EDGAR_USER_AGENT     for holdings-watch SEC fetches  (e.g. "Your Name your@email.com")

set -uo pipefail

# Resolve project root to the script's directory
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"
cd "$SCRIPT_DIR"

DATE=$(date +%Y-%m-%d)
LOG_DIR="briefs/logs"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/morning-$DATE.log"

# Defaults
SKIP_COLLECTOR=0
ANALYZE_FLAG="--analyze"

# Args
for arg in "$@"; do
  case "$arg" in
    --skip-collector) SKIP_COLLECTOR=1 ;;
    --no-analyze)     ANALYZE_FLAG="" ;;
    -h|--help)
      sed -n '2,/^$/p' "$0" | sed 's/^# \?//'
      exit 0 ;;
    *) echo "Unknown arg: $arg" >&2; exit 2 ;;
  esac
done

# Source .env if present (provides ANTHROPIC_API_KEY, EDGAR_USER_AGENT)
if [[ -f config/.env ]]; then
  # shellcheck disable=SC1091
  set -a; . config/.env; set +a
fi

step() {
  printf "\n──── %s ────\n" "$1" | tee -a "$LOG"
}

run() {
  echo "+ $*" | tee -a "$LOG"
  "$@" 2>&1 | tee -a "$LOG"
  return ${PIPESTATUS[0]}
}

echo "morning.sh — $(date)" | tee "$LOG"

# 1. Daily collector
if [[ "$SKIP_COLLECTOR" -eq 0 ]]; then
  step "1/3  daily-collector"
  if [[ -z "${ANTHROPIC_API_KEY:-}" ]]; then
    echo "⚠ ANTHROPIC_API_KEY not set — Opus synthesis will fail. Skipping --analyze." | tee -a "$LOG"
    ANALYZE_FLAG=""
  fi
  # shellcheck disable=SC2086
  run python3 daily-collector/collect.py \
    --watchlist watchlist.yaml \
    --output briefs/ \
    $ANALYZE_FLAG \
    || echo "⚠ daily-collector exited non-zero" | tee -a "$LOG"
else
  step "1/3  daily-collector  (skipped)"
fi

# 2. Holdings-watch
step "2/3  holdings-watch"
if [[ -z "${EDGAR_USER_AGENT:-}" ]]; then
  echo "⚠ EDGAR_USER_AGENT not set — skipping holdings-watch." | tee -a "$LOG"
  echo "  Set in shell or config/.env: export EDGAR_USER_AGENT=\"Your Name you@email.com\"" | tee -a "$LOG"
else
  run python3 holdings-watch/watch.py \
    || echo "⚠ holdings-watch exited non-zero (may be normal if no real positions yet)" | tee -a "$LOG"
fi

# 3. Daily-decisions
step "3/3  daily-decisions"
run python3 daily-decisions/decide.py \
  || echo "⚠ daily-decisions exited non-zero" | tee -a "$LOG"

# Wrap up: list today's outputs
step "outputs"
echo "Today's files:" | tee -a "$LOG"
for f in \
  "briefs/$DATE-morning.md" \
  briefs/alerts/$DATE-*.md \
  "briefs/decisions/$DATE.md" \
; do
  if compgen -G "$f" > /dev/null; then
    for actual in $f; do
      printf "  %s  (%s)\n" "$actual" "$(wc -l < "$actual" 2>/dev/null || echo "?") lines" | tee -a "$LOG"
    done
  fi
done

echo "" | tee -a "$LOG"
echo "Log: $LOG" | tee -a "$LOG"
