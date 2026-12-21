#!/usr/bin/env bash

## Author  : Aditya Shakya
## Mail    : adi1090x@gmail.com
## Github  : @adi1090x
## Twitter : @adi1090x

dir="~/.config/polybar/shapes/scripts/rofi"
uptime=$(uptime -p | sed -e 's/up //g')

# Each option is an icon above its label, so options are separated by | instead of newlines.
rofi_command="rofi -i -sep | -eh 2 -markup-rows -theme $HOME/.config/rofi/powermenu.rasi"

# Options
shutdown="<span size='x-large'>󰐥</span>
Shut down"
reboot="<span size='x-large'>󰜉</span>
Restart"
lock="<span size='x-large'>󰌾</span>
Lock"
suspend="<span size='x-large'>󰤄</span>
Sleep"
logout="<span size='x-large'>󰍃</span>
Log out"

# Confirmation
confirm_exit() {
	rofi -dmenu\
		-i\
		-no-fixed-num-lines\
		-p "Are You Sure? : "
}

# Message
msg() {
	rofi -no-config -theme "$dir/message.rasi" -e "Available Options  -  yes / y / no / n"
}

# Variable passed to rofi
options="$lock|$suspend|$logout|$reboot|$shutdown"

chosen="$(echo -n "$options" | $rofi_command -p "Up $uptime" -dmenu -selected-row 0)"
ans="yes"
case $chosen in
    $shutdown)
		if [[ $ans == "yes" || $ans == "YES" || $ans == "y" || $ans == "Y" ]]; then
			systemctl poweroff
		elif [[ $ans == "no" || $ans == "NO" || $ans == "n" || $ans == "N" ]]; then
			exit 0
        else
			msg
        fi
        ;;
    $reboot)
		if [[ $ans == "yes" || $ans == "YES" || $ans == "y" || $ans == "Y" ]]; then
			systemctl reboot
		elif [[ $ans == "no" || $ans == "NO" || $ans == "n" || $ans == "N" ]]; then
			exit 0
        else
			msg
        fi
        ;;
    $lock)
		if command -v betterlockscreen >/dev/null 2>&1; then
			betterlockscreen --lock dimblur
		elif command -v i3lock >/dev/null 2>&1; then
			i3lock
		fi
        ;;
    $suspend)
		if [[ $ans == "yes" || $ans == "YES" || $ans == "y" || $ans == "Y" ]]; then
			mpc -q pause
			amixer set Master mute
			systemctl suspend
		elif [[ $ans == "no" || $ans == "NO" || $ans == "n" || $ans == "N" ]]; then
			exit 0
        else
			msg
        fi
        ;;
    $logout)
		if [[ $ans == "yes" || $ans == "YES" || $ans == "y" || $ans == "Y" ]]; then
			if [[ "$DESKTOP_SESSION" == "Openbox" ]]; then
				openbox --exit
			elif [[ "$DESKTOP_SESSION" == "bspwm" ]]; then
				bspc quit
			elif [[ "$DESKTOP_SESSION" == "i3" ]]; then
				i3-msg exit
			fi
		elif [[ $ans == "no" || $ans == "NO" || $ans == "n" || $ans == "N" ]]; then
			exit 0
        else
			msg
        fi
        ;;
esac
