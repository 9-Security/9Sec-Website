#!/usr/bin/env python3
"""Refresh the script-src hashes of the CSP in _headers from the inline scripts in *.html.

GitHub Pages ignores _headers; the file is the source of truth for the Cloudflare
Transform Rule that sets the real response headers. Every inline <script> on the
site is allowed by its sha256 hash, so editing an inline script changes its hash:
run this script, then paste the printed policy into the Cloudflare rule.

Usage:
    python scripts/csp-hashes.py           # print the policy, exit 1 if _headers is stale
    python scripts/csp-hashes.py --write   # also update _headers in place
"""
import base64
import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEADERS = ROOT / "_headers"
INLINE_SCRIPT = re.compile(r"<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>", re.S)
CSP_LINE = re.compile(r"^(\s*Content-Security-Policy(?:-Report-Only)?:\s*)(.*)$", re.M)


def inline_hashes() -> list[str]:
    hashes: list[str] = []
    for page in sorted(ROOT.glob("*.html")):
        html = page.read_bytes().decode("utf-8")
        for match in INLINE_SCRIPT.finditer(html):
            if "application/ld+json" in match.group(1):
                continue  # data block, never executed
            # Browsers hash the script text AFTER the HTML parser's newline
            # normalization (CRLF and lone CR become LF), so do the same.
            body = match.group(2).replace("\r\n", "\n").replace("\r", "\n")
            digest = base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode()
            token = f"'sha256-{digest}'"
            if token not in hashes:
                hashes.append(token)
    return hashes


def refresh_script_src(directive: str) -> str:
    """Keep every non-hash source (e.g. 'self', analytics hosts) and replace the hashes."""
    keep = [t for t in directive.split()[1:] if not t.startswith("'sha256-")]
    return " ".join(["script-src", *keep, *inline_hashes()])


def main() -> int:
    text = HEADERS.read_text(encoding="utf-8")
    line = CSP_LINE.search(text)
    if not line:
        print("No Content-Security-Policy line found in _headers", file=sys.stderr)
        return 2
    policy = line.group(2).strip()
    fresh = re.sub(r"script-src [^;]*", lambda m: refresh_script_src(m.group(0)), policy)
    print(fresh)
    if fresh == policy:
        return 0
    if "--write" in sys.argv:
        HEADERS.write_text(text[: line.start(2)] + fresh + text[line.end(2):], encoding="utf-8")
        print("\n_headers updated: paste the policy above into the Cloudflare Transform Rule.", file=sys.stderr)
        return 0
    print("\n_headers is stale: run with --write, then update the Cloudflare rule.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
