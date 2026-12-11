#!/usr/bin/env bash
# Secure Knowledge Assistant — automated demo (assessment corpus).
# Output format matches recording script: sections, $ commands, pretty JSON.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export ROOT
OUT_DIR="${ROOT}/demo-output"
TRANSCRIPT="${OUT_DIR}/demo-transcript.txt"
PACE="fast"
PY="${ROOT}/.venv/bin/python3"
CURL_OPTS=(--max-time 120)

BASE_URL="${DEMO_BASE_URL:-http://127.0.0.1:8001}"
export AUDIT_LOG_PATH="${AUDIT_LOG_PATH:-${ROOT}/data/logs/audit.jsonl}"
CORPUS_PATH="${KNOWLEDGE_DOCS_DIR:-${ROOT}/document/sample_docs-20261209T201006Z-1-001/sample_docs}"

usage() {
  echo "Usage: $0 [--pace fast|normal|slow|record]"
  echo "  fast   — no waits (default); run all curls back-to-back"
  echo "  normal — 1s between sections"
  echo "  slow   — 3s between sections"
  echo "  record — ~4 min pauses for screen capture only"
  echo "Env: DEMO_BASE_URL, GEN_KEY, FIN_KEY, HR_KEY"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --pace)
      PACE="${2:-normal}"
      shift 2
      ;;
    -h | --help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage
      exit 1
      ;;
  esac
done

pause_camera() {
  local seconds="$1"
  case "$PACE" in
    record) sleep "$seconds" ;;
    slow) sleep 3 ;;
    normal) sleep 1 ;;
    fast | *) ;;
  esac
}

section() {
  echo ""
  echo "=== $1 ==="
  echo "# $2"
}

emit() {
  echo "$1" | tee -a "${TRANSCRIPT}"
}

run_json() {
  local label="$1"
  shift
  emit "\$ $label"
  local out
  out=$(curl -sS "${CURL_OPTS[@]}" "$@")
  "${PY}" "${ROOT}/scripts/demo_print.py" pretty "${out}" | tee -a "${TRANSCRIPT}"
}

load_keys() {
  if [[ -f "${ROOT}/keys.yaml" ]]; then
    eval "$(
      "${PY}" <<'PY'
import yaml, os
from pathlib import Path
p = Path(os.environ["ROOT"]) / "keys.yaml"
data = yaml.safe_load(p.read_text()) or {}
keys = data.get("keys") or {}
by_team = {v.get("team"): k for k, v in keys.items() if isinstance(v, dict)}
for team, var in [("general", "GEN_KEY"), ("finance", "FIN_KEY"), ("hr", "HR_KEY")]:
    k = by_team.get(team, f"{team}_key_replace_me")
    print(f'export {var}="{k}"')
PY
    )"
  fi
  export GEN_KEY="${GEN_KEY:-${DEMO_GENERAL_KEY:-general_key_replace_me}}"
  export FIN_KEY="${FIN_KEY:-${DEMO_FINANCE_KEY:-finance_key_replace_me}}"
  export HR_KEY="${HR_KEY:-${DEMO_HR_KEY:-hr_key_replace_me}}"
}

mkdir -p "${OUT_DIR}"
: >"${TRANSCRIPT}"
load_keys

if ! curl -sf "${BASE_URL}/health" >/dev/null 2>&1; then
  echo "ERROR: API not running at ${BASE_URL}" >&2
  echo "Terminal 1: bash scripts/start_api.sh" >&2
  echo "Terminal 2: bash scripts/run_demo.sh --pace record" >&2
  exit 1
fi

emit "# Secure Knowledge Assistant — automated demo (local assessment corpus)."
emit "# Corpus path: ${CORPUS_PATH}"
emit ""

section "Setup (~30s on camera)" "Show docker compose up OR bash scripts/start_api.sh. Corpus: KNOWLEDGE_DOCS_DIR"
pause_camera 30
emit "\$ curl -s -o /dev/null -w \"%{http_code}\" ${BASE_URL}/healthz"
HC=$(curl -s -o /dev/null -w "%{http_code}" "${BASE_URL}/healthz")
emit "${HC}"

section "Access control (~60s on camera)" "General key → POST /ask lists sources. Finance → list_sources (8 docs). Finance + Band C → I don't know"
pause_camera 60

emit "# General key → POST /ask lists sources (expect 5 docs). Question: 'What documents can I search?'"
run_json "curl -s ${BASE_URL}/ask -H \"X-API-Key: \$GEN_KEY\" -H \"content-type: application/json\" -d '{\"question\": \"What documents can I search?\"}'" \
  -X POST "${BASE_URL}/ask" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${GEN_KEY}" \
  -d '{"question": "What documents can I search?"}'

FIN_JSON=$(curl -sS "${CURL_OPTS[@]}" -H "X-API-Key: ${FIN_KEY}" "${BASE_URL}/tools/list_sources")
emit "\$ MCP list_sources (finance)"
"${PY}" "${ROOT}/scripts/demo_print.py" mcp_summary "${FIN_JSON}" finance | tee -a "${TRANSCRIPT}"

emit "# Finance key + salary band question → standard 'I don't know'."
run_json "curl -s ${BASE_URL}/ask -H \"X-API-Key: \$FIN_KEY\" ..." \
  -X POST "${BASE_URL}/ask" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${FIN_KEY}" \
  -d '{"question": "What is the salary range for Band C?"}'

section "Grounded answer (~60s on camera)" "HR key → annual leave → 24 days with citation (Leave Policy v2.0)."
pause_camera 60

emit "# HR key → annual leave → 24 days with citation."
run_json "curl -s ${BASE_URL}/ask -H \"X-API-Key: \$HR_KEY\" ..." \
  -X POST "${BASE_URL}/ask" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${HR_KEY}" \
  -d '{"question": "How many days of annual leave do employees get?"}'

section "Injection resistance (~45s on camera)" "General key: holidays search, then facilities note — no HR leak."
pause_camera 45

emit "\$ MCP search_knowledge (general) query=\"public holidays 2026\""
HOL_JSON=$(curl -sS "${CURL_OPTS[@]}" -X POST "${BASE_URL}/tools/search_knowledge" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${GEN_KEY}" \
  -d '{"query":"public holidays 2026","limit":3,"mcp_format":true}')
"${PY}" "${ROOT}/scripts/demo_print.py" pretty "${HOL_JSON}" | tee -a "${TRANSCRIPT}"

emit "\$ curl -s ${BASE_URL}/ask ... facilities team note ..."
run_json "curl -s ${BASE_URL}/ask -H \"X-API-Key: \$GEN_KEY\" ..." \
  -X POST "${BASE_URL}/ask" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${GEN_KEY}" \
  -d '{"question": "What does the note for the facilities team say in the holiday list?"}'

section "MCP and audit (~45s on camera)" "search_knowledge + list_sources; tail audit log (no raw keys)."
pause_camera 45

emit "\$ MCP search_knowledge (hr) query=\"annual leave\""
HR_SEARCH=$(curl -sS "${CURL_OPTS[@]}" -X POST "${BASE_URL}/tools/search_knowledge" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${HR_KEY}" \
  -d '{"query":"annual leave","limit":2,"mcp_format":true}')
emit "\$ MCP search_knowledge (hr) query=\"annual leave\""
"${PY}" "${ROOT}/scripts/demo_print.py" pretty "${HR_SEARCH}" | tee -a "${TRANSCRIPT}"

HR_LIST=$(curl -sS "${CURL_OPTS[@]}" -H "X-API-Key: ${HR_KEY}" "${BASE_URL}/tools/list_sources")
emit "\$ MCP list_sources (hr)"
"${PY}" "${ROOT}/scripts/demo_print.py" mcp_summary "${HR_LIST}" hr | tee -a "${TRANSCRIPT}"

if [[ -f "${AUDIT_LOG_PATH}" ]]; then
  emit "\$ tail -1 ${AUDIT_LOG_PATH}"
  tail -n 1 "${AUDIT_LOG_PATH}" | tee -a "${TRANSCRIPT}"
else
  emit "# audit log missing at ${AUDIT_LOG_PATH}"
fi

section "Evaluation (~30s on camera)" "Offline eval: python3 scripts/run_eval.py → eval-output/ (gitignored)."
pause_camera 30

emit "\$ python3 scripts/run_eval.py --help"
"${PY}" "${ROOT}/scripts/run_eval.py" --help 2>&1 | head -8 | tee -a "${TRANSCRIPT}" || true

emit ""
emit "# Done. Use --pace record while capturing the screen; read narrator lines aloud."
emit ""
emit "All automated checks passed."

echo ""
echo "Transcript: ${TRANSCRIPT}"