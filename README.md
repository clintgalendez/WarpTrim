# WarpTrim

Measure and tune **Star Trek Online on Apple Silicon Macs running CrossOver**. The goal is clearer visuals and steady frame delivery after a long session on a fanless MacBook Air.

**Experimental CLI.** Discovery and read-only previews have been exercised on macOS with CrossOver 26.3 and a Steam installation. Writes and restores have been tested on synthetic files. Game acceptance, M2 behavior, power savings and visual improvements remain unverified.

## Get started

Use macOS, Git and Python 3.9 or newer. No package installation, admin access or additional Python libraries are needed. If macOS offers to install the Command Line Tools when you run Git, finish that installation first. Run STO once and quit normally so it saves preferences.

```sh
git clone https://github.com/clintgalendez/WarpTrim.git
cd WarpTrim
python3 -m warptrim inspect
python3 -m warptrim profiles
python3 -m warptrim apply balanced --dry-run
```

Check the target path and the old and new values in each pair. A null value means unavailable. The scanner checks standard bottle locations and common Steam and standalone paths. For multiple installs or custom locations, put overrides before the command.

```sh
python3 -m warptrim --bottle "Steam" inspect
python3 -m warptrim --prefs "/path/to/Live/Localdata/Gameprefs.Pref" apply balanced
```

Use `--root` for an alternate Bottles directory and `--app` for a CrossOver app bundle. Inspect output contains local paths. Keep it private.

## Compare profiles

All presets are experimental overlays. Each changes only the indicated fields. **A preset can raise a lower cap or lower existing quality.** Always preview first. Return to the baseline between experiments to avoid carrying over changes.

| Profile | Active / inactive FPS | Other edits | Question |
|---|---|---|---|
| efficiency | 30 / 5 | None | Is reduced motion smoothness worth the potential power savings? |
| balanced | 60 / 5 | Texanisotropy 4 | Do oblique surfaces look clearer at similar cost? |
| quality | 60 / 5 | Texanisotropy 8, Worlddetaillevel 0.5 | Is added scene detail sustainable from minimum settings? |
| performance | 60 / 5 | Texanisotropy 1, Worlddetaillevel 0.25 | Does reduced detail help frame-time tails? |
| custom | As specified | Allowlisted fields only | Can a single change explain a difference? |
| vanilla | Original | Entire earliest backup | Return to the pre-edit state |

The keys were observed in live preferences. Candidate numeric values need client round-trip checks. `profiles` lists the tool's restricted choices. For a single-variable experiment, save `{"Texanisotropy": 4}` as `custom.json` and run `python3 -m warptrim apply custom --file custom.json`.

## Back up, apply and recover

Close the game and launcher. Check for other writers such as cloud sync. Process detection is best effort. **Only `--write` commits an edit.** No-op changes produce no backup.

```sh
python3 -m warptrim apply balanced --write
python3 -m warptrim backups
python3 -m warptrim apply vanilla
python3 -m warptrim apply vanilla --write
```

Before each edit, including restores, WarpTrim saves and verifies a private snapshot under `~/Library/Application Support/WarpTrim/Backups`, grouped by resolved file path. It replaces the target atomically and preserves Unix permission bits. Extended metadata may change. Missing requested fields and ambiguous entries stop the edit.

**Restores replace the entire file**, including unrelated preferences saved since that snapshot. The preview lists only recognized graphics differences. Vanilla means the oldest retained backup for this path, not factory defaults. To recover a specific version, use `python3 -m warptrim restore BACKUP_ID`, then repeat with `--write`. If the file is missing or unreadable, close STO, preserve any damaged copy separately and copy the chosen .bak from the backups directory to the original location as Gameprefs.Pref. Keep backups private.

To uninstall, restore first if desired, then move the checkout to Trash. No background service is installed. Backups remain until removed separately.

## Measure before changing settings

With STO running, use a new filename for each trial.

```sh
python3 -m warptrim bench baseline.jsonl --scenario "social hub, fixed camera" --seconds 2700
python3 -m warptrim frames intervals-ms.txt
```

The first command samples GameClient CPU, resident memory and system thermal pressure every ten seconds. The second independently analyzes supplied frame intervals, one positive number in milliseconds per line. CPU can exceed 100% across cores. GPU use, watts and automatic frame capture are unavailable. See the [benchmark protocol](docs/benchmark.md) and [research notes](docs/research.md).

## Contribute

Run `python3 -m unittest discover -v` from this directory. See [contributing](CONTRIBUTING.md) and the [first study milestone](https://github.com/clintgalendez/WarpTrim/milestone/1).

[MIT licensed](LICENSE). Unofficial and independent of Star Trek Online, its publishers, Apple and CodeWeavers. No proprietary assets or compatibility components are included.
