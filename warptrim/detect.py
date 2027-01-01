"""Read only selected fields. Never dump the bottle or preferences."""
import os
import platform
import plistlib
import re
import subprocess
from pathlib import Path

HOME = Path.home()
ROOT = HOME / "Library/Application Support/CrossOver/Bottles"


def command(*args):
    try:
        return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL,
                                       timeout=5).strip()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def hardware():
    info = command("system_profiler", "SPHardwareDataType") or ""

    def field(key):
        match = re.search(r"^\s*" + key + r": (.+)", info, re.M)
        return match[1] if match else None

    chip = command("sysctl", "-n", "machdep.cpu.brand_string") or field("Chip")
    vm = command("vm_stat") or ""
    page = re.search(r"page size of (\d+)", vm)
    free = re.search(r"Pages free:\s+(\d+)", vm)
    return dict(macOS=platform.mac_ver()[0] or None, arch=platform.machine(),
                model=field("Model Name"), chip=chip, memory=field("Memory"),
                free_pages_MiB=int(page[1])*int(free[1])//1048576 if page and free else None)


def crossover(app=None):
    for path in ([app] if app else [Path("/Applications/CrossOver.app"),
                                    HOME / "Applications/CrossOver.app"]):
        if path.is_dir():
            try:
                with (path / "Contents/Info.plist").open("rb") as f:
                    version = plistlib.load(f).get("CFBundleShortVersionString")
            except (OSError, plistlib.InvalidFileException):
                version = None
            return dict(app=str(path), version=version)
    return None


def bottle_settings(path):
    try:
        raw = (path / "cxbottle.conf").read_text(errors="replace")
    except OSError:
        return {}
    return dict(re.findall(
        r'^\s*"(CX_GRAPHICS_BACKEND|WINEMSYNC|WINEESYNC|D3DM_ENABLE_METALFX)"'
        r'\s*=\s*"([\w.-]+)"', raw, re.M))


def discover(root, selected=None):
    bottles, targets = [], set()
    for bottle in sorted(root.iterdir()) if root.is_dir() else []:
        drive = bottle / "drive_c"
        if not drive.is_dir() or (selected and selected != bottle.name):
            continue
        games = []
        # Follow a linked Steam installation, without walking arbitrary drive links.
        for folder in (drive, drive / "Program Files", drive / "Program Files (x86)"):
            for base in (folder, folder / "Steam/steamapps/common", folder / "Perfect World Entertainment",
                         folder / "Cryptic Studios", folder / "Arc"):
                sto = base / "Star Trek Online"
                for live in (sto / "Live", sto / "Star Trek Online/Live"):
                    if live.is_dir():
                        prefs = live / "Localdata/Gameprefs.Pref"
                        games.append(dict(live=str(live.resolve()),
                                          client=(live / "x64/GameClient.exe").is_file(),
                                          prefs=str(prefs) if prefs.is_file() else None))
                        if prefs.is_file():
                            targets.add(prefs)
        bottles.append(dict(name=bottle.name, configured=bottle_settings(bottle), games=games))
    return bottles, targets


def processes():
    raw = command("ps", "-ww", "-axo", "pid=,%cpu=,rss=,command=")
    if not raw:
        raise ValueError("Cannot check processes. Run from a normal macOS Terminal.")
    games = {}
    for line in raw.splitlines():
        fields = line.split(None, 3)
        if len(fields) == 4 and re.search(r'(?i)(?:^|[\\/\s"])GameClient\.exe(?:[\s"]|$)', fields[3]):
            games[int(fields[0])] = (float(fields[1]), int(fields[2]))
    return games
