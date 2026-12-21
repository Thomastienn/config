#!/usr/bin/env python3
"""Polybar warning shown while the ASUS Fn+Win firmware lock blocks Super."""

import os
import select
import struct
import sys
import time

from Xlib import display
from Xlib.ext import ge, xinput

SUPER = (133, 134)
# KEY_UNKNOWN: asus_wmi reports a locked Win key, and Fn+Win itself, this way.
# shortcut: any unmapped ASUS hotkey looks the same, filter by scancode 0x4f if another appears.
LOCKED = 248


WARNING = "%{T3}󰌾%{O6}%{T2}Win locked? Fn+Win%{T-}"
HIDE_MS = 3000


def watch():
    connection = display.Display()
    connection.xinput_query_version()
    connection.screen().root.xinput_select_events([(xinput.AllMasterDevices, xinput.RawKeyPressMask)])
    poll = select.poll()
    poll.register(connection, select.POLLIN)
    bar = os.getppid()
    previous = ""
    worked = False  # Super worked at its last press, so the next LOCKED is the lock itself.
    hide_at = None

    def show(text):
        nonlocal previous
        if text != previous:
            print(text, flush=True)
            previous = text

    while True:
        if not connection.pending_events():
            timeout = None if hide_at is None else max(0, (hide_at - time.monotonic()) * 1000)
            ready = poll.poll(timeout)
            # Polybar can die without stopping its scripts, and their shared pipe stays open.
            if os.getppid() != bar:
                return
            if not ready:
                hide_at = None
                show("")
            continue
        event = connection.next_event()
        if event.type != ge.GenericEventCode or event.evtype != xinput.RawKeyPress:
            continue
        _device, _time, keycode = struct.unpack_from("=HII", event.data)
        if keycode in SUPER:
            worked, hide_at = True, None
            show("")
        elif keycode == LOCKED:
            # After the first, a blocked press and an unlock look the same: warn briefly.
            hide_at = None if worked else time.monotonic() + HIDE_MS / 1000
            worked = False
            show(WARNING)


if __name__ == "__main__":
    try:
        watch()
    except (BrokenPipeError, KeyboardInterrupt):
        sys.exit(0)
