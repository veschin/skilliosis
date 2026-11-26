#!/usr/bin/env python3
"""open_c4.py: deliver a built .drawio file to the draw.io editor.

Two delivery paths:

1. DESKTOP (preferred, all pages at once): if the draw.io Desktop app is
   installed (flatpak com.jgraph.drawio.desktop, verified at runtime), open
   the .drawio FILE in it. Multi-page files open with every page - no page
   is lost. The user gets the editable grid to drag around.

2. BROWSER URL: implements EXACTLY the delivery mechanism of the official
   draw.io MCP server (open_drawio_xml, type=xml):
   base64(deflateRaw(encodeURIComponent(xml))) in a #create URL.
   Verified against drawio's Graph.decompress (atob -> pako.inflateRaw ->
   decodeURIComponent). The #create URL carries ONE page, so this script
   emits one URL per page (numbered, named) - no page is lost.
   NOTE: the payload is correct, but some browser transport layers mangle
   long URL fragments - if a URL fails in a tool, open it in a real browser
   or use the desktop path.

Usage:
  open_c4.py out.drawio                  # open in desktop app (if installed) + print page URLs
  open_c4.py out.drawio --urls           # print URLs only, open nothing
  open_c4.py out.drawio --page 2         # URL for page 2 only, open in browser
  open_c4.py out.drawio --desktop        # force desktop app (error if missing)
  open_c4.py out.drawio --lightbox --dark true   # URL options (browser path)

Exit codes: 0 = ok, 2 = usage/file errors.
"""

from __future__ import annotations

import argparse
import base64
import json
import shutil
import subprocess
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

DRAWIO_BASE_URL = "https://app.diagrams.net/"
FLATPAK_DRAWIO = "com.jgraph.drawio.desktop"


class OpenError(ValueError):
    pass


def encode_uri_component(text: str) -> str:
    """JS encodeURIComponent: keeps A-Za-z0-9 - _ . ! ~ * ' ( )."""
    return urllib.parse.quote(text, safe="!~*'()")


def compress_data(xml_text: str) -> str:
    """base64(deflateRaw(encodeURIComponent(xml))) - matches pako.deflateRaw."""
    encoded = encode_uri_component(xml_text)
    compressor = zlib.compressobj(9, zlib.DEFLATED, -15)  # raw deflate, no zlib header
    raw = compressor.compress(encoded.encode("utf-8")) + compressor.flush()
    return base64.b64encode(raw).decode("ascii")


def drawio_url(xml_text: str, lightbox: bool = False, dark: str = "auto",
               base: str = DRAWIO_BASE_URL) -> str:
    """Same URL shape as the MCP tool server generateDrawioUrl(type='xml')."""
    create = {"type": "xml", "compressed": True, "data": compress_data(xml_text)}
    params = {"lightbox": "1", "edit": "_blank", "border": "10"} if lightbox \
        else {"grid": "0", "pv": "0"}
    if dark == "true":
        params["dark"] = "1"
    params["border"] = "10"
    params["edit"] = "_blank"
    query = urllib.parse.urlencode(params)
    fragment = "#create=" + encode_uri_component(json.dumps(create, separators=(",", ":")))
    return base.rstrip("/") + "/" + ("?" + query if query else "") + fragment


def pages_of(xml_text: str) -> list[dict]:
    """[{id, name, xml}] for every <diagram> page in the mxfile."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise OpenError(f"Cannot parse XML: {exc}") from exc
    diagrams = root.findall("diagram")
    if not diagrams:
        raise OpenError("no <diagram> page found in file")
    pages = []
    for diagram in diagrams:
        page = ET.Element("mxfile", {"host": "app.diagrams.net", "type": "device"})
        page.append(diagram)
        pages.append({
            "id": diagram.get("id") or "page",
            "name": diagram.get("name") or "page",
            "xml": ET.tostring(page, encoding="unicode"),
        })
    return pages


def open_browser(url: str) -> None:
    try:
        subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except FileNotFoundError:
        print(f"xdg-open not found; open manually:\n{url}", file=sys.stderr)


def flatpak_available() -> bool:
    if shutil.which("flatpak") is None:
        return False
    try:
        return subprocess.run(["flatpak", "info", FLATPAK_DRAWIO],
                              stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0
    except OSError:
        return False


def open_desktop(path: Path) -> None:
    try:
        subprocess.Popen(["flatpak", "run", FLATPAK_DRAWIO, str(path)],
                         stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
        print(f"opened in draw.io Desktop (flatpak {FLATPAK_DRAWIO}): {path}")
    except FileNotFoundError:
        raise OpenError("flatpak not found")


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="open_c4", description="deliver a built .drawio file to the draw.io editor "
                                    "(desktop app or #create URLs, same mechanism as the official MCP)")
    parser.add_argument("file", help=".drawio file to deliver")
    parser.add_argument("--page", type=int, default=None,
                        help="only this page (1-based) via URL")
    parser.add_argument("--urls", action="store_true",
                        help="print page URLs only, open nothing")
    parser.add_argument("--desktop", action="store_true",
                        help="open the FILE in the draw.io Desktop app (all pages)")
    parser.add_argument("--lightbox", action="store_true", help="URL option: read-only lightbox")
    parser.add_argument("--dark", choices=["auto", "true", "false"], default="auto")
    parser.add_argument("--base-url", default=DRAWIO_BASE_URL, help=argparse.SUPPRESS)
    args = parser.parse_args()

    try:
        xml_text = Path(args.file).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        pages = pages_of(xml_text)
    except OpenError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.page is not None:
        if args.page < 1 or args.page > len(pages):
            print(f"error: --page {args.page} out of range (file has {len(pages)} page(s))",
                  file=sys.stderr)
            return 2
        pages = [pages[args.page - 1]]

    # Always print preview URLs (numbered, named) so every page is reachable.
    for index, page in enumerate(pages, start=1):
        url = drawio_url(page["xml"], lightbox=args.lightbox, dark=args.dark,
                         base=args.base_url)
        print(f"[{index}] {page['name']}\n{url}")

    if args.urls:
        return 0

    if args.desktop or (args.page is None and flatpak_available()):
        # Desktop path: the whole FILE (all pages) in the editor, editable grid.
        try:
            open_desktop(Path(args.file))
            return 0
        except OpenError as exc:
            print(f"error: {exc}", file=sys.stderr)
            if args.desktop:
                return 2
            # fall through to browser preview
    open_browser(drawio_url(pages[0]["xml"], lightbox=args.lightbox,
                            dark=args.dark, base=args.base_url))
    return 0


if __name__ == "__main__":
    sys.exit(main())
