#!/usr/bin/env python3
"""Read GPU usage for the desktop column without waking a sleeping GPU."""

import math
from pathlib import Path
import subprocess


PCI = Path('/sys/bus/pci/devices')


def read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ''


def gpu():
    # shortcut: Show the first NVIDIA adapter; add per-device meters for a multi-GPU host.
    for device in sorted(PCI.glob('*')):
        if read(device / 'vendor') != '0x10de' or not read(device / 'class').startswith('0x03'):
            continue
        state = read(device / 'power/runtime_status')
        if state in ('suspended', 'suspending'):
            return 'sleep'
        if state not in ('active', 'unsupported'):
            return None
        try:
            result = subprocess.run(
                ['nvidia-smi', '--id=' + device.name,
                 '--query-gpu=utilization.gpu', '--format=csv,noheader,nounits'],
                capture_output=True, text=True, check=True, timeout=2,
            )
            usage = float(result.stdout)
            return usage if math.isfinite(usage) and 0 <= usage <= 100 else None
        except (OSError, ValueError, subprocess.SubprocessError):
            return None
    return None


def main():
    usage = gpu()
    print('${lua telemetry ' + ('-' if usage is None else str(usage)) + '}')


if __name__ == '__main__':
    main()
