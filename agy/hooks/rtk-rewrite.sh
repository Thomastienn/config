#!/usr/bin/env bash
# Antigravity PreToolUse hook: rewrite shell commands through rtk when runnable.
set -euo pipefail

input=$(cat)
cmd=$(jq -r '.toolCall.args.CommandLine // empty' <<<"$input")
if [ -z "$cmd" ]; then
  printf '{"decision": "allow"}\n'
  exit 0
fi

bypass=$(jq -r '.toolCall.args.BypassSandbox // false' <<<"$input")
rtk_bin=$(command -v rtk || true)
for candidate in "$HOME/.local/bin/rtk" /usr/local/bin/rtk /usr/bin/rtk /home/linuxbrew/.linuxbrew/bin/rtk; do
  [ -n "$rtk_bin" ] && break
  [ -x "$candidate" ] && rtk_bin="$candidate"
done
if [ -z "$rtk_bin" ]; then
  printf '{"decision": "allow"}\n'
  exit 0
fi

# Homebrew binaries use /home/linuxbrew/lib/ld.so, which is not mounted inside the sandbox.
if [ "$bypass" != "true" ] && grep -qa '/home/linuxbrew' "$rtk_bin" 2>/dev/null; then
  printf '{"decision": "allow"}\n'
  exit 0
fi

rewritten=$("$rtk_bin" rewrite "$cmd" 2>/dev/null || true)
if [ -n "$rewritten" ] && [ "$rewritten" != "$cmd" ]; then
  jq -n --arg cmd "$rewritten" '{"decision": "allow", "overwrite": {"CommandLine": $cmd}}'
else
  printf '{"decision": "allow"}\n'
fi
