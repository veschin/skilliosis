# llm-docs quickstart

Use this file before writing the first page. `templates.md` is the full reference; open it only for a schema detail absent here.

## Hard rules learned from failed runs

- Only frontmatter, section headings and generated blocks may appear in a spec. Do not type narrative prose yourself.
- A generated block comes only from `validate.sh --render` output for the current `verify.json`. Never hand-edit a block body.
- Never delete a sentence, a page, an existing claim, an external URL or any other content to make validation pass.
- If validation says `prose outside generated claims`: move the fact stated by that prose into a real claim in `verify.json`, attach evidence IDs, then render again. The prose is not the problem; the missing claim is.
- Forbidden shortcuts: `rm` on docs or manifests, `sed -i`, ad-hoc Python/Perl rewrites of `docs/llm/*.md`, replacing real claims with placeholders.
- A namespace quote, a declaration name, or wording such as "X exists", "X is defined", "module Y" is never a claim. A claim states a trigger/condition and the resulting outcome, effect, default, override, validation, error or state change.
- One page usually needs several claims, one per distinct behavior read from the source units. One claim per page means the page is not written yet.
- Do not mark a TODO done or report "validated" until `validate.sh` exits 0 and, for a whole-repository claim, `validate.sh --repository-wide` also exits 0.

## One slice, one page

1. Pin the revision and list the slice:

   ```bash
   git rev-parse HEAD
   python3 "<skill-dir>/scripts/run-limited.py" -- python3 "<skill-dir>/scripts/scout-repo.py" . --max-history-commits 0 --area <slice-path>
   git ls-files <slice-path>
   ```

2. Read the slice and enumerate its source units: handlers, functions, routes, settings, models, migrations, tests. Keep a scratch list outside `docs/llm/`. Every unit must end as a claim ID, a specific `no distinct fact` reason, or a named gap. Do not stop after reading files without recording their behavior.

3. Put the facts into `verify.json` first. Minimal document entry:

   ```json
   "documents": {
     "12_export_workflow.md": {
       "covers": {"<module>": ["<slice-path>"]},
       "evidence": {
         "export-guard": {"kind": "quote", "module": "<module>", "file": "<slice-path>/export.clj", "text": "<exact full source lines>"},
         "export-result": {"kind": "quote", "module": "<module>", "file": "<slice-path>/export.clj", "text": "<exact full source lines>"}
       },
       "claims": {
         "export-requires-session": {"text": "When the request has no valid session, export returns HTTP 401 before reading cards.", "evidence": ["export-guard"]},
         "export-returns-zip": {"text": "A successful export returns one ZIP archive containing the selected cards and dashboards.", "evidence": ["export-result"]}
       }
     }
   }
   ```

   Each `evidence[].text` must be copied verbatim from the pinned file and matched once. Split dense code into several claims instead of writing one vague claim.

4. Create the page with frontmatter and headings only, or update existing headings. Render one page and copy its complete blocks unchanged:

   ```bash
   bash "<skill-dir>/scripts/validate.sh" --render
   ```

   Copy only the blocks for this page, including the `<!-- llm-docs: ID -->` and `<!-- /llm-docs -->` delimiters. Do not edit the text inside.

5. Validate the actual files:

   ```bash
   bash "<skill-dir>/scripts/validate.sh"
   ```

   Fix every error before writing the next page. When all pages exist, run `validate.sh --repository-wide` for a repository-wide result. Report the claim count, covered paths and any gaps.

## Failure mapping

| Validator or symptom | Correct action |
|---|---|
| `prose outside generated claims` | Move that prose's facts into `claims` in `verify.json`, re-render, replace the page blocks. Never delete the prose. |
| `generated section differs (use --render)` | Copy the complete block from fresh `--render` output; do not hand-edit it. |
| `unknown generated section` | Remove the stale ID only from the manifest/page block pair, or restore the claim entry; never delete the page. |
| `no coverage/evidence registration` | Add the page entry to `verify.json` with `covers`, real `evidence` and behavioral `claims`. |
| `validate: 0 error(s)` but the page has one trivial claim | The page is a stub. Add the missing behavioral claims from the source units and re-render. |
| `external unchecked` | Register a verified evidence entry or remove the claim that depends on the link; do not blank links with `sed`. |

## Example of an unacceptable page

```markdown
<!-- llm-docs: export-exists -->
Export operations are defined.
<!-- /llm-docs -->
```

There is no trigger, no outcome and no condition. Replace it with claims such as those in step 3 and their rendered blocks.
