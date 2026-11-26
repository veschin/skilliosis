#!/usr/bin/env bash
# scout-deps.sh - check availability of tools needed by convert-md-org.py
# Read-only, never mutates. Outputs JSON with status for each dependency.
set -uo pipefail

check_ok() { [ -n "$1" ] && echo "true" || echo "false"; }
check_val() { [ -n "$1" ] && echo "\"$1\"" || echo "null"; }

pandoc_info=$(pandoc --version 2>/dev/null | head -1 || true)
xelatex_info=$(xelatex --version 2>/dev/null | head -1 || true)
python_info=$(python3 --version 2>/dev/null || true)
lib_font=$(fc-list "Libertinus Serif" 2>/dev/null | head -1 || true)
agave_font=$(fc-list "Agave" 2>/dev/null | head -1 || true)

pandoc_ok=$(check_ok "$pandoc_info")
xelatex_ok=$(check_ok "$xelatex_info")
python_ok=$(check_ok "$python_info")
lib_ok=$(check_ok "$lib_font")
agave_ok=$(check_ok "$agave_font")

pandoc_val=$(check_val "$pandoc_info")
xelatex_val=$(check_val "$xelatex_info")
python_val=$(check_val "$python_info")

cat <<EOF
{
  "pandoc":     {"ok": $pandoc_ok, "version": $pandoc_val},
  "xelatex":    {"ok": $xelatex_ok, "version": $xelatex_val},
  "python3":    {"ok": $python_ok, "version": $python_val},
  "fonts": {
    "libertinus_serif": "$([ -n "$lib_font" ] && echo "ok" || echo "missing: pacman -S libertinus-fonts")",
    "agave":            "$([ -n "$agave_font" ] && echo "ok" || echo "missing: install agave-font")"
  }
}
EOF
