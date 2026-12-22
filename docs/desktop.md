# Desktop reference

For installation and everyday commands, see [the quick start](../README.md).

Cozy Mint on i3/X11. Git stores the configuration; `setup.sh` installs and applies
the parts that Git alone cannot restore. Target: **Linux Mint 22.x** or **Ubuntu
24.04+**, with the closest appearance on Mint. Run setup as your normal user.

## New machine

Install Git and Python 3, clone this repository into `~/thomas_config`, then:

```sh
cd ~/thomas_config
./setup.sh                 # show the plan; change nothing
./setup.sh apply           # install and configure the desktop
./setup.sh check           # list remaining differences; nonzero while gaps remain
```

`apply` asks for sudo for system packages. It installs the APT manifest, the
`Brewfile`, the recorded Flatpak apps, and pinned builds of Picom 12.5, Dunst,
Eww, ble.sh, i3lock-color, betterlockscreen, and tmux plugins. It installs the
same ComicShannsMono font files as this machine, Lato, the Mint themes/cursors, config
links, GTK/GSettings/CopyQ preferences, Firefox styles, and PDF indexing services.
Source builds can take time. Rerun after a failure; successful builds are skipped.

Full `apply` asks separately about Neovim configuration/Python tools and the
development/AI bundle. Both default to yes; choices are saved locally. Use
`--no-nvim` or `--no-extras` to decline, or `--yes` to skip prompts. The extras
bundle includes coursework tools, coding CLIs, virtualization, Codex and
Hermes/Ollama. It also enables
libvirt and adds your user to its group; log out and back in for group changes.
The desktop setup itself does not install hardware drivers or alter lid policy.

Select **i3** in your login manager after setup. When the selected theme or its
templates change, setup refreshes supported running desktop components without
restarting the i3 session. It preserves Battery Saver and the running Conky panel
selection. Browsers and existing shells are left open; setup reports their
remaining reload steps. New terminal tabs load the shell configuration. Build
installs take effect when the relevant program is next launched.

Qt 5 apps such as Flameshot use GTK file dialogs through `qt5-gtk-platformtheme`.
The setting lives in `profile` so desktop apps inherit it after login. Flameshot's
screenshot shortcuts also set it explicitly; reload i3's config to apply those
without logging out. Other Qt apps need a new login to inherit the setting.

Kdenlive's application entry uses 96 DPI and a scale factor of 1 so it opens at
100% from Rofi while the rest of the desktop keeps its configured scaling.
Setup installs Kdenlive and links `setup/desktop/org.kde.kdenlive.desktop` into
`~/.local/share/applications/`. Close and reopen Kdenlive after applying the link.

## After pulling on another machine

`Super+Ctrl+C` toggles Live Captions. It opens at the bottom center of the
focused monitor's workspace, up to 1000 pixels wide and 180 pixels tall, with
24 pixels of bottom clearance. Press again to hide; captions keep running.
Setup installs the app from the Flatpak manifest.

```sh
git pull --ff-only
./setup.sh apply --configs-only
./setup.sh check
```

Most configs link directly to this checkout, so Git changes reach them at once.
`--configs-only` reapplies links, desktop preferences, user services, and the
protected Battery Saver helper when its installed copy differs. That update
can ask for sudo. Run full `apply` when package manifests or source revisions change. Git commits and
pushes remain explicit; there is no additional synchronization service.

`./setup.sh link` changes only config links. It is useful for a headless home
restore or inspecting the resulting links before applying desktop preferences.
Conflicting files are moved into `~/.local/state/thomas-config/backups/<time>/`,
with their original relative paths. Existing config directories are merged one
file at a time; unrelated files survive. A correct existing link is left alone.
To restore a backup, remove the corresponding managed link and move the saved
file back to its original path. Do not delete an entire config directory.

## What lives where

| Location | Purpose |
| --- | --- |
| `setup.sh` | Single entry point |
| `setup/main.py`, `setup/tools.py` | One-time/repeatable installation code |
| `setup/links.json` | Repository files and their home destinations |
| `setup/apt*.txt`, `Brewfile`, `setup/Brewfile-extra`, `setup/flatpaks.txt` | Reviewed package lists |
| `setup/sources.json`, `setup/assets.json` | Pinned desktop revisions and asset checksums |
| `setup/desktop/` | GTK files and allowlisted GSettings/CopyQ preferences |
| `codex/` | Portable Codex preferences and global instructions |
| `claude/` | Portable Claude Code settings, instructions, status line and hooks |
| `git/` | Global Git config, ignore list and secret-scan hooks |
| `scripts/` | Runtime desktop helpers |
| `docs/productivity.md` | PDF search, command alerts, audio, and AFK usage |

To save appearance changes made through desktop settings, run `./setup.sh capture`,
review `git diff`, then commit. Capture records the shared GTK selection, font,
cursor and dark/light preference in the selected theme; unrelated allowlisted
preferences stay in `setup/desktop/settings.json`. It does not dump dconf.
Edit theme presets rather than generated GTK files. Add new packages to their
manifest deliberately. Avoid blindly exporting `apt-mark showmanual`: this Mint
installation marks thousands of base libraries and old kernels as manual.

Downloads/builds use `~/.cache/thomas-config`; persistent source checkouts live
in `~/.local/share/thomas-config/sources`. Existing Neovim configs are preserved.
APT, Homebrew, Flatpak, and optional development packages track available updates;
this restores the workflow and appearance, not a byte-identical OS image.
The source machine's retired PyPy 3.10 formula is deliberately excluded from
fresh installs; install a currently supported PyPy separately if needed.

## Desktop themes

[`themes/cozy-mint.toml`](../themes/cozy-mint.toml) is the first complete preset and
the template for new ones. It preserves the existing appearance, including the
different GTK 2 settings, terminal ANSI colors and Lato lockscreen fonts.

```sh
cd ~/thomas_config
theme check                         # read-only check of selected preset and output
theme apply                         # reapply the preset named by themes/active
theme check themes/halloween.toml    # preview differences and missing assets
theme apply themes/halloween.toml
theme apply themes/cozy-mint.toml    # return to the regular theme
```

Holiday presets are included alongside Cozy Mint. Presets live directly under `themes/`; use filenames
such as `halloween.toml`. `theme apply FILE` changes the one-line `themes/active`
selector after successful activation. The selector is local, gitignored state, so
each machine keeps its own choice; without it, setup starts on Cozy Mint. Commit
new presets to share them. There are no automatic commits or pushes.
If selected assets are missing, activation stops before changing appearance;
install them through the existing setup manifests first. Switching downloads
nothing. `theme check` exits nonzero while generated output differs.

`colors.wall` is the paint behind the gecko. Applying a preset lays its picture
(`wallpapers/gecko.png`, a cut-out) on that color and saves the result as
`wallpaper.png` in the theme state folder; an opaque picture covers the wall. The
presets mix their dark tones from the wall, so change both together.

The optional `[gecko]` table dresses it: `skin` is the color of its lit side
(without it the gecko keeps its natural green) and `wears` lists pictures from
`wallpapers/gecko/`, drawn in that order:

```toml
[gecko]
skin = "#B4DB5E"
wears = ["witch-hat"]
```

The accessories are Blender models in `wallpapers/gecko/accessories.py`. Edit or add
one there, then render it by name:

```sh
flatpak run org.blender.Blender -b --factory-startup -P wallpapers/gecko/accessories.py -- witch-hat
```

The preset controls colors, wallpaper, fonts, GTK themes, icons, cursors, and
existing bat/Taskwarrior skin names. Claude Code's theme and status line follow
it too. The optional `colors.accent` sets Claude's second accent (permission,
suggestion and spinner labels, status line folder and clock); presets without it
use `secondary`. OpenCode gets a matching `desktop` theme, selected in
`~/.config/opencode/cli.json`; relaunch OpenCode after switching presets.
Layouts, shortcuts, DPI and power behavior
stay in the shared configuration. Login-screen and boot themes are outside this
version. Applications that ignore system themes need their own integration.

Native config paths remain stable through portable symlinks. Their generated
targets live under `${XDG_STATE_HOME:-~/.local/state}/thomas-config/theme/`;
`themes/.generated` is a local setup-managed link, excluded from Git. Change
appearance in TOML and shared app structure in `themes/templates/`, then reapply.
Do not edit generated files. JSON/shell/Lua palette consumers use the same data.
Activation validates and stages all output, rolls back failed file writes, and
reports any remaining app reloads. Separate applications cannot update atomically.

The Neovim bridge is one setup-managed symlink in its existing `lua/plugins/`
folder, even when Neovim lives in another repository. Keep that installed link
untracked there; its source belongs to this repository. It reuses AstroTheme
without changing its lockfile or pinned version. Restart Neovim once after the
first setup to load the bridge. Later switches refresh on focus or through
`:DesktopThemeReload`; without generated data the editor keeps its own theme.

Firefox loads generated CSS on its next restart. Brave never rereads an unpacked
theme on restart, so the `brave` launcher (`$mod+b`, the menu entry and the default
browser) passes `--load-extension` for the theme folder; new colors appear on the
next Brave launch, and tabs restore as Brave's own startup setting decides. Launching
`/usr/bin/brave-browser` directly keeps the last loaded colors. Existing shells need a new tab/session for prompt,
ble.sh and FZF changes. The switcher never restarts these applications. The
lockscreen image cache rebuilds when wallpaper content changes. Terminal apps
such as Codex can cache their startup colors; relaunch them if colors stay stale.

Manual locking, idle locking, and lid/suspend locking use Betterlockscreen with
the selected preset. Setup records XFCE's lock command; i3 starts `xss-lock` to
lock before sleep. After pulling this change, run `./setup.sh apply --configs-only`;
an existing session's old `xss-lock` command needs a logout/login to be replaced.

Idle timing belongs to xidlehook alone; i3 turns off the X server's own
screensaver and DPMS timeouts, which ignored audio and fullscreen video. Without
input, the screen dims at 1:40 and dims deeper at 9:30, 30 seconds before the
10:00 lock. Suspend follows at 25:00. Touch the mouse or a key during a dim to
restore brightness and restart the countdown. Media that a player reports as
playing over MPRIS (`playerctl -a status`) pauses the countdown; paused videos,
idle browser audio streams, and fullscreen windows do not. Calls and games
without MPRIS do not pause it; use AFK mode for those.

For isolated setup/theme checks, copy the repository into the temporary directory
as well as using an isolated home. Its `themes/.generated` link belongs to that
checkout; repointing the live checkout at temporary state can break the next login.

## Browser paste shortcuts

The Firefox toggle normalizes a redundant outer tabbed/stacked workspace when
its only child is another tabbed/stacked container. This avoids an i3 4.23 gap
rendering bug that resizes background windows on floating focus changes; inner
tabs, stacks, splits, and configured gaps remain intact.

These shortcuts capture context, show the Firefox scratchpad (`Super+G`), and
paste into whatever field the current page has focused:

| Shortcut | Context |
| --- | --- |
| `Super+Ctrl+G` | Highlighted text (X11 primary selection) |
| `Super+Shift+G` | Screenshot of a region you select |
| `Super+Alt+G` | Screenshot of the monitor containing the pointer |

Nothing is submitted. Cancelling region selection changes neither the clipboard
nor the browser. Successful captures replace the clipboard, so if the page has no
focused field you can paste manually. Find these bindings by searching “Browser”
in `Super+F1`.

## Screenshot text

`Super+Print` copies the text in a selected region to the clipboard using Tesseract
with the `tessdata_best` English model (about 0.5 s). Setup installs the pinned model to
`~/.local/share/tessdata`; the helper upscales the capture and inverts dark themes first.

`Super+Shift+Print` is the accurate mode: it sends the capture to the local Ollama model
`qwen3-vl:4b-instruct`, which handles syntax-coloured code, tiny text and table layout better.
It takes about 1–3 s once loaded and about 7 s on first use. Ollama unloads it after
5 idle minutes, which frees about 4.5 GB of GPU memory. Extras setup pulls the model when
Ollama is running. Nothing leaves the machine.

## Shared look

A gecko in front of a painted wall, with solid dark cards on top: no gradients, glow or
glass. Each preset has its own wall colour. Lato for the interface and ComicShannsMono in the terminal. The primary colour marks what is current, amber marks a mode that
changes normal behaviour, and red marks an error.

- **Windows:** thin frames with rounded corners, grey when idle and primary when focused. In
  tabbed containers the active tab is a primary block, or a grey one while the focus is elsewhere.
- **Desktop:** a large clock and one column of cards on the right. See [`conky/README.md`](../conky/README.md).
- **Panels:** Quick Settings, Rofi and the power menu are pieces of the wall with dark cards
  on them. The wallpaper has the same colour, so a primary frame marks their edge;
  notifications have it too, red when critical. Text directly on the wall is bold or large,
  because some walls are mid-tone.
- **tmux:** pills, as in Polybar. The session is on the left (amber while the prefix is held),
  the windows share one pill in the middle with the current one in primary, and copy mode or
  synchronised panes show an amber pill on the right.
- **Prompt:** `folder  branch  virtualenv`, then `❯`. While the folder stays the same,
  scrollback keeps only `❯ command`; remove `prompt_ps1_transient` from `blerc` to keep
  every full prompt.
- **Lockscreen:** the clock sits where the desktop clock does. The ring reacts to typing.

The picom shaders round the frames and join tabs to their windows. `WIDTH` in
`themes/templates/picom/shaders/` is the physical width of `border pixel` in
`themes/templates/i3/config.in` (1 is 2 pixels at 120 dpi), and the tab shader finds the
focused tab by its `$focus-border-color`.

After pulling this look onto a machine with the older desktop widgets, log out and in
once so the old panels stop.

## Clean mode for screen sharing

`Super+Shift+I`, `clean-mode` or the Eww **Clean mode** row toggles a plain look
for interviews and screen shares; `clean-mode on|off|status` also work. While it is on:

- i3 has no gaps and flat grey frames and tabs (`i3/clean-mode.conf`). Picom runs the
  effect-free Battery Saver profile: no shaders, corners, blur, shadows or fades.
- Polybar shows a plain text bar: workspaces, Wi-Fi, battery, clock. Click the clock
  for Quick Settings, which turn flat, square and icon-free.
- Desktop widgets hide. The Widgets row reads "Clean mode"; its own On/Off choice returns
  when clean mode ends.
- Kitty uses a solid background and DejaVu Sans Mono (`kitty/clean-mode.py`).
- tmux shows only ` 1 nvim  2 bash `, without the session badge or glyphs.
- The prompt is `~/project (main) $`, `ls`/`la` drop icons, ble.sh hides its
  exit and run-time marks, and new shells skip the greeting banner.
- Neovim's dashboard has no name banner (new Neovim sessions only).

Everything open switches immediately (shells at their next prompt). The state is
`~/.local/state/thomas-config/clean-mode`, a link to the i3 overrides that the i3 config
includes, so it survives a reboot until toggled off. The wallpaper and notifications
are unchanged; turn on Do not disturb separately.

## Polybar and Eww Quick Settings

Polybar is a row of pills. Workspaces and the window title are on the left; status icons
and the date and clock are on the right. Most icons are neutral, and amber marks a mode
that changes normal behaviour: Do not disturb, AFK or a locked Win key. Media, the
timer and the microphone appear only when they have something to say; the microphone
icon means muted, and clicking it unmutes. The battery percentage appears at 15% or
below. The exact volume, GPU mode and display rate are in Quick Settings.

Click the clock, Wi-Fi, or battery to toggle Quick Settings. Click outside the
panel, use its Close button, or press **Super+Escape** to close it. Escape alone
keeps its normal behavior in applications.

Panel actions run one at a time. The panel bypasses i3 window management and
receives keyboard focus, so it also works above fullscreen applications. Outside
clicks and focus changes close it without a full-screen click catcher. A watcher
runs only while the panel is open and resets an unresponsive Eww process; Close and
**Super+Escape** use the same recovery. Failed or interrupted opens close the panel.
`./setup.sh apply` installs `coreutils`, `util-linux`, and `python3-xlib` for
timeouts, locking, and passive click detection. The existing Eww links and
generated i3 configuration carry these changes.

**Controls → Widgets** hides or shows the desktop widgets (Conky). While off, the
flag `~/.local/state/thomas-config/conky-off` keeps i3 reloads and later logins
from starting them; switch it back on (or delete the file and run
`~/thomas_config/conky/run.sh`) to restore them. It is disabled while
Battery Saver is on.

## Mod key warning

ASUS gaming laptops lock the Win (Super) key in firmware with `Fn+Win`, with no
light, and the lock may survive a reboot. Press `Fn+Win` again to unlock it.

Polybar shows an amber **Win locked? Fn+Win** warning when you lock a working key, and it
stays. Unlocking and pressing a locked key send the same code, so either one hides the
warning after 3 seconds; a working Super press hides it at once. If pressing Super brings
it back, the key is still locked. Clicking the warning shows the steps; Linux has no
known way to release the lock itself.

It cannot show the lock before a key press, does not appear in clean mode, and does not
detect other causes, such as an app grabbing the keyboard or i3 resize mode (press Escape).

The power menu (lock, sleep, logout, restart, shutdown) also opens without Super:
`Ctrl+Alt+Delete`, or right-click the Polybar clock. If the desktop does not respond,
press `Ctrl+Alt+F1`, log in and run `systemctl reboot`.

## Listen mode

Listen keeps the last minute of microphone and desktop audio, and asks Claude
about it when you press a key.

- `Super+Shift+/` or the Eww **Listen** tile turns it on or off.
- The pencil on the **Listen** tile opens your context file,
  `~/.config/thomas-config/listen.txt`, in the default text editor. Write anything useful,
  such as the topic, the people, or a project name, and save; every question
  uses the saved text, even while Listen is on. Leave it empty to let Claude work it out.
  The first lines can set `model:` (`haiku`, `sonnet`, `opus`, `fable` or a full model
  name), `effort:` (`low`, `medium`, `high`, `xhigh` or `max`) and `fast:` (`on` or `off`).
  Fast mode is Claude Code's quicker, more expensive mode. It needs extra usage turned on for
  your Claude account and a model that supports it, such as `opus`. Otherwise the answer says it was not used.
- `Super+/` transcribes the buffer and shows the answer at the top right without
  taking focus. `Super+Escape` closes it. Opening Quick Settings also closes it.
  Press it again to drop a running question and ask about the newest minute.

Each press asks Claude twice at once. One answers from memory in two to three seconds; the
other can search the web, which takes about 10 to 17 seconds, and then replaces that answer.
"Looking it up…" marks an answer that is still being checked.

Claude Code runs with web search, as Sonnet with high effort unless the file says otherwise. If the context names a
folder known to zoxide, Claude can also read that folder; the longest name wins, so a
common word such as "code" can match a folder called `code`. Otherwise it gets the folder
open in your most recent tmux terminal. Hidden folders are never used. It cannot run commands, edit files, open
arbitrary URLs, or read `.env*`, `local/`, `*.key` and `*.pem`.

Audio stays in RAM under `$XDG_RUNTIME_DIR/thomas-listen/` and is deleted when Listen
stops. Transcription is local. Each ask sends the transcript, your context, and any
project files Claude reads to Anthropic. A muted microphone records silence.
Desktop audio is still recorded while built-in speakers are muted, but not if the app or tab itself is muted.
After switching speakers or headphones, turn Listen off and on to follow the new output. Listen
records everyone in the room or call, so get their consent where it is required.

Handy transcribes with Parakeet (English only). If that returns nothing, the model
selected in Handy is tried. `./setup.sh apply` installs Handy and the Parakeet model
(700 MB); Claude Code comes with the optional AI tools and needs
a sign-in. Recorder errors: `journalctl --user -u thomas-listen`.

## Translate highlighted text

Highlight text in any app and press `Super+Shift+T`. Claude translates it to Vietnamese
and shows the result at the top right in two to three seconds, without taking focus or
changing the clipboard. `Super+Escape` closes it. It shares the panel with Listen mode, so
the newer request replaces a running one. The limit is 1500 characters.

Claude also gets a screenshot of the active window. That shows who is speaking to whom and
what the topic is, which decides Vietnamese pronouns and technical terms. Everything visible
in that window goes to Anthropic, so do not use it with passwords or private data on screen.
Claude runs without tools, as Sonnet with low effort. `LANGUAGE` and `MODEL` at the top of
`scripts/translate.py` change the target language and the model.

Dragging with the mouse in tmux counts as highlighting. Claude Code must be installed and signed in.

## Polybar timer

Open Eww Quick Settings by clicking the clock or status area, then choose
**Controls → Timer**. Its menu starts one countdown or stopwatch at a
time. The timer stays hidden from Polybar until started, then appears beside the
clock. Paused and finished timers stay visible until cleared:

- **Left click:** choose a countdown in minutes (presets or a custom value, up to
  1440), start a stopwatch, pause/resume, or clear. Escape cancels the menu.
- **Middle click:** pause or resume.
- **Right click:** clear and hide the timer from Polybar.

Countdown completion shows **Done** and sends a desktop notification. Seconds
update only while running; paused and idle timers wait for state changes. Elapsed
time includes suspend and ignores wall-clock changes. State stays private in
`$XDG_RUNTIME_DIR/thomas-polybar-timer/` (normally `/run/user/<uid>/`), survives
Polybar reloads, and resets on reboot. Polybar must be running to deliver an alert;
an overdue countdown alerts when the bar next starts.

`./setup.sh apply` already installs Python 3, PyGObject, Rofi, Polybar, and
`notify-send`, and links this feature through the existing checkout and Polybar
links. After pulling, close the Eww flyout, apply config links, then reload Eww
and restart Polybar:

```sh
./setup.sh apply --configs-only
eww -c ~/thomas_config/eww reload
~/.config/polybar/shapes/launch.sh
```

## Git secret scan

`git/gitconfig` sets `core.hooksPath` to `git/hooks/`, so every repository on
this machine runs `git/secret-scan` before it commits or pushes. Only your Git
config points there; other clones of a repository are unaffected.

- `pre-commit`: `gitleaks` checks the staged changes.
- `pre-push`: `gitleaks` and `trufflehog` check the commits the remote does not
  have yet, which also catches commits made with `--no-verify`.

Findings print redacted. Bypass one false positive with `--no-verify`. After
the scan, the repository's own `.git/hooks/pre-commit` or `pre-push` still runs
(git-lfs, pre-commit); its other `.git/hooks/` do not.

A repository that sets its own `core.hooksPath` (Beads, Husky) skips the global
hooks. Add the scan line from `git/hooks/pre-commit` near the top of that
repository's `pre-commit` and `pre-push`: it does nothing on machines without
`~/thomas_config`, and Beads keeps it outside its markers. `bd init` copies it in
automatically, plus two `.backup` copies that can be deleted. Check a
repository with `git config --show-origin core.hooksPath`.

## Codex

`codex/config.toml` stores portable model, reasoning, UI, MCP, marketplace and
plugin preferences. `link`, `apply`, and `apply --configs-only` merge these values
into `~/.codex/config.toml`, backing up changes first. Extra local settings,
browser tokens, project trust, and hook approvals survive. The resulting local
file has mode `600`; rewriting it does not preserve TOML comments. Edit the
repository defaults to carry preference changes to another machine, then rerun
setup after pulling. `check` reports differences without writing anything.

Global `AGENTS.md` links directly from `codex/`. The whole `.codex`
directory and its live config are deliberately kept local: Codex writes private
and machine-specific state there.

On a new machine, `./setup.sh apply --extras` also installs Codex and the skills CLI
through `setup/npm-extra.txt`. It restores missing global
skills recorded in `setup/sources.json` and missing plugins from the configured
marketplaces, downloading missing marketplace catalogues first. Existing
skills/plugins are kept. Plugin npm dependencies are
checked and repaired with locked production packages and lifecycle scripts
disabled, including ECC's `js-yaml` dependency. Repeat runs skip completed work.
Registry packages and newly downloaded skills/plugins follow their upstream
versions; plugin caches and `node_modules` are not stored in Git.
The old `compress` skill is covered by `caveman-compress`; an existing local
`compress` installation is retained.

Sign in to Codex and reconnect account-backed apps/MCP servers on the new
machine. If the OpenAI catalogue is unavailable while signed out, setup reports
the Canva and Superpowers plugins as pending; install them through `/plugins`
after signing in. Review plugin hooks in `/hooks`; setup does not transfer hook trust.
Custom pet assets, saved command approvals, conversations, memories and other
runtime data require a separate private backup. Restart Codex when convenient to load changed settings.
See the [official configuration precedence](https://learn.chatgpt.com/docs/config-file/config-basic#configuration-precedence).

## Claude Code

`claude/settings.json` stores portable hooks, status line, plugins, marketplaces
and preferences. `link`, `apply`, and `apply --configs-only` merge it into
`~/.claude/settings.json`, backing up changes first; other local keys survive.
Lists such as hook arrays are replaced, not appended. `claude/CLAUDE.md` holds
Claude's own global instructions, separate from Codex; it and the status
line link from `claude/`. Credentials, `~/.claude.json`,
sessions and plugin caches stay local.

The settings turn off claude.ai sync: `disableClaudeAiConnectors` stops account
connectors (Gmail, Drive, Docs) loading as MCP servers, and
`syncClaudeAiPlugins`/`syncClaudeAiSkills` stop account plugins and skills.

`./setup.sh apply --extras` installs Claude Code through the official installer
when `claude` is missing, copies the skills listed under `claude-code` in
`setup/sources.json` into `~/.claude/skills` (replacing links into other agents'
skill folders), and adds missing marketplaces and plugins. It also installs
Blender Lab's official MCP add-on (pinned in `setup/sources.json`) into Flathub
Blender and registers the `blender` MCP server; the add-on listens on
`localhost:9876` while Blender is open. The server runs model-written Python
inside Blender without guards, so keep important files backed up. Repeat runs skip
completed work. Sign in with `claude` afterwards, authenticate Figma through
`/mcp`, and restart Claude Code to load changed settings.

## Ralph TUI

The Ralph runners and Ralph's own defaults live in their own repository,
[ralph-afk](https://github.com/Thomastienn/ralph-afk). Setup clones it once into
`~/scripts/ralph-afk` (extras only). It links `bin/ralph` and `bin/ralph-afk`
into `~/.local/bin`, and the files under `ralph-tui/` (global `config.toml`, the
`beads-resume` tracker and its `beads.hbs` prompt) into `~/.config/ralph-tui/`.
Ralph's `sessions.json` and other state stay local. `git/ignore` keeps Ralph
runtime files out of every repository. Ralph, Bun, `bd` and `bv` are installed
separately. Update the repository with `git -C ~/scripts/ralph-afk pull`.

## Hermes

`hermes/config.yaml` holds portable preferences for the local `qwen3.5:9b`
model, toolsets, terminal, display, memory limits, and manual command approvals.
`link`, `apply`, and `apply --configs-only` merge these into
`~/.hermes/config.yaml`, backing up changes and keeping local credentials,
provider entries, Discord settings, and other unowned keys. The local config
has mode `600`; YAML comments are not preserved. `check` reports differences
without writing files. Settings changed through Hermes stay local until you
deliberately update the repository defaults.

`hermes/SOUL.md` links to `~/.hermes/SOUL.md`. It sets a concise personal-assistant
voice, honors advice-only requests, and requires actual tool results before
reporting saved memory, reminders, or completed actions. The personality overlay
is set to `none`, so the previous surfer preset does not compete with it.
This uses Hermes's [supported SOUL.md customization](https://hermes-agent.nousresearch.com/docs/user-guide/features/personality)
and keeps its built-in tool guidance and model chat template. A prompt cannot
guarantee tool accuracy; test important workflows with the actual local model.

On a new machine, `./setup.sh apply --extras` installs missing Hermes using the
official installer pinned and checksum-checked in `setup/sources.json`. Bundled
skills come with Hermes; the existing optional Impeccable skill is restored via
`hermes skills install impeccable` when missing. That skill follows its upstream
version; existing skill copies are kept. Existing Hermes installations are not
upgraded or replaced; use `hermes update` explicitly.

If Ollama is missing, extras installs the official binaries (including GPU
backends) through the [Homebrew Cask](https://github.com/Homebrew/homebrew-cask/blob/HEAD/Casks/o/ollama-binary.rb)
recorded in `setup/hermes.Brewfile`. Setup does not start Ollama or change GPU drivers.
Start the local server with `ollama serve` (or your existing service), then run
`ollama pull qwen3.5:9b`. Model weights are downloaded separately and not stored in
Git. If you use a different host or model, update the portable endpoint/model
preferences before applying them there.

The whole `.hermes` home stays local. Credentials (`.env`, `auth.json`), account
allowlists, chats, learned memories, task/cron data, skill usage/archives, browser
profiles, caches, tool binaries, and databases are not copied into this checkout.
Use a separate private backup for that state and reconnect messaging accounts on
new machines. No gateway is enabled or restarted by setup. Start a fresh Hermes
session when convenient to load the prompt and preferences; a running gateway
may need a manual restart.

## Battery Saver

Click the battery or Wi-Fi area in Polybar, then switch **Battery Saver** in
Quick Settings. It is manual, survives sleep and i3 reloads, and resets after
reboot. The equivalent commands are:

```sh
python3 ~/thomas_config/scripts/battery-mode.py on
python3 ~/thomas_config/scripts/battery-mode.py off
python3 ~/thomas_config/scripts/battery-mode.py toggle
python3 ~/thomas_config/scripts/battery-mode.py status
```

The mode selects 60 Hz on supported internal panels without changing resolution,
lowers brightness to at most 20%, turns off keyboard lighting, disables CPU turbo,
prefers CPU energy saving and a supported quiet firmware profile, and caps Intel
CPU performance at 40% where supported. An existing lower CPU ceiling or brightness
is preserved. The ceiling is 40% of maximum turbo, so it can sit below base clock
(about 1.9 GHz on an i7-12700H, base 2.3 GHz); `scaling_max_freq` still shows base
clock. It limits performance, not CPU utilization or watts; CPU-heavy jobs can
take longer. Limits also stay on while charging until Battery Saver is switched
off. Picom's decorative effects are removed, while compositing and VSync stay
enabled for reliable rendering; fullscreen windows such as video bypass the
compositor after one second.

Brave (deb install) gets Energy Saver through a managed policy while the mode is
on, so `brave://settings/performance` shows "Managed by your organization" and
Energy Saver only acts when unplugged. Turning saver off, or rebooting, removes
the policy and returns Brave to its own setting. Brave watches its policy
directory; if `brave://policy` still shows the old state, use **Reload policies**.

All managed Conky panels stop, including weather and calendar/tasks. Scheduled PDF
indexing pauses; an already running index finishes, existing search still works,
and Ctrl+R can request an index manually. Automatic update checks from the panel
use a cached count, or show `Deferred`. Applications, ActivityWatch, clipboard,
network connections, downloads, and active jobs continue running. Turning saver
off restores only the panels and PDF timer that were running beforehand, along
with captured settings except those subsequently adjusted by hand.

After logging out/in once to activate the updated xidlehook configuration, saver
blanks idle displays after two minutes. Playing MPRIS media, AFK mode, and logind
idle inhibitors prevent this early blanking. Input wakes the screen;
the existing ten-minute lock and twenty-five-minute suspend timing is unchanged.
Disabled/unavailable DPMS or failed inhibitor checks leave the screen on. Refresh
and brightness changes affect the internal panel only; idle blanking uses DPMS
and therefore affects all displays.

Installation is part of `./setup.sh apply`; an existing machine with TLP and
pkexec already installed can use `./setup.sh apply --configs-only`. No desktop
restart is required for the toggle: reload Eww to expose the new button. The new
idle timer needs one logout/login. Setup starts a small
event-driven user service for display changes and wake events; future i3 logins
start it automatically. It has no periodic polling loop.

TLP remains the sole power manager. The installer copies a fixed helper into
root-owned `/usr/local/libexec`, installs a narrowly scoped Polkit action for the
active local user, and links a dedicated TLP drop-in to a root-owned runtime file.
The runtime file disappears at reboot and is never captured into Git.

`setup/tlp.conf` captures the host's normal TLP preferences: Bluetooth off at
startup and 80% charge-stop thresholds for BAT0/BAT1. Both `apply` and
`apply --configs-only` install it as root-owned `/etc/tlp.conf`, backing up an
existing different file under `/var/backups/thomas-config/<time>/`. Other TLP
drop-ins remain in place; unspecified settings use the installed TLP defaults.
Edit the repository copy and rerun setup to reproduce changes on each machine.
Charge thresholds require hardware support; verify with `sudo tlp-stat -b` on a
new laptop, since some drivers also require a start threshold. Stop any competing
power manager deliberately before using Battery Saver. Explicit settings that
conflict with its temporary overrides are reported rather than silently changed.

Check the button's tooltip or the JSON `status` output for unsupported controls,
manual overrides, and restoration errors. Failed activation attempts roll back;
if restoration is interrupted, run `off` again. Diagnostic Picom output is in
`$XDG_RUNTIME_DIR/thomas-battery-mode/picom.log`. Normal appearance remains the
default after reboot.

The tooltip includes a passive NVIDIA runtime power state when available. It
does not poll `nvidia-smi`, and an active GPU can be legitimate when a GPU app or
a connected display needs it. Wireless/USB policies, GPU drivers, BIOS settings,
and sleep/lid rules are unchanged. Actual battery savings require an unplugged
measurement with a comparable workload; isolated tests do not establish runtime.

### Optional Intel desktop and NVIDIA on-demand

On a supported Intel/NVIDIA laptop, install the distribution's graphics drivers,
then explicitly select hybrid graphics through setup:

```sh
./setup.sh apply --graphics on-demand
# With dependencies already installed:
./setup.sh apply --configs-only --graphics on-demand
```

Ordinary setup does not change graphics profiles. Selection uses `prime-select`
and can update initramfs; it never logs out, restarts the desktop, or reboots.
**Save your work, then log out and back in.** Check `glxinfo -B` for the default
Intel renderer and `xrandr --listproviders` for the NVIDIA offload provider. A
selected on-demand profile does not prove the running desktop has switched.

Launch an OpenGL GPU application explicitly with:

```sh
__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia application
```

For Vulkan/EGL, `__NV_PRIME_RENDER_OFFLOAD=1` is sufficient. CUDA applications use
NVIDIA through their own device selection. Check the detected NVIDIA PCI device's
`power/runtime_status` under `/sys/bus/pci/devices` after GPU applications exit:
on battery, supported runtime power management should eventually report
`suspended`. GPU-connected monitors and active GPU clients can prevent suspension.

If logout/login does not activate the profile, report the pending state and reboot
when convenient; setup does not force it. To return to NVIDIA desktop rendering:

```sh
./setup.sh apply --configs-only --graphics nvidia
# Save work, then log out/in (or reboot if needed).
```

Hybrid selection persists across reboots independently of the manual Battery
Saver toggle. Older saver snapshots remain restorable; new limits take effect
on the next activation.

## Memory: zram swap

Setup installs `systemd-zram-generator` and creates a compressed swap device in
RAM (`/dev/zram0`, zstd, up to 8 GiB uncompressed). It has swap priority 100,
so the kernel uses it before the disk swapfile, which stays as overflow.
`/etc/sysctl.d/99-thomas-zram.conf` sets `vm.swappiness = 180` and
`vm.page-cluster = 0`, because swapping to RAM is cheaper than dropping file
cache. Check it with `swapon --show` or `zramctl`.

`./setup.sh apply --configs-only` turns it on live once the package is
installed. Setup never turns off a running zram device. A size or algorithm
change takes effect after reboot.

## Staying responsive under load

Priority follows how a program was started, so there is no list of app names.
A program inherits the systemd group of whatever launched it:

- i3 and everything it starts (Rofi, the power menu, Polybar, the lock screen,
  shortcut helpers) stay in the login session's scope. It gets ten times the CPU
  weight of the apps group, and 1 GiB of memory the kernel avoids swapping out.
  A new i3 shortcut gets this automatically. Xorg has similar protection.
- Terminals' shells and Flatpaks already run in their own groups at normal
  priority. Rofi app launches, Brave, Firefox, Nemo and virt-manager join them
  through `scripts/app-scope.sh`. Use that script for any new i3 shortcut that
  opens a heavy app.

The limits only matter under contention. An idle machine gives apps everything.

`earlyoom` ends the process with the highest kernel OOM score when available
memory is at most 5% and free swap at most 45%. That is usually a browser tab.
See what it ended with `journalctl -u earlyoom`.

Disk bandwidth is not prioritised, so heavy disk writes can still cause delays.
If even the power menu fails, hold Alt+SysRq and press S, U, B slowly. The kernel
syncs disks, remounts them read-only and reboots, without a clean app shutdown.

Setup installs the drop-ins from `setup/responsive/` and applies them live.
Apps already open keep their old group until they are restarted. Check with
`systemctl show session-$XDG_SESSION_ID.scope -p CPUWeight -p MemoryLow`.

## Remaining machine-specific steps

- Launch Firefox once to create a default profile, then rerun `apply --configs-only`
  to link its CSS and `user.js`. Both native and Ubuntu Snap profile locations
  are detected. Restart Firefox to load the styles.
- Load the [Brave theme](../brave/README.md) through `brave://extensions`. Browser
  extensions, sessions, accounts, and logins require browser sync or manual setup.
- Install GPU/laptop drivers using the distribution's tools. Battery names,
  display modes and compositor support depend on hardware. The bar detects
  battery/adapter names; refresh toggling uses the active resolution's supported rates.
  Brightness keeps the existing NVIDIA WMI preference when available and falls
  back to a detected backlight. Touchpads are found by name instead of numeric ID.
- Setup installs ActivityWatch and Boomer for the existing autostart/magnifier
  bindings. Personal tools and work repositories remain separate.
- Keep SSH keys, tokens, clipboard history, Taskwarrior data, and
  coursework outside this repository. Back them up separately when migrating.
- Verify physical lid/sleep behavior and actual audio routing on the new machine.

Installer references: [Homebrew](https://docs.brew.sh/Installation),
[Brave](https://brave.com/linux/), [Eww](https://elkowar.github.io/eww/),
[Picom](https://github.com/yshui/picom), [Dunst](https://dunst-project.org/),
[Nerd Fonts](https://github.com/ryanoasis/nerd-fonts/releases/tag/v3.4.0).

## Validation scope

Dependency installation, pinned C/Nim builds, appearance/application assets,
Neovim checkout, optional choices and repeat runs were checked in disposable
Ubuntu 24.04 containers (Mint 22's base). Full Homebrew/Flatpak/AI installation,
Mint GUI login and hardware behavior still need a fresh Mint VM or machine.
For isolated checks, copy the checkout too; never repoint the live theme link.
