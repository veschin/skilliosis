#!/usr/bin/env sh
# scan-personal.sh - READ-ONLY personal-marker battery for skill de-personalization.
# Usage: scan-personal.sh <dir> [extra-regex]
#   extra-regex: additional HARD pattern ("example-user|sample-project"), or PERSONAL_MARKERS env.
# Output: one JSON object {"ok":bool,"dir":str,"hard":[{file,line,text}],"soft":[...]} on stdout.
# Exit codes: 0 = scanned (hits possible), 1 = usage/IO error.
set -u

d="${1:-}"
if [ -z "$d" ] || [ ! -d "$d" ]; then
  printf '{"ok":false,"error":"not a directory: %s"}\n' "${d:-<none>}"
  exit 1
fi
extra="${2:-${PERSONAL_MARKERS:-}}"

HARD='/home/[a-zA-Z0-9_.-]+|/Users/[a-zA-Z0-9_.-]+|C:.Users|192\.168\.[0-9]+\.[0-9]+|10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}|agent://|history://|artifact://|memory://|local://|api[_-]?key|secret|password|пароль|BEGIN [A-Z ]*PRIVATE KEY|нах[уя]|насрал|пизд|бля[дт]|еба[нлт]|охуе|хуй'
SOFT='user order|rejected by user|user-calibrated|for this user|user demanded|user rejected|user showed|user wanted|20[0-9]{2}-[01][0-9]-[0-3][0-9]'
[ -n "$extra" ] && HARD="$HARD|$extra"

scan() {
  # $1 = regex -> NUL-separated "file\x1flines\x1ftext" triples on stdout
  grep -rniE -I --exclude-dir=.git --exclude='*.pyc' -e "$1" "$d" 2>/dev/null |
  python3 -c '
import sys, json
hits = []
for line in sys.stdin:
    line = line.rstrip("\n")
    if ":" not in line:
        continue
    path, rest = line.split(":", 1)
    if ":" not in rest:
        continue
    ln, text = rest.split(":", 1)
    hits.append({"file": path, "line": ln, "text": text[:200]})
print(json.dumps(hits, ensure_ascii=False))
'
}

h="$(scan "$HARD")"
s="$(scan "$SOFT")"
printf '{"ok":true,"dir":"%s","hard":%s,"soft":%s}\n' "$d" "${h:-[]}" "${s:-[]}"
