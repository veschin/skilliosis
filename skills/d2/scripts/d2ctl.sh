#!/usr/bin/env bash
# d2ctl.sh — client for local d2-server (http://localhost:3333)
set -euo pipefail

D2_SERVER="${D2_SERVER:-http://localhost:3333}"

usage() {
    cat >&2 <<'EOF'
Usage:
  d2ctl.sh health
  d2ctl.sh format <file.d2>
  d2ctl.sh audit <file.d2> [--layout tala|elk|dagre] [--style default|c4] [--auto-trace] [--best-seed]
  d2ctl.sh preview <file.d2> [/tmp/preview.png] [render flags]
  d2ctl.sh render <file.d2> <out.svg|out.png> [render flags]
  d2ctl.sh extract <file.png>

Render flags:
  --layout tala|elk|dagre  --style default|c4  --auto-trace  --best-seed
  --theme N  --dark-theme N  --scale F  --pad N  --sequence-width N
  --salt S  --sketch  --center  --no-xml-tag  --no-default-styles
EOF
    exit 1
}

parse_render_flags() {
    CURL_FLAGS=()
    while [ $# -gt 0 ]; do
        case "$1" in
            --layout)            [ $# -ge 2 ] || { echo "ERROR: $1 requires a value" >&2; exit 1; }; CURL_FLAGS+=(-d "layout=$2"); shift 2 ;;
            --style)             [ $# -ge 2 ] || { echo "ERROR: $1 requires a value" >&2; exit 1; }; CURL_FLAGS+=(-d "style=$2"); shift 2 ;;
            --auto-trace)        CURL_FLAGS+=(-d "auto-trace=true"); shift ;;
            --best-seed)         CURL_FLAGS+=(-d "best-seed=true"); shift ;;
            --theme)             [ $# -ge 2 ] || { echo "ERROR: $1 requires a value" >&2; exit 1; }; CURL_FLAGS+=(-d "theme=$2"); shift 2 ;;
            --dark-theme)        [ $# -ge 2 ] || { echo "ERROR: $1 requires a value" >&2; exit 1; }; CURL_FLAGS+=(-d "dark-theme=$2"); shift 2 ;;
            --scale)             [ $# -ge 2 ] || { echo "ERROR: $1 requires a value" >&2; exit 1; }; CURL_FLAGS+=(-d "scale=$2"); shift 2 ;;
            --pad)               [ $# -ge 2 ] || { echo "ERROR: $1 requires a value" >&2; exit 1; }; CURL_FLAGS+=(-d "pad=$2"); shift 2 ;;
            --sequence-width)    [ $# -ge 2 ] || { echo "ERROR: $1 requires a value" >&2; exit 1; }; CURL_FLAGS+=(-d "sequence-width=$2"); shift 2 ;;
            --salt)              [ $# -ge 2 ] || { echo "ERROR: $1 requires a value" >&2; exit 1; }; CURL_FLAGS+=(-d "salt=$2"); shift 2 ;;
            --sketch)            CURL_FLAGS+=(-d "sketch=true"); shift ;;
            --center)            CURL_FLAGS+=(-d "center=true"); shift ;;
            --no-xml-tag)        CURL_FLAGS+=(-d "no-xml-tag=true"); shift ;;
            --no-default-styles) CURL_FLAGS+=(-d "no-default-styles=true"); shift ;;
            *) echo "ERROR: unknown flag $1" >&2; exit 1 ;;
        esac
    done
}

cmd="${1:-}"
[ -n "$cmd" ] || usage
shift

case "$cmd" in
    health)
        curl -fsS --max-time 3 "$D2_SERVER/"
        echo ""
        ;;
    format)
        file="${1:-}"
        [ -f "$file" ] || usage
        tmp="$(mktemp /tmp/d2fmt.XXXXXX)"
        trap 'rm -f "$tmp"' EXIT
        code=$(curl -sS -w "%{http_code}" -o "$tmp" \
            -X POST "$D2_SERVER/format" \
            --data-urlencode "d2@${file}")
        if [ "$code" != "200" ]; then
            cat "$tmp" >&2
            exit 1
        fi
        cat "$tmp" > "$file"
        ;;
    audit)
        file="${1:-}"
        [ -f "$file" ] || usage
        shift
        parse_render_flags "$@"
        tmp="$(mktemp /tmp/d2audit.XXXXXX)"
        trap 'rm -f "$tmp"' EXIT
        code=$(curl -sS -w "%{http_code}" -o "$tmp" \
            -X POST "$D2_SERVER/audit" \
            --data-urlencode "d2@${file}" ${CURL_FLAGS[@]+"${CURL_FLAGS[@]}"})
        if [ "$code" != "200" ]; then
            cat "$tmp" >&2
            exit 1
        fi
        python3 -m json.tool "$tmp"
        python3 -c 'import json, sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d.get("ok") else 2)' "$tmp"
        ;;
    extract)
        file="${1:-}"
        [ -f "$file" ] || usage
        curl -fsS -X POST "$D2_SERVER/extract" -F "file=@${file}"
        ;;
    preview|render)
        in_file="${1:-}"
        [ -f "$in_file" ] || usage
        shift

        if [ "$cmd" = "preview" ]; then
            if [ $# -gt 0 ] && [[ "${1}" != --* ]]; then
                out_file="$1"
                shift
            else
                out_file="/tmp/$(basename "${in_file%.d2}").png"
            fi
        else
            out_file="${1:-}"
            [ -n "$out_file" ] || usage
            shift
        fi

        ext="${out_file##*.}"
        case "$ext" in
            svg|png) ep="$ext" ;;
            *) echo "ERROR: output must end in .svg or .png" >&2; exit 1 ;;
        esac

        parse_render_flags "$@"
        http_code=$(curl -sS -w "%{http_code}" -o "$out_file" \
            -X POST "$D2_SERVER/$ep" \
            --data-urlencode "d2@${in_file}" ${CURL_FLAGS[@]+"${CURL_FLAGS[@]}"})
        if [ "$http_code" != "200" ]; then
            echo "ERROR: d2-server returned HTTP $http_code" >&2
            cat "$out_file" >&2
            rm -f "$out_file"
            exit 1
        fi
        ;;
    *)
        usage
        ;;
esac
