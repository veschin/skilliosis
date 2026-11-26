#!/usr/bin/env python3
"""Convert .org / .md to .docx or .pdf with production-grade Russian-language output.

Single entry point for Pandoc's DOCX and PDF conversion pipelines:

  DOCX: reference.docx patching (table font, bold headers), TOC updateFields
        - via zipfile + xml.etree (stdlib-only).
  PDF:  xelatex for Cyrillic, org preprocessing (:exports both for babel blocks),
        bundled preamble.tex with compact lists, needspace, code styling,
        blockquote borders, syntax highlighting.

Form only - never touches document content. Org preprocessing guards existing
:exports directives; only adds :exports both when absent so babel code+results
pairs render fully. Pandoc reads #+title:/title: auto; never overrides.

Usage:
  convert-md-org.py INPUT [--output PATH] [--to pdf|docx]
      [--title TITLE] [--reference-doc PATH] [--preamble PATH]
      [--table-font HALFPOINTS] [--no-toc-update]
      [--pandoc-arg ARG]...

Examples:
  convert-md-org.py report.org -o report.pdf
  convert-md-org.py spec.md --to docx
  convert-md-org.py paper.org --to pdf --pandoc-arg --toc-depth=5
  convert-md-org.py report.md --reference-doc corp-style.docx
  convert-md-org.py draft.md --title "Итоговый отчёт" --to docx

Requires: pandoc, python3 (stdlib), xelatex (for PDF).
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET

# ── Paths ────────────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BUNDLED_PREAMBLE = os.path.join(SCRIPT_DIR, "preamble.tex")

# ── Constants ────────────────────────────────────────────────────────────────
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
DEFAULT_TABLE_FONT = "18"  # half-points -> 9pt


# ── Helpers ──────────────────────────────────────────────────────────────────
def die(msg):
    print("ERROR:", msg, file=sys.stderr)
    sys.exit(1)


def w(tag):
    return "{%s}%s" % (W, tag)


def _pid_temp(prefix, suffix):
    """Unique temp path: /tmp/<prefix>-<pid><suffix>. Safe for parallel runs."""
    return os.path.join(tempfile.gettempdir(), "%s-%d%s" % (prefix, os.getpid(), suffix))


def rewrite_zip(src, dst, replace):
    """Copy zip `src` to `dst`, substituting entries named in `replace` dict."""
    tmp = dst + ".tmp"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(
        tmp, "w", zipfile.ZIP_DEFLATED
    ) as zout:
        for item in zin.infolist():
            data = replace.get(item.filename)
            zout.writestr(
                item,
                data.encode("utf-8") if data is not None else zin.read(item.filename),
            )
    os.replace(tmp, dst)


# ── Format detection ─────────────────────────────────────────────────────────
def detect_input_format(path):
    """Map file extension to pandoc input format."""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".org",):
        return "org"
    if ext in (".md", ".markdown", ".mkd"):
        return "markdown-fancy_lists-startnum"
    die("Unknown input format for extension '%s'. Expected .org or .md." % ext)


def detect_target(path, to_flag):
    """Resolve target format: explicit flag > output extension > default docx."""
    if to_flag:
        return to_flag
    if path:
        ext = os.path.splitext(path)[1].lower()
        if ext == ".pdf":
            return "pdf"
        if ext == ".docx":
            return "docx"
    return "docx"


# ── Org preprocessing (form-only: babel exports) ─────────────────────────────
def preprocess_org(input_path, tmp_path):
    """Prepare org file for pandoc conversion.

    Adds :exports both to #+begin_src blocks that lack an explicit :exports
    directive - so babel code+results pairs render both parts. Blocks with an
    existing :exports flag (none/code/results/both) are left untouched.

    Never modifies document text, headings, metadata, or markup content.
    """
    with open(input_path) as f:
        content = f.read()

    def add_exports_if_absent(m):
        full = m.group(0)
        if re.search(r":exports\s", full):
            return full
        return full.rstrip() + " :exports both"

    content = re.sub(
        r"^#\+begin_src\s+[a-z]+.*$",
        add_exports_if_absent,
        content,
        flags=re.M,
    )

    with open(tmp_path, "w") as f:
        f.write(content)
    return tmp_path



def should_shift_headings(input_path, fmt):
    """Return True if pandoc should promote the first # heading to document title.

    Applies to markdown files that have a level-1 heading but no YAML 'title:' field.
    Pandoc's --shift-heading-level-by=-1 promotes # to title (removing it from body)
    and shifts ## -> #, keeping correct section hierarchy.
    """
    if fmt != "markdown-fancy_lists-startnum":
        return False
    with open(input_path) as f:
        content = f.read(4096)  # only need the start
    # Already has YAML title — pandoc handles it
    if re.search(r'^---\s*\ntitle:', content, re.M):
        return False
    # Has a # heading to promote
    return bool(re.search(r'^#\s+', content, re.M))

# ── DOCX pipeline ────────────────────────────────────────────────────────────
def ensure_reference_docx():
    """Generate the default pandoc reference.docx. Returns path to the file.

    Uses PID-unique name to avoid races with parallel conversions.
    """
    ref = _pid_temp("pandoc-ref-default", ".docx")
    if not os.path.exists(ref):
        subprocess.run(
            ["pandoc", "-o", ref, "--print-default-data-file", "reference.docx"],
            check=True,
        )
    return ref


def patch_reference_docx(src, table_font_halfpts):
    """Patch reference.docx: smaller table font + bold header row.

    Returns path to the patched reference docx (PID-unique, in /tmp).
    """
    dst = _pid_temp("pandoc-ref-patched", ".docx")
    with zipfile.ZipFile(src) as z:
        styles = z.read("word/styles.xml").decode("utf-8")

    table_rpr = '<w:rPr><w:sz w:val="%s"/><w:szCs w:val="%s"/></w:rPr>' % (
        table_font_halfpts,
        table_font_halfpts,
    )
    needle1 = "<w:qFormat />\n    <w:tblPr>"
    repl1 = "<w:qFormat />\n    %s\n    <w:tblPr>" % table_rpr
    if needle1 not in styles:
        die("Could not find table style anchor in reference.docx styles.xml")
    styles = styles.replace(needle1, repl1, 1)

    needle2 = '<w:tblStylePr w:type="firstRow">\n      <w:tblPr>'
    repl2 = '<w:tblStylePr w:type="firstRow">\n      <w:rPr><w:b/></w:rPr>\n      <w:tblPr>'
    styles = styles.replace(needle2, repl2, 1)

    rewrite_zip(src, dst, {"word/styles.xml": styles})
    return dst


def set_toc_update(output_docx):
    """Patch settings.xml so Word updates TOC fields on open."""
    with zipfile.ZipFile(output_docx) as z:
        existing = z.read("word/settings.xml").decode("utf-8")
    if "w:updateFields" not in existing:
        existing = existing.replace(
            "</w:settings>",
            '<w:updateFields w:val="true"/></w:settings>',
            1,
        )
    rewrite_zip(output_docx, output_docx, {"word/settings.xml": existing})


def build_docx(
    input_path, output_path, title_override,
    ref_doc_override, table_font, no_toc_update, extra_args,
):
    """Full docx pipeline: preprocess org -> patch reference -> pandoc -> TOC.

    Title: only set via --metadata if --title was passed; otherwise pandoc
    reads #+title: / title: from the source file automatically.
    """
    fmt = detect_input_format(input_path)

    # Preprocess org to a temp file (PID-unique)
    source = input_path
    tmp_org = None
    if fmt == "org":
        tmp_org = _pid_temp("convert-org", ".org")
        preprocess_org(input_path, tmp_org)
        source = tmp_org

    try:
        # Reference docx
        if ref_doc_override:
            ref_to_use = ref_doc_override
        else:
            default_ref = ensure_reference_docx()
            ref_to_use = patch_reference_docx(default_ref, table_font)

        # Pandoc - never force a title unless user asked
        cmd = [
            "pandoc",
            "-f", "org" if fmt == "org" else fmt,
            "-t", "docx",
            "--reference-doc", ref_to_use,
            "--metadata", "lang=ru",
        ]
        if title_override:
            cmd += ["--metadata", "title=%s" % title_override]
        elif should_shift_headings(input_path, fmt):
            cmd += ["--shift-heading-level-by=-1"]
        cmd += ["-o", output_path, source] + extra_args

        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0 or not os.path.exists(output_path):
            die("pandoc failed: " + (proc.stderr or proc.stdout)[-1500:])

        # TOC update
        if not no_toc_update:
            set_toc_update(output_path)

        # Cleanup patched reference
        if not ref_doc_override:
            try:
                os.remove(ref_to_use)
            except OSError:
                pass
    finally:
        if tmp_org and os.path.exists(tmp_org):
            os.remove(tmp_org)


# ── PDF pipeline ─────────────────────────────────────────────────────────────
def resolve_preamble(preamble_override):
    """Resolve preamble.tex path: explicit flag > bundled > error."""
    if preamble_override:
        if not os.path.exists(preamble_override):
            die("Preamble not found: %s" % preamble_override)
        return preamble_override
    if os.path.exists(BUNDLED_PREAMBLE):
        return BUNDLED_PREAMBLE
    die(
        "No preamble.tex found. Provide --preamble PATH or ensure the bundled "
        "preamble is at %s" % BUNDLED_PREAMBLE
    )


def check_xelatex():
    """Verify xelatex is available."""
    if not shutil.which("xelatex"):
        die("xelatex not found. Install texlive-xetex for Cyrillic PDF output.")


def build_pdf(input_path, output_path, title_override, preamble_override, extra_args):
    """Full PDF pipeline: preprocess org -> pandoc + xelatex.

    Title: only set via -V title if --title was passed; otherwise pandoc
    reads #+title: / title: from the source file automatically.
    """
    check_xelatex()
    preamble = resolve_preamble(preamble_override)
    fmt = detect_input_format(input_path)

    # Preprocess org if needed (PID-unique temp file)
    source = input_path
    tmp_org = None
    if fmt == "org":
        tmp_org = _pid_temp("convert-org-pdf", ".org")
        preprocess_org(input_path, tmp_org)
        source = tmp_org

    try:
        cmd = [
            "pandoc", source,
            "-f", "org" if fmt == "org" else fmt,
            "--pdf-engine=xelatex",
            "--toc",
            "--toc-depth=3",
            "--highlight-style=tango",
            "-H", preamble,
            "-V", "documentclass=article",
            "-V", "classoption=10pt,a4paper",
            "-V", "geometry=margin=1in",
            "-V", "mainfont=Libertinus Serif",
            "-V", "sansfont=Libertinus Sans",
            "-V", "monofont=Agave",
            "-V", "lang=ru",
            "-V", "toc-title=Содержание",
        ]
        if title_override:
            cmd += ["--metadata", "title=%s" % title_override]
        elif should_shift_headings(input_path, fmt):
            cmd += ["--shift-heading-level-by=-1"]
        cmd += ["-o", output_path] + extra_args
        # xelatex triggers fontconfig stderr noise; filter only on success
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            # Print everything — user needs the full error
            if result.stdout:
                print(result.stdout, file=sys.stderr)
            if result.stderr:
                print(result.stderr, file=sys.stderr)
            die("PDF generation failed (exit code %d)" % result.returncode)
        # Success: filter known-harmless fontconfig noise
        if result.stderr:
            lines = [l for l in result.stderr.splitlines()
                     if "Fontconfig" not in l and "fontconfig" not in l]
            if lines:
                print("\n".join(lines), file=sys.stderr)
    finally:
        if tmp_org and os.path.exists(tmp_org):
            os.remove(tmp_org)


# ── Main ─────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Convert .org/.md to .docx or .pdf (Russian-friendly, production-grade)"
    )
    parser.add_argument("input", help="Source file (.org or .md)")
    parser.add_argument(
        "--output", "-o", help="Output file (auto-detects format from extension)"
    )
    parser.add_argument(
        "--to",
        choices=["pdf", "docx"],
        help="Target format (default: auto from --output, fallback docx)",
    )
    parser.add_argument(
        "--title",
        help="Document title (default: read from #+title:/title: in source)",
    )
    parser.add_argument(
        "--reference-doc",
        help="Custom reference.docx for docx output (skip default patching)",
    )
    parser.add_argument(
        "--preamble",
        help="Custom preamble.tex for PDF output (skip bundled default)",
    )
    parser.add_argument(
        "--table-font",
        default=DEFAULT_TABLE_FONT,
        help="Table font size in half-points for docx (default: 18 = 9pt)",
    )
    parser.add_argument(
        "--no-toc-update",
        action="store_true",
        help="Skip TOC updateFields patch in docx",
    )
    parser.add_argument(
        "--pandoc-arg",
        action="append",
        default=[],
        help="Extra pandoc argument (repeatable). Example: --pandoc-arg --toc-depth=5",
    )

    args = parser.parse_args()

    if not os.path.exists(args.input):
        die("Input file not found: %s" % args.input)

    target = detect_target(args.output, args.to)

    if args.output:
        output_path = args.output
    else:
        base = os.path.splitext(args.input)[0]
        output_path = base + (".pdf" if target == "pdf" else ".docx")

    if target == "pdf":
        build_pdf(
            args.input, output_path, args.title,
            args.preamble, args.pandoc_arg,
        )
    else:
        build_docx(
            args.input, output_path, args.title,
            args.reference_doc, args.table_font,
            args.no_toc_update, args.pandoc_arg,
        )

    print("OK: %s -> %s" % (args.input, output_path))


if __name__ == "__main__":
    main()
