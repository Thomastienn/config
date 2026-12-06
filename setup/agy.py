"""Install Antigravity CLI, skills, plugins, MCP servers, and merge portable settings."""

import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import claude
from codex import merge
import tools


ROOT = Path(__file__).resolve().parent.parent / "agy"


def _write_json_atomic(path, data, mode=0o600, backup=None):
    text = json.dumps(data, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.stem}-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(text)
        os.chmod(temporary, mode)
        if backup is not None and (path.exists() or path.is_symlink()):
            backup(path)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def configuration(home, backup=None):
    """Merge portable CLI settings into ~/.gemini/antigravity-cli/settings.json."""
    path = home / ".gemini/antigravity-cli/settings.json"
    if path.exists():
        current = json.loads(path.read_text())
        if not isinstance(current, dict):
            raise ValueError("Antigravity settings.json must be an object; kept local config")
    else:
        current = {}
    defaults = json.loads((ROOT / "settings.json").read_text())
    desired = merge(copy.deepcopy(current), defaults)
    if current == desired and (not path.exists() or path.stat().st_mode & 0o777 == 0o600):
        return []
    if backup is not None:
        _write_json_atomic(path, desired, mode=0o600, backup=backup)
        print("Applied portable Antigravity CLI preferences; local model and workspace trust preserved.")
    return ["Antigravity: portable preferences or permissions differ"]


def _has_skill(home, name):
    return any((home / root / name / "SKILL.md").is_file()
               for root in (".gemini/config/skills", ".gemini/antigravity-cli/skills", ".gemini/skills"))


def _sync_skill_fallback(home, name):
    """Copy a skill installed into ~/.gemini/antigravity or ~/.agents into ~/.gemini/config/skills."""
    for candidate in (home / ".gemini/antigravity/skills" / name, home / ".agents/skills" / name):
        if (candidate / "SKILL.md").is_file():
            target = home / ".gemini/config/skills" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(candidate, target, dirs_exist_ok=True)
            return True
    return False


def _ensure_skill(home, source, name, run):
    if _has_skill(home, name):
        return
    run(["skills", "add", source, "--global", "--agent", "antigravity", "--copy", "--yes",
         "--full-depth", "--skill", name])
    if _has_skill(home, name) or _sync_skill_fallback(home, name):
        return
    raise RuntimeError(f"Antigravity skill was not installed: {name}")


def _configure_mcp(home, cache, spec, claude_spec, run):
    """Register blender and computer-use-linux in ~/.gemini/config/mcp_config.json."""
    path = home / ".gemini/config/mcp_config.json"
    if path.exists() and path.read_text().strip():
        data = json.loads(path.read_text())
        if not isinstance(data, dict):
            raise ValueError("Antigravity mcp_config.json must be an object; kept local config")
    else:
        data = {}
    servers = copy.deepcopy(data.get("mcpServers", {}))

    blender_spec = claude_spec["mcp"]["blender"]
    blender = claude.ensure_blender_addon(home, cache, blender_spec, run)
    servers["blender"] = {
        "command": "uvx",
        "args": ["--from", f"git+{blender_spec['url']}@{blender_spec['rev']}#subdirectory=mcp", "blender-mcp"],
        "env": {"BLENDER_PATH": str(blender)},
    }

    # The converted plugin carries only the skill; its MCP server is registered here.
    cul_spec = spec["plugins"]["computer-use-linux"]
    cul_source = tools.checkout("computer-use-linux", cul_spec, home / ".local/share/thomas-config")
    servers["computer-use-linux"] = {
        "command": str(cul_source / cul_spec["path"] / "bin/computer-use-linux"),
        "args": ["mcp"],
    }

    updated = {**data, "mcpServers": servers}
    if updated != data:
        _write_json_atomic(path, updated, mode=0o600)


def install(home, cache, run):
    sources = json.loads((ROOT.parent / "setup/sources.json").read_text())
    spec = sources["antigravity"]
    command = shutil.which("agy") or str(home / ".local/bin/agy")
    if not Path(command).is_file():
        cache.mkdir(parents=True, exist_ok=True)
        installer = cache / "agy-install.sh"
        run(["curl", "-fsSL", "--retry", "2", spec["installer_url"], "-o", installer])
        run(["bash", installer])
        if not Path(command).is_file():
            raise RuntimeError("Antigravity CLI installation did not publish ~/.local/bin/agy")

    for name, source in spec["skills"].items():
        _ensure_skill(home, source, name, run)

    installed_plugins = json.loads(
        subprocess.check_output([command, "plugin", "list", "--json"], text=True, timeout=60))
    installed_names = {item.get("name") for item in installed_plugins if isinstance(item, dict)}
    for name, plugin_spec in spec["plugins"].items():
        if name not in installed_names and not (home / ".gemini/config/plugins" / name).is_dir():
            source = tools.checkout(name, plugin_spec, home / ".local/share/thomas-config")
            # agy converts Claude Code plugins (commands become skills) on install.
            run([command, "plugin", "install", str(source / plugin_spec.get("path", ""))])

    _configure_mcp(home, cache, spec, sources["claude-code"], run)
