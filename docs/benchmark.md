# Sustained performance protocol

1. Record chip, memory, OS, CrossOver version, STO build, configured backend and sync, display refresh, resolution, render scale, power source and mode, ambient temperature, starting thermal state, map, camera and estimated crowd size. Use a short anonymous scenario string. Verify the actual options in game. Disk settings can lag the running client.
2. Capture the untouched baseline first. Capture minimum settings separately if different. Let the Mac cool to comparable conditions before each trial. Keep background apps, charger, display and sampling interval constant. Warm up for five minutes. Compare cold first traversal separately from repeated traversal. Leave caches intact.
3. Start with a static social hub. Repeat matched manual routes in space combat, ground combat and an effects-heavy location. Test idle foreground and background separately. Use a repeated encounter when possible. Record deaths, loads, network disruptions and population changes.
4. Run the README command for 30–60 minutes per sustained trial. Use --pid with the GameClient.exe process ID if multiple clients appear. Pair the PID with the correct --prefs path. A missing completed footer indicates a partial run. Repeat each pair at least three times, alternating order.
5. Restore the reference configuration between trials. Change one field at a time, then compare complete profiles. Check after a normal quit and relaunch for rewritten values. Compare translation backends separately using supported CrossOver controls in a test bottle. Return settings to their original state.
6. Compare first and last five minutes of CPU, RSS and time in each thermal state. Weight irregular samples by elapsed time. The ps CPU estimate covers one process and omits Wine helpers. RSS does not measure total unified memory pressure. Free pages exclude reclaimable memory. Thermal state is system-wide and cannot prove throttling. Sampling adds overhead, so check an unsampled control.
7. Where a validated external capture exists, export consecutive presentation intervals in milliseconds for the same window. Use frames to compute FPS from total elapsed frame time and nearest-rank p50/p95/p99 intervals. Keep loading screens labeled. Never infer percentiles from sampled FPS. Record missing data as unavailable. Include power and GPU measurements only with source, scope and units.
8. Report trial medians and ranges, visual artifacts and reversions alongside the results. For 60 FPS the nominal budget is 16.67 ms. Prefer repeatable late-session improvements over peak FPS. A 30 FPS trial tests a separate tradeoff.

Review JSONL before sharing. It includes free-form scenario text, process ID, timestamps, hardware and selected configuration. Never post full profiles from the game, logs with account details or bottle dumps.

## Verify the filtering control before a comparison

Record the patch and current graphics values from `inspect`. In the client, note the exact label and value, change only filtering, apply and quit normally. Repeat `inspect` and compare the saved value with the UI. Relaunch and check the same control. Record any clamping or other changes. Restore the original value and confirm it persists before recording the baseline. Repeat separately for frame caps and world detail. An unchanged file alone cannot confirm a setting was used.

## Compare two captures

Use the same scenario text for both commands. Identify profiles through the file names. For example, after two matched sessions run:

```sh
python3 -m warptrim compare baseline.jsonl balanced.jsonl
```

The comparison checks recorded hardware, patch name, software, configured bottle settings, starting power source, scenario, duration and sample interval for differences. Two missing values can match. Check the output for the intended graphics change and verify the actual UI separately. Starting power does not establish power continuity.

Each observation represents the time until the next sample, with the first covering startup delay up to one second. The report gives time-weighted CPU and RSS means and approximate seconds per thermal state for the whole run and the first and last five minutes. Runs shorter than ten minutes, incomplete captures and gaps greater than twice the interval are rejected. A single matched pair is exploratory. The comparison cannot establish frame pacing or energy use.
