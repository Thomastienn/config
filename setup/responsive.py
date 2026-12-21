"""Keep the desktop usable when apps exhaust CPU or memory."""

from pathlib import Path

from power import install_files, matches

ROOT = Path(__file__).resolve().parent / 'responsive'
SYSTEM = Path('/etc/systemd/system')
FILES = [(ROOT / source, SYSTEM / unit / '50-thomas-responsive.conf', 0o644) for source, unit in [
    ('session.conf', 'session-.scope.d'),
    ('user-slice.conf', 'user-.slice.d'),
    ('user-slice.conf', 'user.slice.d'),
    ('system-slice.conf', 'system.slice.d'),
    ('lightdm.conf', 'lightdm.service.d'),
    ('earlyoom.conf', 'earlyoom.service.d'),
]]


def check():
    gaps = [f'responsive: {target}' for source, target, mode in FILES if not matches(source, target, mode)]
    if not Path('/usr/bin/earlyoom').is_file():
        gaps.append('responsive: earlyoom not installed')
    return gaps


def install(run):
    install_files(FILES, run)
    run(['sudo', 'systemctl', 'daemon-reload'])  # Also applies the limits to the running session.
    if Path('/usr/bin/earlyoom').is_file():
        run(['sudo', 'systemctl', 'restart', 'earlyoom.service'])
    else:
        print('Pending: install desktop dependencies with setup.sh apply for earlyoom.')
