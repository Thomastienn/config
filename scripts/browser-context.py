#!/usr/bin/env python3
"""Paste selected text or a screenshot into the focused field of the Firefox scratchpad."""

import argparse
import fcntl
import html
import os
from pathlib import Path
import subprocess
import sys
import time


def capture(action):
    if action == "selection":
        result = subprocess.run(
            ["xclip", "-selection", "primary", "-target", "UTF8_STRING", "-out"],
            capture_output=True, timeout=3,
        )
        if result.returncode or not result.stdout.decode("utf-8").strip():
            raise RuntimeError("Highlight some text first. The regular clipboard is not used as a fallback.")
        return result.stdout
    args = ["flameshot", "gui", "--raw", "--accept-on-select"] if action == "region" else ["flameshot", "screen", "--raw"]
    result = subprocess.run(args, capture_output=True)
    if action == "region" and not result.stdout and result.returncode in (0, 1):
        return None
    if result.returncode or not result.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("Screenshot capture failed.")
    return result.stdout


def clipboard(data, image=False):
    subprocess.run(
        ["xclip", "-selection", "clipboard", "-target", "image/png" if image else "UTF8_STRING", "-in"],
        input=data, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=3,
        start_new_session=True,
    )


def active_window():
    return int(subprocess.check_output(["xdotool", "getactivewindow"], text=True, timeout=2).strip())


def handoff():
    result = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("dropdown-browser.py")), "--show"],
        capture_output=True, text=True, check=True, timeout=12,
    )
    if not result.stdout.strip():
        raise RuntimeError("Firefox is busy. Captured context is on the clipboard; try again.")
    window = int(result.stdout.strip())
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        if active_window() == window:
            # Paste into whatever field the current page has focused.
            subprocess.run(["xdotool", "key", "--clearmodifiers", "ctrl+v"], check=True, timeout=3)
            return
        time.sleep(0.05)
    raise RuntimeError("Firefox did not take focus. Captured context is on the clipboard.")


def main(action):
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
    with (runtime / "browser-context.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        data = capture(action)
        if data is None:
            return
        clipboard(data, image=action != "selection")
        handoff()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("selection", "region", "screen"))
    args = parser.parse_args()
    try:
        main(args.action)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        subprocess.run(["notify-send", "-u", "critical", "Browser paste failed", html.escape(str(error))])
        raise SystemExit(1)
