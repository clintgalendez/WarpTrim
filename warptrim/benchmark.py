"""Low-frequency process sampling independent of frame interval analysis."""
import json
import math
import statistics
import time
from datetime import datetime, timezone

from . import detect


def thermal():
    value = detect.command("/usr/bin/osascript", "-l", "JavaScript", "-e",
                           'ObjC.import("Foundation"); $.NSProcessInfo.processInfo.thermalState')
    return {"0": "nominal", "1": "fair", "2": "serious", "3": "critical"}.get(value)


def frames(path):
    times = sorted(float(line) for line in path.read_text().splitlines())
    if not times or any(not math.isfinite(t) or t <= 0 for t in times):
        raise ValueError("Expected positive finite frame intervals in milliseconds")
    return dict(count=len(times), average_fps=1000/statistics.mean(times),
                **{f"p{p}_ms": times[math.ceil(p*len(times)/100)-1] for p in (50, 95, 99)})


def record(args, context):
    if args.seconds < 1 or args.interval < 2:
        raise ValueError("Use positive duration and interval >= 2 seconds")
    processes = detect.processes()
    pid = args.pid
    if pid is None and len(processes) == 1:
        pid = next(iter(processes))
    if pid not in processes:
        raise ValueError("Start STO and select one visible GameClient.exe with --pid")
    power = detect.command("pmset", "-g", "batt")
    header = dict(context, scenario=args.scenario, seconds=args.seconds, interval=args.interval,
                  start=datetime.now(timezone.utc).isoformat(), pid=pid,
                  power_source=power.splitlines()[0] if power else None,
                  fps=None, frame_ms=None, gpu_percent=None, watts=None)
    with args.output.open("x") as out:
        def emit(row):
            print(json.dumps(row, allow_nan=False), file=out, flush=True)

        emit(header)
        start = time.monotonic()
        count = 0
        while time.monotonic() - start < args.seconds:
            active = detect.processes()
            if pid not in active:
                raise ValueError("Game exited. Partial samples retained.")
            cpu, rss = active[pid]
            emit(dict(elapsed_s=round(time.monotonic()-start, 3), cpu_percent=cpu,
                      rss_KiB=rss, thermal=thermal()))
            count += 1
            deadline = start + min(count*args.interval, args.seconds)
            time.sleep(max(0, deadline-time.monotonic()))
        emit(dict(completed=True, samples=count, duration_s=time.monotonic()-start))
    return dict(samples=count, file=str(args.output))
