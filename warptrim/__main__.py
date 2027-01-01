import argparse
import json
from pathlib import Path

from . import benchmark, detect, settings, study


def unique(pairs):
    result = {}
    for key, val in pairs:
        if key in result:
            raise ValueError(f"Duplicate field {key}")
        result[key] = val
    return result


def run(args):
    if args.command == "compare":
        return study.compare(args.first, args.second)
    if args.command == "frames":
        return benchmark.frames(args.file)
    if args.command == "profiles":
        return dict(experimental=settings.PROFILES, custom=settings.LIMITS,
                    vanilla="Full restore of earliest backup")
    bottles, targets = detect.discover(args.root, args.bottle)
    path = args.prefs or (next(iter(targets)) if len(targets) == 1 else None)
    if args.command == "inspect":
        return dict(hardware=detect.hardware(), crossover=detect.crossover(args.app),
                    bottles=bottles, target=str(path) if path else None,
                    settings=settings.values(path.read_bytes()) if path else None,
                    patch=study.patch_name(path) if path else None, thermal=benchmark.thermal())
    if not path:
        raise ValueError("Need exactly one target. Use --bottle or --prefs before the command.")
    if args.command == "backups":
        folder = settings.archive(path)
        return dict(directory=str(folder), ids=settings.history(folder))
    if args.command == "bench":
        config = next((b["configured"] for b in bottles if any(
            g["prefs"] and Path(g["prefs"]).resolve() == path.resolve() for g in b["games"])), {})
        return benchmark.record(args, dict(hardware=detect.hardware(),
                                crossover=(detect.crossover(args.app) or {}).get("version"),
                                configured=config, patch=study.patch_name(path),
                                graphics=settings.values(path.read_bytes())))
    if args.command == "restore":
        return settings.change(path, restore=args.id, write=args.write)
    if args.profile == "custom":
        if not args.file:
            raise ValueError("Supply --file with a JSON object")
        options = json.loads(args.file.read_text(), object_pairs_hook=unique)
    elif args.file:
        raise ValueError("--file requires the custom profile")
    elif args.profile == "vanilla":
        return settings.change(path, restore="vanilla", write=args.write)
    else:
        options = settings.PROFILES[args.profile]
    return settings.change(path, options=options, write=args.write)


def main():
    parser = argparse.ArgumentParser(description="WarpTrim • experimental STO profiles")
    parser.add_argument("--root", type=Path, default=detect.ROOT, help="CrossOver Bottles folder")
    parser.add_argument("--app", type=Path, help="CrossOver.app bundle")
    parser.add_argument("--bottle")
    parser.add_argument("--prefs", type=Path)
    subs = parser.add_subparsers(dest="command", required=True)
    for name in ("inspect", "profiles", "backups"):
        subs.add_parser(name)
    apply = subs.add_parser("apply")
    apply.add_argument("profile", choices=[*settings.PROFILES, "custom", "vanilla"])
    apply.add_argument("--file", type=Path)
    restore = subs.add_parser("restore")
    restore.add_argument("id", help="Backup ID or vanilla (full file)")
    for sub in (apply, restore):
        mode = sub.add_mutually_exclusive_group()
        mode.add_argument("--write", action="store_true", help="Back up and commit changes")
        mode.add_argument("--dry-run", action="store_true", help="Preview only (default)")
    bench = subs.add_parser("bench")
    bench.add_argument("output", type=Path)
    bench.add_argument("--scenario", required=True)
    bench.add_argument("--pid", type=int)
    bench.add_argument("--seconds", type=int, default=60)
    bench.add_argument("--interval", type=int, default=10)
    comparison = subs.add_parser("compare")
    comparison.add_argument("first", type=Path)
    comparison.add_argument("second", type=Path)
    subs.add_parser("frames").add_argument("file", type=Path)
    try:
        print(json.dumps(run(parser.parse_args()), indent=2, allow_nan=False))
    except (OSError, RuntimeError, ValueError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
