#!/usr/bin/env python3
"""fetch-transcript.py - download best caption track, parse SRT -> plain text,
write a chunked version readable by the `read` tool, print JSON stats.

Usage: fetch-transcript.py <url> [lang] [--outdir DIR] [--chunk-words N]
  lang   optional language code override (e.g. ru, en-orig). Default: auto-pick.
Falls back gracefully: manual subs > auto captions; en-orig > en > *-orig > first.
Exits non-zero with JSON {"error":...} when anonymous caption access fails.
No browser cookies or audio transcription are used.
"""
import sys, re, json, subprocess, pathlib, tempfile

PREF_LANGS = ["en-orig", "en", "en-US", "en-GB", "ru", "ru-RU"]

def out(obj):
    print(json.dumps(obj, ensure_ascii=False))
    sys.stdout.flush()


def die(msg, **extra):
    out({"error": msg, **extra})
    sys.exit(1)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def pick_lang(d, want):
    if want and want in d:
        return want
    for p in PREF_LANGS:
        if p in d:
            return p
    if want:
        for k in d:
            if k.startswith(want):
                return k
    for k in d:  # original-language auto caption, e.g. "es-orig"
        if k.endswith("-orig"):
            return k
    keys = list(d.keys())
    return keys[0] if keys else None


def parse_srt(raw):
    lines = []
    for block in re.split(r"\n\s*\n", raw.strip()):
        parts = block.strip().split("\n")
        txt = parts[2:] if len(parts) >= 3 else parts
        for t in txt:
            t = re.sub(r"<[^>]+>", "", t)  # strip styling tags
            t = re.sub(r"\{[^}]*\}", "", t)  # strip legacy {...} cues
            t = t.strip()
            if t:
                lines.append(t)
    return re.sub(r"\s+", " ", " ".join(lines)).strip()


def main():
    argv = sys.argv[1:]
    if not argv:
        die("usage: fetch-transcript.py <url> [lang] [--outdir DIR] [--chunk-words N]")
    url = argv[0]
    lang = None
    outdir = pathlib.Path(tempfile.gettempdir())
    chunk_words = 250
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == "--outdir" and i + 1 < len(argv):
            outdir = pathlib.Path(argv[i + 1]); i += 2
        elif a == "--chunk-words" and i + 1 < len(argv):
            chunk_words = int(argv[i + 1]); i += 2
        elif a.startswith("--"):
            i += 1
        else:
            if lang is None:
                lang = a
            i += 1
    outdir.mkdir(parents=True, exist_ok=True)

    ytdlp = ["yt-dlp", "--ignore-config", "--no-playlist", "--skip-download", "--no-warnings"]
    meta = run(ytdlp + ["--dump-json", "--", url])
    if meta.returncode != 0 or not meta.stdout.strip():
        die("yt-dlp anonymous metadata extraction failed",
            stderr=(meta.stderr or "").strip()[:500])
    info = json.loads(meta.stdout)
    manual = info.get("subtitles") or {}
    auto = info.get("automatic_captions") or {}
    title = info.get("title", "video")
    vid = info.get("id", "video")
    duration = info.get("duration")

    track = src = None
    if manual:
        t = pick_lang(manual, lang)
        if t:
            track, src = t, "manual"
    if track is None and auto:
        t = pick_lang(auto, lang)
        if t:
            track, src = t, "auto"
    if track is None:
        die("no captions available",
            suggestion="provide the full transcript or a local caption file",
            has_manual_subs=bool(manual), has_auto_captions=bool(auto))

    safe = re.sub(r"[^A-Za-z0-9_-]", "_", vid)[:40]
    base = outdir / f"transcript-{safe}"
    dl = run(ytdlp + [
        "--sub-format", "srt", "--sub-lang", track,
        "-o", str(base) + ".%(ext)s",
        "--write-auto-subs" if src == "auto" else "--write-subs", "--", url])
    if dl.returncode != 0:
        die("subtitle download failed", stderr=(dl.stderr or "").strip()[:500],
            track=track, source=src)

    srts = sorted(outdir.glob(f"transcript-{safe}*.srt"))
    if not srts:
        die("srt file not found after download", outdir=str(outdir), track=track)
    srt_path = srts[0]
    text = parse_srt(srt_path.read_text(encoding="utf-8", errors="ignore"))
    words = text.split()
    if not words:
        die("parsed transcript is empty", srt_path=str(srt_path))

    txt_path = base.with_suffix(".txt")
    txt_path.write_text(text)
    chunks = [" ".join(words[k:k + chunk_words]) for k in range(0, len(words), chunk_words)]
    chunk_path = base.with_suffix(".lines.txt")
    chunk_path.write_text("\n".join(chunks))

    out({"ok": True, "title": title, "video_id": vid, "duration_seconds": duration,
         "track": track, "source": src, "auth": "plain",
         "words": len(words), "chars": len(text),
         "chunk_lines": len(chunks), "chunk_words": chunk_words,
         "transcript_path": str(txt_path), "chunks_path": str(chunk_path),
         "srt_path": str(srt_path), "method": "captions"})


if __name__ == "__main__":
    main()
