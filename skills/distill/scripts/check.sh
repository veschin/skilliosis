#!/usr/bin/env bash
# distill hard gate - facts-only discipline for distillate artifacts.
# usage: check.sh <distillate-file>
set -uo pipefail

file="${1:-}"
if [[ -z "$file" || ! -f "$file" ]]; then
  echo "usage: check.sh <distillate-file>" >&2
  exit 2
fi

status=0
header='^[[:space:]]*(#+[[:space:]]*)?([0-9]+[.)][[:space:]]*)?'

# 1. required sections (English or Russian headers)
require() {
  local label="$1" ru="$2"
  if ! grep -qiE "${header}($label|$ru)([[:space:]]|$)" "$file"; then
    echo "FAIL: missing section $label"
    status=1
  fi
}
require "REGISTRATION" "РЕГИСТРАЦИЯ"
require "FLOW" "ПОТОК"
require "FINDINGS" "НАХОДКИ"
require "THREATS" "УГРОЗЫ"
require "VERDICT" "ВЕРДИКТ"
require "REPRODUCTION" "ВОСПРОИЗВЕДЕНИЕ"

# 2. session-internal URIs - die with the session, not reproduction
if grep -Eq 'agent://|artifact://|history://' "$file"; then
  echo "FAIL: session-internal URI (agent:// artifact:// history://) - not reproduction:"
  grep -En 'agent://|artifact://|history://' "$file" | sed 's/^/  /'
  status=1
fi

# 3. hard opinion markers (unambiguous)
banned='\b(best|ideal|recommended|optimal|perfect|superior|лучш|идеальн|рекоменд|оптимальн|важн|ключев|критичн)'
hits="$(grep -EniE "$banned" "$file" || true)"
if [[ -n "$hits" ]]; then
  echo "FAIL: opinion wording (rewrite neutrally or anchor to a quote):"
  echo "$hits" | sed 's/^/  /'
  status=1
fi

# 4. every numbered FINDINGS item carries a provenance label
labels='QUOTE|OBSERVED|MEASURED|DERIVED|NOT FOUND'
fs="$(grep -niE "${header}(FINDINGS|НАХОДКИ)([[:space:]]|$)" "$file" | head -1 | cut -d: -f1)"
ts="$(grep -niE "${header}(THREATS|УГРОЗЫ)([[:space:]]|$)" "$file" | head -1 | cut -d: -f1)"
if [[ -n "$fs" && -n "$ts" && "$ts" -gt "$fs" ]]; then
  body="$(sed -n "$((fs+1)),$((ts-1))p" "$file")"
  unlabeled="$(echo "$body" | grep -E '^[[:space:]]*[0-9]+[.)]' | grep -EvE "$labels" | head -20 || true)"
  if [[ -n "$unlabeled" ]]; then
    echo "FAIL: FINDINGS items without provenance label (QUOTE/OBSERVED/MEASURED/DERIVED/NOT FOUND):"
    echo "$unlabeled" | sed 's/^/  /'
    status=1
  fi
fi

if [[ $status -eq 0 ]]; then echo "PASS"; fi
exit "$status"
