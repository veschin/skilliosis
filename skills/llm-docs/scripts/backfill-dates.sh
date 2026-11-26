#!/usr/bin/env bash
# backfill-dates.sh - llm-docs migration helper (pre-v3 -> v3).
# Run from the repo root (or anywhere inside it). For every NN_*.md spec under
# docs/llm/, including service directories: inserts `written` (first commit date) and `updated` (last commit
# date) into the frontmatter. Docs without frontmatter get a fresh v3 block
# with EMPTY touches - fill those by judgment afterwards. Untracked docs get
# today's date. Idempotent: existing fields are never duplicated or changed.
set -uo pipefail

command -v python3 >/dev/null || {
	printf '%s\n' 'backfill-dates: missing Python 3; install it from https://www.python.org/downloads/' >&2
	exit 1
}
command -v git >/dev/null || {
	printf '%s\n' 'backfill-dates: missing Git; install it from https://git-scm.com/downloads' >&2
	exit 1
}
script=${BASH_SOURCE[0]}
[[ ${script} == */* ]] || script="./${script}"
launcher=${script%/*}/run-limited.py
if ! python3 -B "${launcher}" --in-scope; then
	exec python3 -B "${launcher}" -- bash "${script}" "$@"
fi

ROOT=$(git rev-parse --show-toplevel 2>/dev/null) || {
	echo 'ERROR: not a git repo'
	exit 1
}
cd -- "${ROOT}" || exit 1
LLM=docs/llm
today=$(date +%F) || exit 1
[[ -d ${LLM} && ! -L ${LLM} ]] || {
	echo "ERROR: ${LLM} not found"
	exit 1
}

shopt -s globstar nullglob
for f in "${LLM}"/**/[0-9][0-9]_*.md; do
	b=${f##*/}
	[[ -f ${f} && ! -L ${f} && ${f} != */devlog/* &&
		${b} != 00_index.md && ${b} != 90_lessons.md ]] || continue
	written=$(git log --follow --format=%cI --diff-filter=A -- "${f}" 2>/dev/null | tail -1)
	updated=$(git log -1 --format=%cI -- "${f}" 2>/dev/null)
	written=${written%%T*}
	updated=${updated%%T*}
	written=${written:-${today}}
	updated=${updated:-${today}}
	id=${b#*_}
	id=${id%.md}
	id=${id//_/-}

	IFS= read -r first <"${f}" || true
	if [[ ${first} != --- ]]; then
		{
			printf -- '---\nid: %s\nkind: spec\ntouches: \nwritten: %s\nupdated: %s\n---\n\n' \
				"${id}" "${written}" "${updated}"
			cat -- "${f}"
		} >"${f}.tmp" || exit 1
		mv -- "${f}.tmp" "${f}" || exit 1
		echo "ADDED frontmatter: ${f} (written ${written}, updated ${updated}, touches EMPTY - fill by judgment)"
	else
		awk -v w="${written}" -v u="${updated}" '
      NR==1 { print; infm=1; next }
      infm && /^written:/ { have_w=1 }
      infm && /^updated:/ { have_u=1 }
      infm && /^---$/ {
        infm=0
        if (!have_w) print "written: " w
        if (!have_u) print "updated: " u
        print; next
      }
      { print }
      END { if (infm) { if (!have_w) print "written: " w; if (!have_u) print "updated: " u } }
    ' "${f}" >"${f}.tmp" || exit 1
		mv -- "${f}.tmp" "${f}" || exit 1
		cur_w=$(sed -n '2,/^---$/p' "${f}" | awk -F': *' '$1=="written"{print $2; exit}')
		cur_u=$(sed -n '2,/^---$/p' "${f}" | awk -F': *' '$1=="updated"{print $2; exit}')
		echo "OK: ${f} (written ${cur_w:-?}, updated ${cur_u:-?})"
	fi
done
echo 'Done. Record reviewed Git commits and coverage in verify.json, update 00_index.md, then run the bundled validator.'
