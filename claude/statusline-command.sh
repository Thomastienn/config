#!/bin/bash
# Status line in the active desktop theme palette with Nerd Font icons. Two spaced rows that share columns and fit
# half a screen (~100 columns). Only the model is a pill; colour on a value means it needs attention:
#   model · folder · git branch and diff
#   token budget · 5h and weekly usage · prompt cache time left · cost and time
input=$(cat)
cwd=$(echo "$input" | jq -r '.workspace.current_dir // .cwd // empty')
[ -z "$cwd" ] && cwd=$(pwd)

# Colours follow the generated theme palette; Cozy Mint values are the fallback.
c_bg=#191B19 c_line=#46534A c_text=#EEE8DC c_muted=#ABAFA4
c_mint=#A7CCAE c_sea=#8CC7BE c_lime=#DEC28A c_hot=#DBA0AA
palette="${XDG_STATE_HOME:-$HOME/.local/state}/thomas-config/theme/generated/palette.json"
if colours=$(jq -er '.colors | [.background, .border, .text, .muted, .primary, (.accent // .secondary), .warning, .error] | join(" ")' "$palette" 2>/dev/null); then
  read -r c_bg c_line c_text c_muted c_mint c_sea c_lime c_hot <<<"$colours"
fi
fg() { printf '\033[38;2;%d;%d;%dm' "0x${1:1:2}" "0x${1:3:2}" "0x${1:5:2}"; }
bg() { printf '\033[48;2;%d;%d;%dm' "0x${1:1:2}" "0x${1:3:2}" "0x${1:5:2}"; }
reset=$'\033[0m'
bold=$'\033[1m' plain=$'\033[22m'
# Nerd Font icons: folder, git branch, snowflake.
i_dir=$'\uf07c' i_git=$'\ue0a0' i_cache=$'\uf2dc'

case "$cwd" in "$HOME"|"$HOME"/*) disp="~${cwd#"$HOME"}" ;; *) disp="$cwd" ;; esac
# Long names are cut so the rows keep to half a screen.
clip() { if [ "${#2}" -gt "$1" ]; then echo "${2:0:$1-1}…"; else echo "$2"; fi; }
[ "${#disp}" -gt 20 ] && disp=$(clip 20 "…/${disp##*/}")

branch=$(git -C "$cwd" --no-optional-locks symbolic-ref --short HEAD 2>/dev/null || git -C "$cwd" --no-optional-locks rev-parse --short HEAD 2>/dev/null)
dirty=""
if [ -n "$branch" ]; then
  [ -n "$(git -C "$cwd" --no-optional-locks status --porcelain 2>/dev/null | head -n1)" ] && dirty=" ●"
fi

IFS=$'\x1f' read -r model effort used size added removed cost ms five five_reset week week_reset < <(echo "$input" | jq -r '[
  .model.display_name // "", .effort.level // "",
  (.context_window.total_input_tokens // ((.context_window.current_usage // empty) | (.input_tokens + .cache_creation_input_tokens + .cache_read_input_tokens)) // ""),
  .context_window.context_window_size // "",
  .cost.total_lines_added // 0, .cost.total_lines_removed // 0,
  .cost.total_cost_usd // "", .cost.total_duration_ms // "",
  (.rate_limits.five_hour.used_percentage // "" | if type == "number" then floor else . end), .rate_limits.five_hour.resets_at // "",
  (.rate_limits.seven_day.used_percentage // "" | if type == "number" then floor else . end), .rate_limits.seven_day.resets_at // ""] | map(tostring) | join("\u001f")')

# Compact number: 45213 -> 45.2k, 200000 -> 200k, 1000000 -> 1M
fmt_tok() {
  awk -v n="$1" 'BEGIN {
    if (n >= 1000000) { v = sprintf("%.1f", n/1000000); sub(/\.0$/, "", v); print v "M" }
    else if (n >= 1000) { v = sprintf("%.1f", n/1000); sub(/\.0$/, "", v); print v "k" }
    else print n
  }'
}

# Percent colour: mint below 70, lime to 90, rose above.
level() { if [ "$1" -ge 90 ]; then echo "$c_hot"; elif [ "$1" -ge 70 ]; then echo "$c_lime"; else echo "$c_mint"; fi; }

cells=() widths=()
# cell <colour> <weight> <text>...: one column entry, keeping its printed width for the alignment.
cell() {
  local styled="" width=0
  while [ $# -gt 0 ]; do styled+="$(fg "$1")$2$3" width=$(( width + ${#3} )); shift 3; done
  cells+=("$styled$reset") widths+=("$width")
}
# meter <label> <percent> <colour> <value> [note]: label, slim bar, value; the value takes the colour only as a warning.
meter() {
  local n=$(( ($2 * 6 + 50) / 100 )) line="━━━━━━" value=$c_text
  [ "$n" -gt 6 ] && n=6
  [ "$2" -gt 0 ] && [ "$n" -eq 0 ] && n=1
  [ "$3" != "$c_mint" ] && value=$3
  cell "$c_muted" "$plain" "$1 " "$3" "$plain" "${line:0:n}" "$c_line" "$plain" "${line:n}" "$value" "$bold" " $4" "$c_muted" "$plain" "${5:+ $5}"
}

m="✻ $model"
[ -n "$effort" ] && m="$m $effort"
cell "$c_mint" "$plain" $'\ue0b6' "$c_bg" "$(bg "$c_mint")$bold" "" "$c_bg" "" "$m" "$c_mint" "$reset$(fg "$c_mint")" $'\ue0b4'
cell "$c_sea" "$plain" "$i_dir  " "$c_text" "$plain" "$disp"
if [ -n "$branch" ]; then
  spans=("$c_mint" "$plain" "$i_git " "$c_text" "$plain" "$(clip 24 "$branch")" "$c_lime" "$plain" "$dirty")
  [ "$added$removed" != "00" ] && spans+=("$c_mint" "$plain" " +$added" "$c_hot" "$plain" " -$removed")
  cell "${spans[@]}"
fi
top=${#cells[@]}

if [ -n "$used" ]; then
  # Per-conversation token budget, not the model window: mint below 100k, lime to 150k, rose beyond.
  budget=150000
  if [ "$used" -ge "$budget" ]; then colour=$c_hot; elif [ "$used" -ge 100000 ]; then colour=$c_lime; else colour=$c_mint; fi
  meter " ctx" $(( used * 100 / budget )) "$colour" "$(fmt_tok "$used")"
fi

# Usage limits with reset times: 5h as a clock time, weekly as day and time.
[ -n "$five" ] && meter 5h "$five" "$(level "$five")" "$five%" "${five_reset:+$(date -d "@$five_reset" +%H:%M)}"
[ -n "$week" ] && meter 7d "$week" "$(level "$week")" "$week%" "${week_reset:+$(date -d "@$week_reset" '+%a %H:%M')}"

# Prompt cache: time left since the last API call; 1h TTL when the last cache write used it, else 5m.
transcript=$(echo "$input" | jq -r '.transcript_path // empty')
if [ -f "$transcript" ]; then
  read -r cache_ts cache_ttl < <(tac "$transcript" | grep -m 20 '"usage"' | jq -rs '
    map(select(.type == "assistant" and .message.usage)) as $a
    | ($a | map(.message.usage.cache_creation // {} | select((.ephemeral_1h_input_tokens // 0) + (.ephemeral_5m_input_tokens // 0) > 0)) | first) as $w
    | select($a | length > 0)
    | "\($a[0].timestamp | sub("\\.[0-9]+Z$"; "Z") | fromdateiso8601) \(if ($w.ephemeral_1h_input_tokens // 0) > 0 then 3600 else 300 end)"' 2>/dev/null)
  if [ -n "$cache_ts" ]; then
    left=$(( cache_ts + cache_ttl - $(date +%s) ))
    if [ "$left" -le 0 ]; then
      cell "$c_hot" "$plain" "$i_cache cold"
    else
      if [ "$left" -ge 60 ]; then t="$((left / 60))m"; else t="${left}s"; fi
      if [ $(( left * 5 )) -le "$cache_ttl" ]; then colour=$c_lime; else colour=$c_mint; fi
      cell "$colour" "$plain" "$i_cache " "$c_text" "$plain" "$t"
    fi
  fi
fi

session=""
[ -n "$cost" ] && session="\$$(printf '%.2f' "$cost")"
if [ -n "$ms" ]; then
  mins=$(( ms / 60000 ))
  if [ "$mins" -ge 60 ]; then t="$((mins / 60))h$(printf '%02d' $((mins % 60)))m"; else t="${mins}m"; fi
  session+="${session:+ }$t"
fi
[ -n "$session" ] && cell "$c_muted" "$plain" "$session"

# row <first cell> <end>: every cell but the last is padded to the wider of its column's two entries.
row() {
  local i j pad line="" other=0 other_end=$top
  [ "$1" -eq 0 ] && other=$top other_end=${#cells[@]}
  for ((i = $1; i < $2; i++)); do
    line+=${cells[i]}
    [ $((i + 1)) -eq "$2" ] && break
    j=$(( other + i - $1 )) pad=${widths[i]}
    # The last cell of the other row may run on, so it does not widen the column.
    [ $((j + 1)) -lt "$other_end" ] && [ "${widths[j]}" -gt "$pad" ] && pad=${widths[j]}
    line+=$(printf '%*s' $(( pad - widths[i] + 3 )) "")
  done
  printf '%s\n' "$line"
}
row 0 "$top"
if [ ${#cells[@]} -gt "$top" ]; then
  printf '\u2800\n' # blank braille cell: Claude Code drops lines that are only whitespace
  row "$top" ${#cells[@]}
fi
