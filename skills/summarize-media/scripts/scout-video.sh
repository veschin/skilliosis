#!/usr/bin/env bash
# scout-video.sh - READ-ONLY. Enumerate video metadata + available caption tracks.
# Never downloads media. Output: one JSON object to stdout.
# Usage: scout-video.sh <url>
set -uo pipefail

url="${1:-}"
if [[ -z "$url" ]]; then
  printf '{"error":"missing url argument"}\n'
  exit 1
fi

# Ignore user configuration; this path never opens a browser profile.
if ! json="$(yt-dlp --ignore-config --no-playlist --skip-download --no-warnings --dump-json -- "$url" 2>/dev/null)" ||
    [[ -z "$json" ]]; then
  printf '{"error":"yt-dlp anonymous metadata extraction failed"}\n'
  exit 1
fi

printf '%s' "$json" | jq '{ok:true, auth:"plain",
  extractor:.extractor_key,
  title:.title,
  uploader:(.uploader // .channel // null),
  upload_date:.upload_date,
  duration_seconds:.duration,
  is_live:(.is_live // false),
  original_language:(.language // null),
  has_manual_subs:((.subtitles // {} | length) > 0),
  has_auto_captions:((.automatic_captions // {} | length) > 0),
  manual_sub_langs:(.subtitles // {} | keys),
  auto_caption_langs:(.automatic_captions // {} | keys)
} | .feasible = (.has_manual_subs or .has_auto_captions)'
