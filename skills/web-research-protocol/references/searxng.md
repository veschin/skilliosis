# SearXNG footnote

Reference for `web-research-protocol`. This file is not a standalone skill.

## Endpoint

- Optional OMP selector: `web/searxng`; set `modelRoles.web` only if this instance is intended as the default.
- OMP endpoint setting: `searxng.endpoint`. Supply the base URL of an instance you are authorized to query; there is no bundled instance.
- The JSON adapter calls `GET <endpoint>/search?format=json&q=...`.

## Required instance settings

```yaml
search:
  formats: [html, json]
outgoing:
  retries: 1
  request_timeout: 5.0
  max_request_timeout: 10.0
```

Optional auth under `searxng:`: `basicUsername` plus `basicPassword`, or `token` for bearer auth. Environment fallbacks: `SEARXNG_ENDPOINT`, `SEARXNG_TOKEN`, `SEARXNG_BASIC_USERNAME`, `SEARXNG_BASIC_PASSWORD`. Never print their values.

## Health check

```sh
bash "$SKILL_ROOT/scripts/scout-searxng-health.sh" "$SEARXNG_ENDPOINT"
```

Set `SKILL_ROOT` to the absolute installed skill directory and supply an unauthenticated HTTP(S) base URL. Completion: `ok: true`, `reachable: true`, `http_code: "200"`, `json_format: "ok"`. `engines_returning_results` is query-specific, not the configured-engine inventory.

## Known behavior

- OMP clamps results to `1..20`, default 10.
- `week` recency is downgraded to `month`.
- `relatedQuestions` comes from suggestions.
- Free engines may return CAPTCHA, access-denied, timeout, or irrelevant localized results.
- With `use_default_settings: true`, local `engines:` entries merge with defaults.

## Fallback position

For provider errors, use only configured and authorized alternatives. Irrelevant results may be successful at the transport layer; refine the query or choose an authorized provider explicitly. Paid providers are opt-in. If none is available, use the offline workflow.
