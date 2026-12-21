#!/bin/bash
source "$HOME/thomas_config/theme.sh"

# Bright while playing, muted while paused, hidden without a player.
get_status() {
    case $(playerctl -a status 2>/dev/null | head -n1) in
        Playing) echo "%{T3}󰝚%{T-}" ;;
        Paused) echo "%{F${THEME_MUTED}}%{T3}󰝚%{T-}%{F-}" ;;
        *) echo "" ;;
    esac
}

# Output initial state
get_status

# Follow playerctl events - updates ONLY when something changes!
playerctl status --follow 2>/dev/null | while read -r status; do
    get_status
done
