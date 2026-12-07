"""Clean mode (scripts/clean-mode.sh): solid background and a plain font for screen sharing."""
import os

state = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
if os.path.exists(os.path.join(state, "thomas-config/clean-mode")):
    print("background_opacity 1\nfont_family DejaVu Sans Mono")
