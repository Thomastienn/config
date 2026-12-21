One column of solid cards fills the right third of the wall and leaves the
gecko clear. `conky/run.sh` starts it. From top to bottom:

- Clock and date, straight on the wall.
- Weather in Calgary now, and highs and lows for seven days.
- Upcoming: Taskwarrior's six most urgent tasks, ordered by due date, and how
  many you finished today. Overdue tasks are marked. Tasks tagged `nocal` stay
  off the calendar, waiting tasks off the list.
- CPU, memory, GPU, disk and battery. Without a battery its row goes away. Memory
  and disk turn red from 90%.
- The playing track, only while something plays.
- This month: today is filled, days with a task due are ringed.

## Files

- `themes/templates/conky/desktop.conf.in`: position, size, and update interval.
  The column scales with the primary monitor, not with `Xft.dpi`.
- `desktop.lua`: every card except weather. Card sizes and the gap between them
  are at the top of the file.
- `weather.lua`: the weather card. `weather.py` fetches its data.
- `panel.lua`: text sizes, cards and shapes.
- `tasks.py`: tasks and due days, read once a minute.
- `telemetry.py`: usage of the first NVIDIA adapter, read every five seconds.

Colors and the font come from the selected `themes/*.toml` preset. After
pulling, use `./setup.sh apply --configs-only`; use `theme apply` to reapply a
theme. Both refresh the column only if it is running, respecting Battery Saver.

## GPU

A sleeping GPU shows `Asleep` and is not woken. A missing reading shows `--`.
Readings need the distribution's NVIDIA driver and `nvidia-smi`; install them
through Mint Driver Manager or Ubuntu's driver tools.

## Weather

Weather data comes from [Open-Meteo](https://open-meteo.com/), under
[CC BY 4.0](https://open-meteo.com/en/licence); the column credits it too.
Personal use needs no account, API key, or subscription.

`weather.py` makes one request every 15 minutes and caches it in
`${XDG_CACHE_HOME:-~/.cache}/conky-weather`. After a failed request the last
readings stay, marked `cached` with their time, and the next try is 15 minutes
later. Temperatures are in Celsius. Coordinates and timezone are near the top of
the file.

Installation checks: run `./setup.sh check` from the repository root.
