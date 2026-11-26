#!/usr/bin/env python3
"""Report explicit search-provider health as JSON without reading account stores."""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.parse
import urllib.request

QUERY = "OpenAI API pricing"
TIMEOUT = 12


def public_endpoint(endpoint: str | None) -> str | None:
    if not endpoint:
        return None
    try:
        parts = urllib.parse.urlsplit(endpoint)
        if (
            parts.scheme in {"http", "https"}
            and parts.hostname
            and not any(char in endpoint for char in "@?#")
        ):
            return endpoint
    except ValueError:
        pass
    return None


def probe_searxng(endpoint: str | None) -> dict:
    result: dict = {
        "endpoint": endpoint,
        "reachable": False,
        "http_code": None,
        "json_format": None,
        "results": None,
        "first_title": None,
        "error": None,
    }
    if not endpoint:
        result["error"] = "probe not requested"
        return result
    url = endpoint.rstrip("/") + "/search?" + urllib.parse.urlencode({"q": QUERY, "format": "json"})
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as response:
            result["reachable"] = True
            result["http_code"] = response.status
            body = response.read()
        payload = json.loads(body)
        items = payload.get("results")
        result["json_format"] = "ok" if isinstance(items, list) else "invalid"
        if isinstance(items, list):
            result["results"] = len(items)
            result["first_title"] = items[0].get("title") if items else None
    except urllib.error.HTTPError as exc:
        result["http_code"] = exc.code
        result["error"] = f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def probe_deepseek(key: str | None, *, requested: bool) -> dict:
    result: dict = {
        "key_present": bool(key),
        "http_code": None,
        "results": None,
        "first_titles": [],
        "error": None,
    }
    if not requested:
        result["error"] = "probe not requested"
        return result
    if not key:
        result["error"] = "DEEPSEEK_API_KEY not set"
        return result
    body = json.dumps({"query": QUERY, "count": 3}).encode()
    request = urllib.request.Request(
        "https://api.deepseek.com/v1/tools/search",
        data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            result["http_code"] = response.status
            payload = json.load(response)
        items = payload.get("results") or []
        result["results"] = len(items)
        result["first_titles"] = [item.get("title") for item in items[:2] if item.get("title")]
    except urllib.error.HTTPError as exc:
        result["http_code"] = exc.code
        result["error"] = f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", choices=["web/deepseek", "web/searxng"])
    parser.add_argument("--searxng-endpoint", help="probe this unauthenticated SearXNG base URL")
    parser.add_argument(
        "--probe-deepseek",
        action="store_true",
        help="send one potentially billable request using DEEPSEEK_API_KEY",
    )
    args = parser.parse_args()
    role = args.role
    if role is None:
        if args.searxng_endpoint:
            role = "web/searxng"
        elif args.probe_deepseek:
            role = "web/deepseek"
    endpoint = public_endpoint(args.searxng_endpoint)
    searx = probe_searxng(endpoint)
    if args.searxng_endpoint and not endpoint:
        searx["error"] = "provide an HTTP(S) endpoint without credentials, query or fragment"
    key = os.environ.get("DEEPSEEK_API_KEY") if args.probe_deepseek else None
    deep = probe_deepseek(key, requested=args.probe_deepseek)

    active_ok = False
    if role == "web/deepseek":
        active_ok = deep.get("http_code") == 200 and (deep.get("results") or 0) > 0
    elif role == "web/searxng":
        active_ok = searx.get("json_format") == "ok" and (searx.get("results") or 0) > 0

    recommendation = (
        "selected provider returned results"
        if active_ok
        else "selected provider not verified; inspect probe status"
    )

    print(json.dumps({
        "ok": bool(active_ok),
        "active_web_role": role,
        "deepseek": deep,
        "searxng": searx,
        "recommendation": recommendation,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
