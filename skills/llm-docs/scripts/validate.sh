#!/usr/bin/env bash
# Keep the existing skill entry point; the checker and its readers stay together.
set -uo pipefail
script=${BASH_SOURCE[0]}
[[ ${script} == */* ]] || script="./${script}"
command -v python3 >/dev/null || {
	printf '%s\n' 'validate: missing Python 3; install it from https://www.python.org/downloads/' >&2
	exit 1
}
exec python3 -B "${script%/*}/validate.py" "$@"
