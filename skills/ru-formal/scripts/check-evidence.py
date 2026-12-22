#!/usr/bin/env python3
"""Verify verbatim quotes of an evidence file against their web sources.

The evidence file is a small JSON file written beside a document:
    {"document": "name", "as_of": "YYYY-MM-DD", "records": [
        {"id": "3.2", "url": "https://...", "locator": "clause or page",
         "quote": "verbatim text of the source", "check": "text"},
        {"id": "G1 4.1.4", "url": "https://...", "quote": "...", "check": "skip",
         "reason": "scanned copy without a text layer"}]}
`check` is `text` (the quote must be found in the page) or `skip` (listed, not checked).
Comparison is exact after normalising whitespace, quotes, dashes and markup.
Standard library only. Exit code: 0 - no failed record, 1 - a quote is not found,
2 - the evidence file or the arguments are invalid.
"""
import argparse
import base64
import hashlib
import http.cookiejar
import html
import json
import os
import quopri
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
      "Accept-Language": "ru,en;q=0.8,en-US;q=0.5",
      "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
CACHE_TTL = 7 * 24 * 3600
DEFAULT_CACHE = os.path.join(os.path.expanduser("~"), ".cache", "ru-formal", "evidence")

DASHES = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
QUOTES = {"\u00ab": '"', "\u00bb": '"', "\u201c": '"', "\u201d": '"', "\u201e": '"',
          "\u201f": '"', "\u2033": '"', "\u2036": '"', "\u2018": "'", "\u2019": "'",
          "\u201a": "'", "\u201b": "'", "\u2032": "'", "\u00b4": "'"}
SPACES = "\u00a0\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"
ZERO_WIDTH = "\u200b\u200c\u200d\u2060\ufeff"


def norm(text):
    for ch in ZERO_WIDTH:
        text = text.replace(ch, "")
    for ch in SPACES:
        text = text.replace(ch, " ")
    for ch in DASHES:
        text = text.replace(ch, "-")
    for src, dst in QUOTES.items():
        text = text.replace(src, dst)
    text = text.replace("\u2026", "...")
    return re.sub(r"\s+", " ", text).strip()


def html_to_text(raw):
    raw = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", raw)
    raw = re.sub(r"(?i)<br\s*/?>|</(p|div|li|tr|h[1-6]|table|section|article|dd|dt)>", "\n", raw)
    return html.unescape(re.sub(r"<[^>]+>", " ", raw))


def rtf_to_text(raw):
    """Minimal RTF reader: enough for the text exports of legal portals."""
    def hex_char(match):
        try:
            return bytes([int(match.group(1), 16)]).decode("cp1251")
        except (ValueError, UnicodeDecodeError):
            return ""
    raw = re.sub(r"'([0-9a-fA-F]{2})", hex_char, raw)
    raw = re.sub(r"(?s)\{\\fonttbl.*?\}\}", "}", raw)
    raw = re.sub(r"(?s)\{\\colortbl[^}]*\}", " ", raw)
    raw = re.sub(r"(?s)\{\\stylesheet.*?\}\}", "}", raw)
    raw = re.sub(r"\\par[d]?\b", "\n", raw)
    raw = re.sub(r"\\line\b", "\n", raw)
    raw = re.sub(r"\\tab\b", " ", raw)
    raw = re.sub(r"\\u(-?\d+)\??", lambda m: chr(int(m.group(1)) % 65536), raw)
    raw = re.sub(r"\\([a-zA-Z]+)(-?\d+)? ?", "", raw)
    return raw.replace("{", "").replace("}", "")


def mhtml_to_text(raw):
    """MHTML web archive: join the text of its HTML and plain parts."""
    boundary = re.search(rb'boundary="?([^"\r\n;]+)', raw[:2000], re.I)
    if not boundary:
        return None
    parts = []
    splitter = rb"--" + re.escape(boundary.group(1).strip()) + rb"(?:--)?[ \t]*\r?\n"
    for part in re.split(splitter, raw)[1:]:
        head, sep, body = part.partition(b"\r\n\r\n")
        if not sep:
            head, _, body = part.partition(b"\n\n")
        head_text = head.decode("ascii", "replace")
        if not re.search(r"Content-Type:\s*text/(html|plain)", head_text, re.I):
            continue
        charset = re.search(r"charset=[\x22\x27]?([\w\-]+)", head_text, re.I)
        if re.search(r"Content-Transfer-Encoding:\s*quoted-printable", head_text, re.I):
            body = quopri.decodestring(body)
        elif re.search(r"Content-Transfer-Encoding:\s*base64", head_text, re.I):
            body = base64.b64decode(re.sub(rb"\s+", b"", body))
        parts.append(decode(body, charset.group(1) if charset else ""))
    return "\n".join(parts)


def decode(raw, charset):
    if charset:
        try:
            return raw.decode(charset)
        except (LookupError, UnicodeDecodeError):
            pass
    for enc in ("utf-8", "cp1251"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def pdf_to_text(raw):
    if not raw.startswith(b"%PDF"):
        return None
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as handle:
        handle.write(raw)
        path = handle.name
    try:
        result = subprocess.run(["pdftotext", "-enc", "UTF-8", path, "-"],
                                capture_output=True, timeout=120)
        if result.returncode != 0:
            raise RuntimeError("pdftotext failed: " + result.stderr.decode("utf-8", "replace")[:200])
        return result.stdout.decode("utf-8", "replace")
    except FileNotFoundError:
        raise RuntimeError("the source is a PDF and pdftotext is not installed")
    finally:
        os.unlink(path)


def fetch(url, cache_dir, refresh, timeout):
    """Return (text, fetched_at, error). Cached per URL for CACHE_TTL seconds."""
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()
    body_path = os.path.join(cache_dir, digest)
    meta_path = body_path + ".json"
    if not refresh and os.path.exists(body_path) and os.path.exists(meta_path):
        try:
            with open(meta_path, encoding="utf-8") as handle:
                meta = json.load(handle)
            if time.time() - meta.get("fetched_at", 0) < CACHE_TTL:
                with open(body_path, "rb") as handle:
                    return to_text(handle.read(), meta.get("content_type", "")), meta["fetched_at"], None
        except (OSError, ValueError, KeyError, RuntimeError) as error:
            pass
    try:
        request = urllib.request.Request(url, headers=UA)
        with OPENER.open(request, timeout=timeout) as response:
            raw = response.read()
            content_type = response.headers.get("Content-Type", "")
            final_url = response.geturl()
    except (urllib.error.URLError, OSError, ValueError) as error:
        return "", None, "fetch failed: " + str(error)[:160]
    fetched_at = int(time.time())
    try:
        text = to_text(raw, content_type)
    except RuntimeError as error:
        return "", fetched_at, str(error)
    os.makedirs(cache_dir, exist_ok=True)
    with open(body_path, "wb") as handle:
        handle.write(raw)
    with open(meta_path, "w", encoding="utf-8") as handle:
        json.dump({"url": url, "final_url": final_url, "content_type": content_type,
                   "fetched_at": fetched_at}, handle)
    return text, fetched_at, None


def to_text(raw, content_type):
    if raw.startswith(b"%PDF"):
        return pdf_to_text(raw)
    if raw.lstrip().startswith(b"{\\rtf"):
        return rtf_to_text(decode(raw, "cp1251"))
    if raw.lstrip().startswith(b"MIME-Version:") and b"boundary=" in raw[:2000]:
        raw = mhtml_to_text(raw).encode("utf-8")
        content_type = "text/html"
    charset = re.search(r"charset=([\w\-]+)", content_type or "", re.I)
    charset = charset.group(1).strip('"\'') if charset else ""
    text = decode(raw, charset)
    if "<" in text and not re.search(r"json|javascript", content_type or "", re.I):
        text = html_to_text(text)
    return text


def load_meta(path):
    with open(path, encoding="utf-8") as handle:
        meta = json.load(handle)
    records = meta.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("the evidence file has no records")
    ids = set()
    for record in records:
        for field in ("id", "quote"):
            if not str(record.get(field, "")).strip():
                raise ValueError("record without %s: %s" % (field, record.get("id")))
        if record.get("check", "text") not in ("text", "skip"):
            raise ValueError("unknown check mode in record %s" % record.get("id"))
        if record.get("check") == "skip" and not record.get("reason"):
            raise ValueError("record %s is skipped without a reason" % record.get("id"))
        if record.get("check", "text") == "text" and not str(record.get("url", "")).strip():
            raise ValueError("record without url: %s" % record.get("id"))
        if record["id"] in ids:
            raise ValueError("duplicate record id: %s" % record.get("id"))
        ids.add(record["id"])
    return meta


def check(meta, cache_dir, refresh, timeout, only):
    results = []
    texts = {}
    for record in meta["records"]:
        if only and record["id"] != only:
            continue
        result = {"id": record["id"], "url": record.get("url", ""), "locator": record.get("locator", "")}
        if record.get("check") == "skip":
            result.update(status="SKIP", detail=record["reason"])
            results.append(result)
            continue
        if record["url"] not in texts:
            texts[record["url"]] = fetch(record["url"], cache_dir, refresh, timeout)
        text, fetched_at, error = texts[record["url"]]
        if error:
            result.update(status="FAIL", detail=error)
        elif norm(record["quote"]) in norm(text):
            result.update(status="OK", detail="fetched " + time.strftime("%Y-%m-%d %H:%M", time.localtime(fetched_at)) if fetched_at else "cache")
        else:
            result.update(status="FAIL", detail="quote not found in the source")
        results.append(result)
    failed = sum(1 for item in results if item["status"] == "FAIL")
    summary = {"records": len(results),
               "ok": sum(1 for item in results if item["status"] == "OK"),
               "fail": failed,
               "skip": sum(1 for item in results if item["status"] == "SKIP")}
    return {"document": meta.get("document", ""), "as_of": meta.get("as_of", ""), "ok": failed == 0,
            "results": results, "summary": summary}


def find(url, needle, width, cache_dir, refresh, timeout):
    text, _, error = fetch(url, cache_dir, refresh, timeout)
    if error:
        print(error)
        return 2
    flat = norm(text)
    positions = [match.start() for match in re.finditer(re.escape(norm(needle)), flat, re.I)]
    if not positions:
        print("not found: " + needle)
        return 1
    for start in positions[:5]:
        print("[" + str(start) + "] " + flat[max(0, start - width): start + len(needle) + width])
    return 0


def main():
    parser = argparse.ArgumentParser(description="Verify verbatim quotes against web sources.")
    parser.add_argument("meta", nargs="?", help="evidence JSON file")
    parser.add_argument("--only", help="check one record id")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--cache", default=DEFAULT_CACHE, help="cache directory")
    parser.add_argument("--no-cache", action="store_true", help="fetch every source again")
    parser.add_argument("--refresh", action="store_true", help="ignore cached copies, keep writing them")
    parser.add_argument("--timeout", type=int, default=40, help="seconds per request")
    parser.add_argument("--find", nargs=3, metavar=("URL", "NEEDLE", "WIDTH"),
                        help="print the context of a needle in a page; WIDTH in characters")
    args = parser.parse_args()
    if args.find:
        return find(args.find[0], args.find[1], int(args.find[2]), args.cache, args.refresh or args.no_cache, args.timeout)
    if not args.meta:
        parser.error("an evidence file is required")
    try:
        meta = load_meta(args.meta)
    except (OSError, ValueError) as error:
        print("invalid evidence file: " + str(error))
        return 2
    report = check(meta, args.cache, args.refresh or args.no_cache, args.timeout, args.only)
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        width = max(len(item["id"]) for item in report["results"]) if report["results"] else 2
        for item in report["results"]:
            print("%-*s  %-4s  %s" % (width, item["id"], item["status"], item["url"]))
            if item["status"] != "OK":
                print("%*s        %s" % (width, "", item["detail"]))
        print("Summary: %d records: %d OK, %d FAIL, %d SKIP" % (
            report["summary"]["records"], report["summary"]["ok"],
            report["summary"]["fail"], report["summary"]["skip"]))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
