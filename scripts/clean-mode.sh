#!/bin/bash
# Clean mode for screen sharing: plain i3 frames, no picom effects or Conky, plain Polybar and Eww panel,
# solid plain-font kitty, plain tmux bar, prompt and nvim dashboard.
set -euo pipefail

# Canonical path: picom/run.sh replaces only supervisors started under its exact path.
repo=$(readlink -f "$(dirname "$(readlink -f "$0")")/..")
# The flag links to the i3 overrides, so the i3 config can include it while it exists.
flag=${XDG_STATE_HOME:-$HOME/.local/state}/thomas-config/clean-mode
on() { mkdir -p "${flag%/*}" && ln -sfn "$(readlink -f "$repo/i3/clean-mode.conf")" "$flag"; }
case ${1:-toggle} in
    on) on ;;
    off) rm -f "$flag" ;;
    toggle) if [[ -e $flag ]]; then rm -f "$flag"; else on; fi ;;
    status) [[ -e $flag ]] && echo on || echo off; exit ;;
    *) echo "usage: clean-mode [on|off|toggle|status]" >&2; exit 2 ;;
esac

# Kitty rereads its config on SIGUSR1; tmux rereads its own. Shells switch at their next prompt.
pkill -USR1 -x kitty || true
tmux source-file ~/.tmux.conf 2>/dev/null || true
# i3 reload rereads the included overrides. The picom, Conky and Polybar launchers read the flag;
# each replaces the running copy. Eww restyles on its next poll.
pgrep -x i3 >/dev/null || exit 0
i3-msg -q reload || true
setsid -f "$repo/picom/run.sh" >/dev/null 2>&1
setsid -f "$repo/conky/run.sh" >/dev/null 2>&1
pgrep -x polybar >/dev/null && setsid -f "$repo/polybar/shapes/launch.sh" >/dev/null 2>&1
exit 0
