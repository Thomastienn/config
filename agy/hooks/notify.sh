#!/usr/bin/env bash
# Antigravity Stop hook: desktop notification with project name and termination status.
set -euo pipefail

input=$(cat)
project=$(jq -r '.cwd // empty' <<<"$input")
reason=$(jq -r '.terminationReason // empty' <<<"$input")
err=$(jq -r '.error // empty
  | gsub("[`*#]"; "") | gsub("\\s+"; " ") | .[0:140]
  | gsub("&"; "&amp;") | gsub("<"; "&lt;") | gsub(">"; "&gt;")' <<<"$input")

urgency=normal
[ "$reason" = "ERROR" ] && urgency=critical
if [ -n "$err" ]; then
  preview="$err"
else
  preview="Ready for you"
fi

command -v notify-send >/dev/null 2>&1 && \
  notify-send -a 'Antigravity' -u "$urgency" -i "utilities-terminal" \
    "${project##*/}" "$preview" || true

printf '{}\n'
