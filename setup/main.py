#!/usr/bin/env python3
"""Repeatable Mint/Ubuntu setup. Git owns config; this applies its installation steps."""

import argparse
import configparser
from datetime import datetime
import json
import os
from pathlib import Path
import pwd
import re
import shlex
import shutil
import subprocess
import sys

import tools
import power
import graphics
import agy
import claude
import codex
import hermes
import opencode
import login_tracking
import responsive
import zram

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
HOME = Path.home()
STATE = HOME / ".local/state/thomas-config"
CACHE = HOME / ".cache/thomas-config"
RALPH = HOME / "scripts/ralph-afk"
BACKUP = STATE / "backups" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")

sys.path.insert(0, str(REPO / "scripts"))
import theme


def run(args, **kwargs):
    print("+", shlex.join(str(arg) for arg in args), flush=True)
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def output(args):
    return subprocess.check_output([str(arg) for arg in args], text=True, stderr=subprocess.DEVNULL, timeout=30).strip()


def lines(name):
    return [line.split("#", 1)[0].strip() for line in (ROOT / name).read_text().splitlines()
            if line.split("#", 1)[0].strip()]


def choices():
    path = STATE / "choices.json"
    saved = json.loads(path.read_text()) if path.exists() else {}
    if not isinstance(saved, dict) or any(key not in ("nvim", "extras") or type(value) is not bool
                                          for key, value in saved.items()):
        raise ValueError(f"Invalid setup choices: {path}")
    return {"nvim": True, "extras": True, **saved}


def select_choices(args):
    selected = choices()
    for name, question in [("nvim", "Load Neovim configuration and Python tools?"),
                           ("extras", "Install development, AI and virtualization tools?")]:
        value = getattr(args, name)
        if value is None and not args.yes and sys.stdin.isatty():
            default = selected[name]
            while True:
                answer = input(f"{question} {'[Y/n]' if default else '[y/N]'} ").strip().lower()
                if answer in ("", "y", "yes", "n", "no"):
                    value = default if not answer else answer in ("y", "yes")
                    break
                print("Enter y or n.")
        if value is not None:
            selected[name] = value
    return selected


def backup(path):
    saved = BACKUP / path.relative_to(HOME)
    saved.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(path), str(saved))
    print(f"Backup: {path} -> {saved}")


def link(source, target, apply=True):
    if not source.exists():
        if apply:
            raise FileNotFoundError(f"Missing configuration source: {source}")
        return [f"{target.relative_to(HOME)} (missing source: {source})"]
    if target.resolve() == source.resolve():
        return []
    if source.is_dir() and target.is_dir() and not target.is_symlink():
        return [item for child in sorted(source.iterdir()) if child.name != "__pycache__"
                for item in link(child, target / child.name, apply)]
    changes = [str(target.relative_to(HOME))]
    if apply:
        # Never traverse a foreign symlinked parent and alter another application's tree.
        for parent in reversed(target.parents):
            if parent == HOME or not parent.is_relative_to(HOME):
                continue
            if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                backup(parent)
            if not parent.exists():
                parent.mkdir()
        if target.exists() or target.is_symlink():
            backup(target)
        target.symlink_to(source, target_is_directory=source.is_dir())
    return changes


def configured_links():
    yield REPO, HOME / "thomas_config"
    for source, target in json.loads((ROOT / "links.json").read_text()).items():
        if not choices()["extras"] and source.startswith(("agy/", "claude/", "codex/", "hermes/", "opencode/")):
            continue
        yield REPO / source, HOME / target
    if choices()["extras"] and (RALPH / "bin").is_dir():
        for name in ("ralph", "ralph-afk"):
            yield RALPH / "bin" / name, HOME / ".local/bin" / name
        for name in ("config.toml", "plugins/trackers/beads-resume.js", "templates/beads.hbs"):
            yield RALPH / "ralph-tui" / name, HOME / ".config/ralph-tui" / name
    activitywatch = HOME / ".local/opt/activitywatch/aw-qt"
    if activitywatch.is_file():
        yield activitywatch, HOME / ".local/bin/aw-qt"
    # Keep this a real directory: systemctl writes enablement links below it.
    for source in sorted((REPO / "systemd/user").iterdir()):
        if source.suffix in (".service", ".timer"):
            yield source, HOME / ".config/systemd/user" / source.name
    # Fresh setup can link nvim to its source checkout; never replace that parent.
    nvim = (HOME / ".config/nvim").resolve()
    loader = nvim / "lua/lazy_setup.lua"
    if (choices()["nvim"] and nvim.is_relative_to(HOME) and loader.is_file() and 'import = "plugins"' in loader.read_text()
            and 'AstroNvim/AstroNvim' in loader.read_text() and (nvim / "lua/plugins").is_dir()
            and not any((nvim / p).is_symlink() for p in ["lua", "lua/plugins"])):
        yield REPO / "themes/nvim.lua", nvim / "lua/plugins/zz-desktop-theme.lua"


def firefox_links():
    for root in [HOME / ".mozilla/firefox", HOME / "snap/firefox/common/.mozilla/firefox"]:
        parser = configparser.ConfigParser()
        parser.read(root / "profiles.ini")
        defaults = [parser[s].get("Default") for s in parser.sections() if s.startswith("Install")]
        installs = configparser.ConfigParser()
        installs.read(root / "installs.ini")
        defaults += [installs[s]["Default"] for s in installs.sections() if "Default" in installs[s]]
        profiles = [parser[s] for s in parser.sections() if s.startswith("Profile")]
        for profile in profiles:
            selected = profile.get("Path") in defaults if defaults else profile.get("Default") == "1"
            if not selected:
                continue
            path = Path(profile["Path"])
            directory = root / path if profile.get("IsRelative", "1") == "1" else path
            if directory.is_dir():
                yield REPO / "firefox/user.js", directory / "user.js"
                for name in ["userChrome.css", "userContent.css"]:
                    yield REPO / "firefox" / name, directory / "chrome" / name


def setup_calendar():
    path = REPO / "local/theme-calendar.toml"
    if not path.exists():
        theme.atomic(path, (REPO / "themes/calendar.example").read_bytes())
        path.chmod(0o600)
    print("Personal dates: edit local/theme-calendar.toml and enable birthday/anniversary entries.")


def apply_links():
    setup_calendar()
    theme.apply(live=False)
    theme.bridge()
    changes = []
    for source, target in [*configured_links(), *firefox_links()]:
        changes.extend(link(source, target))
    for directory in [HOME / ".config/thomas-pdfs", HOME / ".cache/thomas-pdf-search"]:
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        directory.chmod(0o700)
    print(f"Applied {len(changes)} links. Existing conflicts backed up under {BACKUP}.")
    if choices()["extras"]:
        agy.configuration(HOME, backup)
        codex.configuration(HOME, backup)
        hermes.configuration(HOME, backup)
        opencode.configuration(HOME, backup)
    if choices()["nvim"] and not any(target.name == "zz-desktop-theme.lua" for _, target in configured_links()):
        print("Pending: Neovim theme bridge needs the managed AstroNvim configuration.")


def settings(capture=False):
    # Homebrew's GSettings can use a different backend from the actual desktop.
    path = ROOT / "desktop/settings.json"
    data = json.loads(path.read_text())
    appearance = theme.gsettings(theme.load()[0])
    captured = {}
    for schema, values in appearance.items():
        data["gsettings"].setdefault(schema, {}).update(values)
    try:
        schemas = output(["/usr/bin/gsettings", "list-schemas"]).splitlines()
    except (OSError, subprocess.SubprocessError):
        print("Pending: desktop settings need gsettings and a user session.")
        return
    for schema, values in data["gsettings"].items():
        if schema not in schemas:
            continue
        for key, value in values.items():
            if capture:
                values[key] = output(["/usr/bin/gsettings", "get", schema, key])
                if key in appearance.get(schema, {}):
                    captured.setdefault(schema, {})[key] = values[key]
            else:
                run(["/usr/bin/gsettings", "set", schema, key, value])
    if Path("/usr/bin/xfconf-query").is_file() and os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        for channel, values in data["xfconf"].items():
            for key, value in values.items():
                args = ["/usr/bin/xfconf-query", "-c", channel, "-p", key]
                if capture:
                    try:
                        values[key] = output(args)
                    except subprocess.SubprocessError:
                        print(f"Could not capture XFCE {key}; kept recorded value.")
                else:
                    run([*args, "-n", "-t", "string", "-s", value])
    else:
        print("Pending: XFCE lock command needs xfconf and a user session.")
    if capture:
        theme.capture_settings(captured, codex.toml_text)
        for schema, values in appearance.items():
            for key in values:
                data["gsettings"][schema].pop(key, None)
        # Only keys already in the allowlist; never clipboard data or tab contents.
        for key in data["copyq"]:
            try:
                value = output(["copyq", "config", key])
                if value:
                    data["copyq"][key] = value
            except (OSError, subprocess.SubprocessError):
                print(f"Could not capture CopyQ {key}; kept recorded value.")
        path.write_text(json.dumps(data, indent=2) + "\n")
    else:
        # CopyQ's CLI starts a server if needed; never start one during a headless install.
        if not os.environ.get("DISPLAY"):
            print("Pending: run setup.sh apply --configs-only in the desktop to configure CopyQ.")
            return
        for key, value in data["copyq"].items():
            try:
                run(["copyq", "config", key, value])
            except (OSError, subprocess.SubprocessError):
                print("Pending: open CopyQ, then rerun setup.sh apply --configs-only for its settings.")
                break


def services():
    if not (Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")) / "bus").exists():
        print("Pending: log in, then run setup.sh apply --configs-only for user services.")
        return
    if (HOME / ".local/bin/dunst").exists():
        path = HOME / ".local/share/dbus-1/services/org.freedesktop.Notifications.service"
        text = ("[D-BUS Service]\nName=org.freedesktop.Notifications\n"
                f"Exec={HOME}/.local/bin/dunst\nSystemdService=dunst.service\n")
        if not path.exists() or path.read_text() != text:
            if path.exists() or path.is_symlink():
                backup(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
    timer = HOME / ".config/systemd/user/thomas-theme-calendar.timer"
    # 9router.service was replaced by omniroute.service.
    router = timer.parent / "9router.service"
    obsolete = [timer.parent / "timers.target.wants" / timer.name, timer, router]
    if any(path.exists() or path.is_symlink() for path in obsolete):
        for unit in [timer.name, router.name]:
            if output(["systemctl", "--user", "show", unit, "-p", "ActiveState", "--value"]) == "active":
                run(["systemctl", "--user", "stop", unit])
        for path in obsolete:
            if path.exists() or path.is_symlink():
                backup(path)
    run(["systemctl", "--user", "daemon-reload"])
    environment = [key for key in ["DISPLAY", "XAUTHORITY"] if os.environ.get(key)]
    if environment:
        run(["systemctl", "--user", "import-environment", *environment])
    if os.environ.get("DISPLAY") and power.FILES[0][1].is_file():
        run(["systemctl", "--user", "start", "thomas-battery-mode.service"])
    if choices()["extras"] and shutil.which("omniroute"):
        run(["systemctl", "--user", "start", "omniroute.service"])
    if shutil.which("recollq") and shutil.which("recollindex"):
        run(["systemctl", "--user", "enable", "thomas-pdf-index.timer"])
        if not (Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")) /
                "thomas-battery-mode/active").exists():
            run(["systemctl", "--user", "start", "thomas-pdf-index.timer"])
            run(["systemctl", "--user", "start", "--no-block", "thomas-pdf-index.service"])


def packages(extras):
    os_release = Path("/etc/os-release").read_text()
    if not re.search(r'^ID=(?:"?)(?:linuxmint|ubuntu)(?:"?)$', os_release, re.M):
        raise RuntimeError("Full installation supports Linux Mint and Ubuntu. Use link/check elsewhere.")
    run(["sudo", "apt-get", "update"])
    names = lines("apt.txt") + (lines("apt-extra.txt") if extras else [])
    if re.search(r'^ID="?linuxmint"?$', os_release, re.M):
        names += ["mint-themes", "mint-y-icons", "mint-cursor-themes", "firefox", "touchegg"]
    else:
        names += ["firefox"]
    run(["sudo", "apt-get", "install", "-y", "--no-install-recommends", *names])
    brew = Path("/home/linuxbrew/.linuxbrew/bin/brew")
    if not brew.exists():
        installer = CACHE / "homebrew-install.sh"
        run(["curl", "-fL", "https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh", "-o", installer])
        run(["sudo", "-v"])
        run(["bash", installer], env=dict(os.environ, NONINTERACTIVE="1"))
    run([brew, "bundle", "install", "--no-upgrade", f"--file={REPO / 'Brewfile'}"])
    if extras:
        run([brew, "bundle", "install", "--no-upgrade", f"--file={ROOT / 'Brewfile-extra'}"])
    # The desktop's Brave shortcut needs its official repository on a fresh host.
    if not shutil.which("brave-browser"):
        key = CACHE / "brave-browser-archive-keyring.gpg"
        source = CACHE / "brave-browser-release.sources"
        run(["curl", "-fL", "https://brave-browser-apt-release.s3.brave.com/brave-browser-archive-keyring.gpg", "-o", key])
        run(["curl", "-fL", "https://brave-browser-apt-release.s3.brave.com/brave-browser.sources", "-o", source])
        run(["sudo", "install", "-m", "644", key, "/usr/share/keyrings/brave-browser-archive-keyring.gpg"])
        run(["sudo", "install", "-m", "644", source, "/etc/apt/sources.list.d/brave-browser-release.sources"])
        run(["sudo", "apt-get", "update"])
        run(["sudo", "apt-get", "install", "-y", "brave-browser"])
    run(["flatpak", "remote-add", "--user", "--if-not-exists", "flathub", "https://flathub.org/repo/flathub.flatpakrepo"])
    installed = output(["flatpak", "list", "--app", "--columns=application"]).splitlines()
    missing = [app for app in lines("flatpaks.txt") if app not in installed]
    if missing:
        run(["flatpak", "install", "--user", "-y", "flathub", *missing])


def check():
    gaps = power.check() + zram.check() + responsive.check()
    if choices()["extras"]:
        gaps += agy.configuration(HOME) + codex.configuration(HOME) + hermes.configuration(HOME) + opencode.configuration(HOME)
    gaps += theme.check() + theme.bridge(check=True)
    for source, target in [*configured_links(), *firefox_links()]:
        gaps.extend("link: " + path for path in link(source, target, apply=False))
    for command in (["i3", "picom", "eww", "dunst", "dunstctl", "kitty", "tmux", "task", "zoxide",
                     "copyq", "tesseract", "xidlehook", "xidlehook-client", "xss-lock", "betterlockscreen", "boomer", "aw-qt", "recollq", "brave-browser", "sqlcipher", "fuser", "handy"]
                    + (["omniroute"] if choices()["extras"] else [])):
        if not shutil.which(command):
            gaps.append("command: " + command)
    gaps.extend("speech model: " + spec["name"] for spec in json.loads((ROOT / "assets.json").read_text())
                if spec["kind"] == "speech-model" and not tools.speech_model(HOME, spec["url"]).exists())
    for command, revision in [("picom", "v12.5"), ("dunst", "1.13"), ("eww", "fddb4a09")]:
        try:
            if revision not in output([command, "--version"]):
                gaps.append(f"version: {command} differs from recorded desktop build")
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        installed = output(["dpkg-query", "-W", "-f=${binary:Package}\t${db:Status-Status}\n"])
        names = {row.split("\t")[0].split(":")[0] for row in installed.splitlines() if row.endswith("\tinstalled")}
        desired_apt = lines("apt.txt") + (lines("apt-extra.txt") if choices()["extras"] else [])
        gaps.extend("apt: " + name for name in desired_apt if name not in names)
        installed_apps = output(["flatpak", "list", "--app", "--columns=application"]).splitlines()
        gaps.extend("flatpak: " + app for app in lines("flatpaks.txt") if app not in installed_apps)
    except (OSError, subprocess.SubprocessError):
        gaps.append("package inventory unavailable")
    try:
        formulas = json.loads(output(["brew", "info", "--json=v2", "--installed"]))["formulae"]
        installed = {name for formula in formulas
                     for name in [formula["name"], formula["full_name"], *formula.get("aliases", []), *formula.get("oldnames", [])]}
        desired = re.findall(r'^brew "([^"]+)"', (REPO / "Brewfile").read_text(), re.M)
        if choices()["extras"]:
            desired += re.findall(r'^brew "([^"]+)"', (ROOT / "Brewfile-extra").read_text(), re.M)
        gaps.extend("brew: " + name for name in desired if name not in installed)
    except (OSError, subprocess.SubprocessError):
        gaps.append("Homebrew inventory unavailable")
    if not list(firefox_links()):
        gaps.append("Firefox: create a default profile, then rerun setup.sh apply --configs-only")
    try:
        if "ComicShannsMono" not in output(["fc-match", "-f", "%{family}", "ComicShannsMono Nerd Font"]):
            gaps.append("font: ComicShannsMono Nerd Font")
    except (OSError, subprocess.SubprocessError):
        gaps.append("font inventory unavailable")
    try:
        if output(["systemctl", "--user", "is-enabled", "thomas-pdf-index.timer"]) != "enabled":
            gaps.append("service: PDF index timer not enabled")
    except (OSError, subprocess.SubprocessError):
        gaps.append("service: PDF index timer not enabled or user session unavailable")
    timer = HOME / ".config/systemd/user/thomas-theme-calendar.timer"
    if any(path.exists() or path.is_symlink() for path in
           [timer, timer.parent / "timers.target.wants" / timer.name]):
        gaps.append("service: obsolete theme calendar timer; rerun setup.sh apply --configs-only")
    if (timer.parent / "9router.service").is_symlink():
        gaps.append("service: obsolete 9router service; rerun setup.sh apply --configs-only")
    gaps.extend(login_tracking.check())
    data = json.loads((ROOT / "desktop/settings.json").read_text())
    for schema, values in theme.gsettings(theme.load()[0]).items():
        data["gsettings"].setdefault(schema, {}).update(values)
    try:
        schemas = output(["/usr/bin/gsettings", "list-schemas"]).splitlines()
        for schema, values in data["gsettings"].items():
            if schema in schemas:
                gaps.extend(f"setting: {schema} {key}" for key, value in values.items()
                            if output(["/usr/bin/gsettings", "get", schema, key]) != value)
        for channel, values in data["xfconf"].items():
            gaps.extend(f"setting: {channel} {key}" for key, value in values.items()
                        if output(["/usr/bin/xfconf-query", "-c", channel, "-p", key]) != value)
        if os.environ.get("DISPLAY"):
            for key, value in data["copyq"].items():
                actual = output(["copyq", "config", key])
                if not actual or actual != value:
                    gaps.append("CopyQ setting unavailable or different: " + key)
    except (OSError, subprocess.SubprocessError):
        gaps.append("desktop settings unavailable; check again inside the desktop session")
    for item in gaps:
        print("Pending:", item)
    print(f"{len(gaps)} setup differences. See README.md for manual browser/hardware steps.")
    return bool(gaps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", default="plan", choices=["plan", "apply", "link", "check", "capture"])
    parser.add_argument("--configs-only", action="store_true", help="skip packages, source builds and fonts")
    parser.add_argument("--nvim", action=argparse.BooleanOptionalAction, default=None,
                        help="load Neovim config and Python tools (prompt defaults to yes)")
    parser.add_argument("--extras", action=argparse.BooleanOptionalAction, default=None,
                        help="install development/AI/virtualization tools (prompt defaults to yes)")
    parser.add_argument("-y", "--yes", action="store_true", help="accept saved/default optional choices without prompting")
    parser.add_argument("--graphics", choices=["on-demand", "nvidia"],
                        help="explicitly select a PRIME profile during apply; activate at the next login")
    args = parser.parse_args()
    if args.graphics and args.command != "apply":
        parser.error("--graphics requires apply")
    if (args.nvim is not None or args.extras is not None or args.yes) and (args.command != "apply" or args.configs_only):
        parser.error("optional installation choices require full apply (without --configs-only)")
    if args.command == "plan":
        print("Target: Mint 22 / Ubuntu 24.04+, i3 on X11. Run as your normal user.")
        print("apply: APT + Brewfile + Flatpak apps, pinned desktop builds/fonts, links, desktop settings, user services.")
        print("apply --configs-only: links, desktop settings and services after a Git pull.")
        print("apply asks about Neovim config and development/AI tools; both default to yes.")
        print("Use --no-nvim / --no-extras to opt out, or --yes to accept saved/default choices.")
        print("link: only files/symlinks, no installations or session changes. Conflicts are backed up.")
        print("check: read-only differences. capture: refresh only allowlisted desktop settings.")
        print("No desktop restart. Browser sign-in/theme installation and hardware drivers remain manual.")
        return 0
    if args.command == "check":
        return check()
    if os.geteuid() == 0:
        raise RuntimeError("Run setup as your normal desktop user; it invokes sudo only for system packages.")
    if args.command == "capture":
        settings(capture=True)
        print("Captured allowlisted desktop preferences. Review git diff before committing.")
        return 0
    if not args.configs_only and args.command == "apply":
        selected = select_choices(args)
        CACHE.mkdir(parents=True, exist_ok=True)
        # Make freshly installed tools available to build steps without sourcing interactive bashrc.
        os.environ["PATH"] = f"{HOME}/.local/bin:{HOME}/.cargo/bin:/home/linuxbrew/.linuxbrew/bin:" + os.environ["PATH"]
        packages(selected["extras"])
        if selected["nvim"]:
            python = HOME / ".virtualenvs/neovim/bin/python"
            if not python.exists():
                run(["/usr/bin/python3", "-m", "venv", python.parents[1]])
            run([python, "-m", "pip", "install", "-r", ROOT / "neovim-requirements.txt"])
        if selected["extras"]:
            run(["npm", "install", "-g", *lines("npm-extra.txt")])
            tools.clone("ralph-afk", RALPH)
            run(["cargo", "install", "--locked", "code-minimap", "--version", "0.6.8"])
            run(["sudo", "systemctl", "enable", "--now", "libvirtd"])
            run(["sudo", "usermod", "-aG", "libvirt", pwd.getpwuid(os.getuid()).pw_name])
        tools.install(HOME, CACHE, link, nvim=selected["nvim"])
        tools.assets(HOME, CACHE)
        if selected["extras"]:
            hermes.install(HOME, CACHE, run)
        theme.atomic(STATE / "choices.json", (json.dumps(selected, indent=2) + "\n").encode())
    refresh_theme = bool(theme.check() + theme.bridge(check=True)) or theme.needs_activation()
    if args.command == "apply":
        theme.assets(theme.load()[0])
    apply_links()
    if args.command == "apply":
        login_tracking.install(run)
        if choices()["extras"] and not args.configs_only:
            agy.install(HOME, CACHE, run)
            codex.install(HOME, run)
            claude.install(HOME, CACHE, run)
        power.install(run)
        zram.install(run)
        responsive.install(run)
        if args.graphics:
            graphics.configure(args.graphics, run)
        settings()
        services()
        if refresh_theme:
            theme.reload_desktop(theme.load()[0])
    print("Setup applied. See README.md for activation and manual steps; desktop was not restarted.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Setup failed: {error}", file=sys.stderr)
        sys.exit(1)
