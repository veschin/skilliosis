#!/usr/bin/env bash
set -euo pipefail

usage() {
	printf '%s\n' 'Usage: create-issue.sh [--publish] github|gitlab HOST NAMESPACE/PROJECT TITLE BODY.md' \
		'Default: local JSON preview; --publish: send one authenticated create request.'
}

die() {
	printf '%s\n' "$1" >&2
	exit 1
}

if [[ ${1-} == --help ]]; then
	usage
	exit 0
fi
mode=dry-run
if [[ ${1-} == --publish ]]; then
	mode=publish
	shift
fi
if (($# != 5)); then
	usage >&2
	exit 2
fi
platform=$1 host=$2 destination=$3 title=$4 body=$5
[[ ${host} =~ ^[a-zA-Z0-9]([a-zA-Z0-9.-]*[a-zA-Z0-9])?$ ]] || die 'Use an explicit hostname without a scheme, port, or path.'
[[ ${title} =~ [^[:space:]] && -f ${body} && -r ${body} && -s ${body} ]] || die 'A nonblank title and readable nonempty body file are required.'
segment='[a-zA-Z0-9_][a-zA-Z0-9_.-]*'
case ${platform} in
github)
	[[ ${destination} =~ ^${segment}/${segment}$ ]] || die 'GitHub requires OWNER/REPO.'
	client=gh
	endpoint="repos/${destination}/issues"
	body_key=body
	url_key=html_url
	id_key=number
	;;
gitlab)
	[[ ${destination} =~ ^${segment}(/${segment})+$ ]] || die 'GitLab requires NAMESPACE/PROJECT (nested groups are allowed).'
	client=glab
	endpoint="projects/${destination//\//%2F}/issues"
	body_key=description
	url_key=web_url
	id_key=iid
	;;
*) die 'Unsupported platform. Use its approved native creation path.' ;;
esac

if [[ ${mode} == dry-run ]]; then
	jq -n --arg mode "${mode}" --arg platform "${platform}" --arg host "${host}" \
		--arg destination "${destination}" --arg title "${title}" --rawfile body "${body}" \
		'{mode:$mode,platform:$platform,host:$host,destination:$destination,title:$title,body:$body}'
	exit 0
fi

command -v "${client}" >/dev/null || die "Required client not found: ${client}"
payload=$(jq -n --arg title "${title}" --arg key "${body_key}" --rawfile body "${body}" '{title:$title,($key):$body}')
if ! receipt=$("${client}" api --hostname "${host}" --method POST "${endpoint}" --input - <<<"${payload}"); then
	die 'No creation receipt. Search the same tracker before considering a retry.'
fi
if ! jq -e --arg id_key "${id_key}" --arg url_key "${url_key}" --arg platform "${platform}" \
	--arg host "${host}" --arg destination "${destination}" '
		{platform:$platform,host:$host,destination:$destination,id:.[$id_key],url:.[$url_key]} |
		select((.id | type == "number") and (.url | type == "string" and length > 0))
	' <<<"${receipt}"; then
	die 'Creation response lacked an issue ID or URL. Search the same tracker before considering a retry.'
fi
