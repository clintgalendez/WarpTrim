"""Small overlays on existing STO preferences. Preserve all other bytes."""
import fcntl
import hashlib
import os
import platform
import re
import stat
import tempfile
import time
from pathlib import Path

from . import detect

LIMITS = {"Maxfps": (30, 60), "Maxinactivefps": (5,),
          "Texanisotropy": (1, 2, 4, 8, 16), "Worlddetaillevel": (0.25, 0.5, 1)}
CAP = {"Maxfps": 60, "Maxinactivefps": 5}
PROFILES = {
    "efficiency": dict(CAP, Maxfps=30),
    "balanced": dict(CAP, Texanisotropy=4),
    "quality": dict(CAP, Texanisotropy=8, Worlddetaillevel=0.5),
    "performance": dict(CAP, Texanisotropy=1, Worlddetaillevel=0.25),
}
OBSERVED = (*LIMITS, "Devicetype", "Usevsync2", "Frameratestabilizer2",
            "Fullscreenwidth", "Fullscreenheight", "Windowedwidth", "Windowedheight",
            "Dynamiclights", "Screenspacereflections", "Antialiasingmode")
STORE = Path.home() / "Library/Application Support/WarpTrim/Backups"


def entries(data):
    found = {}
    for key in OBSERVED:
        matches = list(re.finditer(
            rb"(?m)^[ \t]*Prefentry[ \t]+GfxSettings\." + key.encode() +
            rb"(?=[ \t\r\n]|$)([^\r\n]*)", data, re.I))
        if not matches:
            continue
        value = matches[0][1].strip()
        if len(matches) != 1 or not re.fullmatch(rb"[\w.+-]+", value):
            raise ValueError(f"Ambiguous or malformed {key}")
        if key in LIMITS and not re.fullmatch(rb"\d+(?:\.\d+)?", value):
            raise ValueError(f"Invalid number for {key}")
        start = matches[0].start(1) + matches[0][1].index(value)
        found[key] = (value.decode(), start, start + len(value))
    if not found:
        raise ValueError("No recognized STO graphics settings")
    return found


def values(data):
    return {key: item[0] for key, item in entries(data).items()}


def overlay(data, options):
    found = entries(data)
    if not isinstance(options, dict) or not options:
        raise ValueError("Expected a nonempty JSON object")
    edits = []
    for key, value in options.items():
        if type(value) not in (float, int) or value not in LIMITS.get(key, ()):
            raise ValueError(f"Unsupported setting or value for {key}")
        if key not in found:
            raise ValueError(f"Missing {key}. Set it in the game first.")
        old, start, end = found[key]
        if float(old) != value:
            edits.append((start, end, str(value).encode()))
    for start, end, new in sorted(edits, reverse=True):
        data = data[:start] + new + data[end:]
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def archive(path):
    return STORE / digest(os.fsencode(path.resolve()))


def history(folder):
    return sorted(p.name for p in folder.glob("*.bak")
                  if re.fullmatch(r"\d{19}-[a-f0-9]{64}\.bak", p.name))


def snapshot(folder, name):
    names = history(folder)
    if not names:
        raise ValueError("No backups for this path")
    if name == "vanilla":
        name = names[0]
    if name not in names:
        raise ValueError("Unknown backup ID")
    source = folder / name
    if source.is_symlink():
        raise ValueError("Linked backup")
    data = source.read_bytes()
    if digest(data) != name[20:-4]:
        raise ValueError("Backup checksum mismatch")
    return data


def save(folder, data):
    target = folder / f"{time.time_ns()}-{digest(data)}.bak"
    with tempfile.NamedTemporaryFile(dir=folder) as f:
        os.fchmod(f.fileno(), 0o600)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
        os.link(f.name, target)
    if snapshot(folder, target.name) != data:
        raise ValueError("Backup verification failed")
    return target.name


def change(path, options=None, restore=None, write=False):
    if path.is_symlink() or path.name.lower() != "gameprefs.pref":
        raise ValueError("Expected a regular Gameprefs.Pref")
    path = path.resolve(strict=True)
    meta = path.stat()
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1 or meta.st_uid != os.getuid():
        raise ValueError("Expected a single, user-owned regular file")
    data = path.read_bytes()
    folder = archive(path)
    new = snapshot(folder, restore) if restore else overlay(data, options)
    before, after = values(data), values(new)
    report = dict(action="preview", full_file_restore=bool(restore), changed=data != new,
                  graphics={k: [before.get(k), after.get(k)] for k in OBSERVED
                            if before.get(k) != after.get(k)})
    if not write or new == data:
        return report
    if platform.system() != "Darwin" or detect.processes():
        raise ValueError("Use macOS and quit all GameClient.exe processes first")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.is_symlink() or folder.stat().st_mode & 0o077:
        raise ValueError("Backup directory must be private")
    with (folder / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        backup = save(folder, data)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            temp = Path(tmp.name)
            try:
                tmp.write(new)
                tmp.flush()
                os.fchmod(tmp.fileno(), stat.S_IMODE(meta.st_mode))
                os.fsync(tmp.fileno())
                if not os.path.samestat(path.lstat(), meta) or path.read_bytes() != data:
                    raise ValueError("Preferences changed during edit")
                os.replace(temp, path)
            finally:
                temp.unlink(missing_ok=True)
    return dict(report, action="written", backup=backup)
