#!/usr/bin/env bash

# Show the microphone only while it is muted.

icon_muted="%{T3}󰍭%{T-}"

# A stalled audio connection must not block the startup hook.
status=$(LC_ALL=C timeout -k 1s 2s pactl get-source-mute @DEFAULT_SOURCE@ 2>/dev/null) || {
    echo ""
    setsid -f "$(dirname "$0")/retry-hook.sh" microphone timeout -k 1s 2s pactl get-source-mute @DEFAULT_SOURCE@ >/dev/null 2>&1
    exit 0
}

if echo "$status" | grep -q 'yes'; then
    echo "$icon_muted"
else
    echo ""
fi
