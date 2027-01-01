"""Read local patch metadata and compare two matched sustained runs."""
import json
import math
import re


def patch_name(prefs):
    try:
        trivia = (prefs.parent.parent / ".patch/patch_trivia.txt").read_text(errors="replace")
    except OSError:
        return None
    names = re.findall(r"^Trivia[ \t]+PatchName[ \t]+(ST\.[\w.]+)\s*$", trivia, re.M)
    return names[0] if len(names) == 1 else None


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("Invalid measurement")
    return value


def window(rows, start, stop):
    cpu = memory = 0
    pressure = {}
    for row, following in zip(rows, rows[1:]):
        seconds = min(stop, following["elapsed_s"]) - max(start, row["elapsed_s"])
        if seconds <= 0:
            continue
        cpu += seconds * number(row.get("cpu_percent"))
        memory += seconds * number(row.get("rss_KiB"))
        state = row.get("thermal") or "unavailable"
        pressure[state] = pressure.get(state, 0) + seconds
    return dict(cpu_percent=round(cpu/(stop-start), 2),
                rss_MiB=round(memory/(stop-start)/1024, 2),
                thermal_seconds={key: round(t, 2) for key, t in pressure.items()})


def read_run(path):
    with path.open() as f:
        records = [json.loads(line) for line in f]
    if len(records) < 3 or not all(isinstance(row, dict) for row in records):
        raise ValueError("Invalid benchmark file")
    header, *rows, footer = records
    duration = number(header.get("seconds"))
    interval = number(header.get("interval"))
    if (footer.get("completed") is not True or footer.get("samples") != len(rows)
            or duration < 600 or number(footer.get("duration_s")) < duration):
        raise ValueError("Need a complete run of at least ten minutes")
    times = [number(row.get("elapsed_s")) for row in rows] + [duration]
    if times[0] > 1 or any(not 0 < b-a <= 2*interval for a, b in zip(times, times[1:])):
        raise ValueError("Missing or irregular sample coverage")
    rows[0]["elapsed_s"] = 0
    rows.append(dict(elapsed_s=duration))
    return header, dict(overall=window(rows, 0, duration), first_5m=window(rows, 0, 300),
                        last_5m=window(rows, duration-300, duration))


def compare(first, second):
    a, baseline = read_run(first)
    b, candidate = read_run(second)
    for field in ("seconds", "interval", "scenario", "power_source", "patch",
                  "crossover", "configured"):
        if a.get(field) != b.get(field):
            raise ValueError(f"Different {field}")
    for key in ("chip", "memory", "macOS", "arch", "model"):
        if a.get("hardware", {}).get(key) != b.get("hardware", {}).get(key):
            raise ValueError(f"Different {key}")
    left, right = a.get("graphics"), b.get("graphics")
    if not isinstance(left, dict) or not isinstance(right, dict):
        raise ValueError("Missing graphics metadata")
    changes = {key: [left.get(key), right.get(key)] for key in sorted(left.keys() | right.keys())
               if left.get(key) != right.get(key)}
    return dict(seconds=a["seconds"], patch=a.get("patch"), graphics_changes=changes,
                baseline=baseline, candidate=candidate)
