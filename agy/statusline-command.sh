#!/bin/bash
# Status line for Antigravity CLI (active desktop theme palette, Nerd Font icons, │ separators).
input=$(cat)
cwd=$(echo "$input" | jq -r '.workspace.current_dir // .cwd // empty')
[ -z "$cwd" ] && cwd=$(pwd)

# Colours follow the generated theme palette; Cozy Mint values are the fallback.
c_line=#46534A c_text=#EEE8DC c_muted=#ABAFA4
c_mint=#A7CCAE c_sea=#8CC7BE c_lime=#DEC28A c_hot=#DBA0AA
palette="${XDG_STATE_HOME:-$HOME/.local/state}/thomas-config/theme/generated/palette.json"
if colours=$(jq -er '.colors | [.border, .text, .muted, .primary, (.accent // .secondary), .warning, .error] | join(" ")' "$palette" 2>/dev/null); then
  read -r c_line c_text c_muted c_mint c_sea c_lime c_hot <<<"$colours"
fi
rgb() { printf '%d;%d;%d' "0x${1:1:2}" "0x${1:3:2}" "0x${1:5:2}"; }
fg() { printf '\033[38;2;%sm' "$(rgb "$1")"; }
reset=$'\033[0m'
bold=$'\033[1m'
# Nerd Font icons: folder, git branch, dollar, clock, memory, hourglass, calendar, refresh.
i_dir=$'\uf07c' i_git=$'\ue0a0' i_cost=$'\uf155' i_time=$'\uf017'
i_ctx=$'\U000f035b' i_five=$'\U000f051f' i_week=$'\U000f00ed' i_reset=$'\uf021'

case "$cwd" in "$HOME"|"$HOME"/*) disp="~${cwd#"$HOME"}" ;; *) disp="$cwd" ;; esac

branch=$(git -C "$cwd" --no-optional-locks symbolic-ref --short HEAD 2>/dev/null || git -C "$cwd" --no-optional-locks rev-parse --short HEAD 2>/dev/null)
dirty=""
if [ -n "$branch" ]; then
  [ -n "$(git -C "$cwd" --no-optional-locks status --porcelain 2>/dev/null | head -n1)" ] && dirty=" ●"
fi

IFS=$'\x1f' read -r model effort used pct size added removed cost ms five five_reset week week_reset < <(echo "$input" | jq -r '[
  .model.display_name // "", .effort.level // "",
  (.context_window.total_input_tokens // ((.context_window.current_usage // empty) | ((.input_tokens // 0) + (.cache_creation_input_tokens // 0) + (.cache_read_input_tokens // 0))) // ""),
  (.context_window.used_percentage // "" | if type == "number" then floor else . end),
  .context_window.context_window_size // "",
  .cost.total_lines_added // 0, .cost.total_lines_removed // 0,
  .cost.total_cost_usd // "",
  (.cost.total_duration_ms // (if .cost.session_duration_seconds then (.cost.session_duration_seconds * 1000) else "" end)),
  (.rate_limits.five_hour.used_percentage // "" | if type == "number" then floor else . end), .rate_limits.five_hour.resets_at // "",
  (.rate_limits.seven_day.used_percentage // "" | if type == "number" then floor else . end), .rate_limits.seven_day.resets_at // ""] | map(tostring) | join("\u001f")')

fmt_tok() {
  awk -v n="$1" 'BEGIN {
    if (n >= 1000000) { v = sprintf("%.1f", n/1000000); sub(/\.0$/, "", v); print v "M" }
    else if (n >= 1000) { v = sprintf("%.1f", n/1000); sub(/\.0$/, "", v); print v "k" }
    else print n
  }'
}

level() { if [ "$1" -ge 90 ]; then echo "$c_hot"; elif [ "$1" -ge 70 ]; then echo "$c_lime"; else echo "$c_mint"; fi; }

out=""
pill() { out+="$(fg "$1")$bold$2$reset$(fg "$c_line")  │  $reset"; }
soft() { out+="$(fg "$c_text")$1$reset$(fg "$c_line")  │  $reset"; }
hue() { printf '%s%s%s' "$(fg "$1")" "$2" "$(fg "$c_text")"; }

m="✦ $model"
[ -n "$effort" ] && m="$m $effort"
[ -n "$model" ] && pill "$c_mint" "$m"

if [ -n "$used" ]; then
  budget=150000
  if [ "$used" -ge "$budget" ]; then colour=$c_hot; elif [ "$used" -ge 100000 ]; then colour=$c_lime; else colour=$c_mint; fi
  filled=$(( used * 10 / budget )); [ "$filled" -gt 10 ] && filled=10
  full=""; empty=""
  for i in 1 2 3 4 5 6 7 8 9 10; do if [ "$i" -le "$filled" ]; then full+="━"; else empty+="━"; fi; done
  tok="$bold$(fmt_tok "$used")$reset$(fg "$c_muted")"
  [ -n "$size" ] && tok+="/$(fmt_tok "$size")"
  soft "$(hue "$colour" "$i_ctx $full")$(hue "$c_line" "$empty") $(hue "$colour" "$tok")"
elif [ -n "$pct" ]; then
  colour=$(level "$pct")
  filled=$(( pct / 10 )); [ "$filled" -gt 10 ] && filled=10
  full=""; empty=""
  for i in 1 2 3 4 5 6 7 8 9 10; do if [ "$i" -le "$filled" ]; then full+="━"; else empty+="━"; fi; done
  soft "$(hue "$colour" "$i_ctx $full")$(hue "$c_line" "$empty") $(hue "$colour" "$bold${pct}%$reset")"
fi

limits=""
if [ -n "$five" ]; then
  limits+="$(hue "$(level "$five")" "$i_five") 5h $(hue "$(level "$five")" "$bold${five}%$reset")"
  [ -n "$five_reset" ] && limits+=" $(hue "$c_muted" "$i_reset $(date -d "@$five_reset" +%H:%M)")"
fi
if [ -n "$week" ]; then
  [ -n "$limits" ] && limits+="   "
  limits+="$(hue "$(level "$week")" "$i_week") 7d $(hue "$(level "$week")" "$bold${week}%$reset")"
  [ -n "$week_reset" ] && limits+=" $(hue "$c_muted" "$i_reset $(date -d "@$week_reset" '+%a %H:%M')")"
fi
[ -n "$limits" ] && soft "$limits"

soft "$(hue "$c_sea" "$i_dir")  $disp"
if [ -n "$branch" ]; then
  git_info="$(hue "$c_mint" "$i_git") $branch$(hue "$c_lime" "$dirty")"
  [ "$added$removed" != "00" ] && git_info+="  $(hue "$c_mint" "+$added") $(hue "$c_hot" "-$removed")"
  soft "$git_info"
fi

session=""
[ -n "$cost" ] && session+="$(hue "$c_lime" "$i_cost") $(printf '%.2f' "$cost")"
if [ -n "$ms" ]; then
  mins=$(( ${ms%.*} / 60000 ))
  if [ "$mins" -ge 60 ]; then t="$((mins / 60))h$(printf '%02d' $((mins % 60)))m"; else t="${mins}m"; fi
  session+="  $(hue "$c_sea" "$i_time")  $t"
fi
[ -n "$session" ] && soft "$session"

printf '%s\n' "${out%  │  *}"
