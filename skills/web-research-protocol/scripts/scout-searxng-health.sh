#!/usr/bin/env bash
# Read-only SearXNG API health check. JSON to stdout in every state.

set -uo pipefail

ENDPOINT="${1:-${SEARXNG_ENDPOINT:-}}"
QUERY="${2:-searxng}"
TIMEOUT="${SEARXNG_SCOUT_TIMEOUT:-15}"
RESPONSE=$(mktemp /tmp/searxng-health.XXXXXX)
trap 'rm -f "$RESPONSE"' EXIT

emit_failure() {
    local code="$1"
    local format="$2"
    local error="$3"
    jq -n \
        --arg endpoint "$ENDPOINT" \
        --arg code "$code" \
        --arg format "$format" \
        --arg error "$error" \
        '{
          ok: false,
          reachable: false,
          endpoint: $endpoint,
          http_code: $code,
          json_format: $format,
          result_count: null,
          engines_returning_results: [],
          unresponsive_engines: [],
          error: $error
        }'
}

case "$ENDPOINT" in
    *[?@#]*) ENDPOINT="";;
    http://?*|https://?*) ;;
    *) ENDPOINT="";;
esac
if [[ -z "$ENDPOINT" ]]; then
    emit_failure "000" "unknown" "provide an HTTP(S) endpoint without credentials, query or fragment"
    exit 1
fi

HTTP_CODE="000"
if ! HTTP_CODE=$(curl -q -sS -o "$RESPONSE" -w '%{http_code}' --max-time "$TIMEOUT" \
    --get --data-urlencode "q=${QUERY}" --data-urlencode 'format=json' \
    "${ENDPOINT%/}/search" 2>/dev/null); then
    emit_failure "${HTTP_CODE:-000}" "unknown" "request failed or timed out"
    exit 1
fi

if [ "$HTTP_CODE" != "200" ]; then
    emit_failure "$HTTP_CODE" "unknown" "unexpected HTTP status"
    exit 1
fi

if ! jq -e '.results | type == "array"' "$RESPONSE" >/dev/null 2>&1; then
    emit_failure "$HTTP_CODE" "invalid" "response is not SearXNG JSON with a results array"
    exit 1
fi

RESULT_COUNT=$(jq '.results | length' "$RESPONSE")
ENGINES=$(jq '[.results[]?.engine | select(type == "string")] | unique | sort' "$RESPONSE")
UNRESPONSIVE=$(jq '[.unresponsive_engines[]? | {engine: (.[0] // null), reason: (.[1] // null)}]' "$RESPONSE")

jq -n \
    --arg endpoint "$ENDPOINT" \
    --arg code "$HTTP_CODE" \
    --argjson result_count "$RESULT_COUNT" \
    --argjson engines "$ENGINES" \
    --argjson unresponsive "$UNRESPONSIVE" \
    '{
      ok: true,
      reachable: true,
      endpoint: $endpoint,
      http_code: $code,
      json_format: "ok",
      result_count: $result_count,
      engines_returning_results: $engines,
      unresponsive_engines: $unresponsive,
      error: null
    }'
