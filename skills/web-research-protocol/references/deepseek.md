# DeepSeek search footnote

Reference for `web-research-protocol`. This file is not a standalone skill.

## Endpoint and auth

- `POST https://api.deepseek.com/v1/tools/search`
- Bearer auth requires a DeepSeek API key; the optional probe uses `DEEPSEEK_API_KEY` only and does not open account stores. For OMP integration, follow the installed version's provider setup.
- `fetch`: `POST https://api.deepseek.com/v1/tools/fetch` returns one page as Markdown.

## Request

| Field | Rule |
|---|---|
| `query` | 1-128 characters, not all whitespace |
| `count` | 1-50, default 10 |
| `ori_question` | Optional original question, 1-128 characters |
| `localization` | Optional IP address for localized results |
| `need_content` | Boolean; content is empty when false |

Operators pass through intact: `site:`, `-site:`, `-term`, `-"exact phrase"`, `"exact phrase"`, `lang:`, `after:`, `before:`.

## Response

- `rerank_score` 0-3 and `authority` 0-4 are ranking hints, never evidence.
- `snippet` is 100-200 characters; `summary` is 600-800 characters and model-facing; `content` appears only with `need_content`.
- `date` is RFC 3339 UTC or null.

## Cost and limits

- Treat search and fetch as potentially billable. Verify current pricing and limits in the provider's documentation before use.
- 401 may indicate bad credentials; 402 may indicate insufficient balance; 429 may indicate rate limiting.

## OMP mapping

- Provider id `deepseek`; selector `web/deepseek`.
- OMP sends only `query` and `count`.
- OMP maps site, exclusion, language, and recency directives into the query; maps `summary` first, then `snippet`, into the result snippet; maps `date` into the published date.
- If your OMP installation offers this provider, verify its selector and any configured fallback before executing a paid request.

## Health check

With explicit approval for one potentially billable request, run `python3 "$SKILL_ROOT/scripts/scout-web-search-health.py" --probe-deepseek`. Set `SKILL_ROOT` to the absolute installed skill directory and set `DEEPSEEK_API_KEY` outside the command line. The probe reports status and result counts, never the key. Without flags, it makes no network requests.

## Fallback

Do not assume any configured precedence. Choose only an authorized provider or use the offline workflow.
