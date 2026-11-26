#!/usr/bin/env bash
set -uo pipefail
script=${BASH_SOURCE[0]}
[[ ${script} == */* ]] || script="./${script}"
launcher=${script%/*}/run-limited.py
if python3 -B "${launcher}" --in-scope; then
	exit 0
fi
exec python3 -B "${launcher}" --percent 1 -- python3 -B "${launcher}" --in-scope
