# Stop-signal QA for Katie and Puja

Run this after the files finish syncing. Use the lab's restricted Windows checkout. Jacob can help with an unexpected result. This is a blinded data check, never permission to administer stimulation. No key, protocol generation, executable, Git command, R or December audit is needed.

## 1. Update and open the right folder

1. In GitHub Desktop select **DVS-Lab/tacs3-bluesky**. If it is missing, use **File → Clone repository**, choose this repository and a short path in approved storage. Keep local work intact. Ask Jacob about any conflicts.
2. Select **Current branch → codex/december-scientific-audit**. Click **Fetch origin**, then **Pull origin** if offered. No merge is needed. See [Desktop sync](https://docs.github.com/en/desktop/working-with-your-remote-repository-on-github-or-github-enterprise/syncing-your-branch-in-github-desktop).
3. Press **Ctrl+Shift+F** to show the repository in Explorer ([Windows shortcuts](https://docs.github.com/en/desktop/overview/github-desktop-keyboard-shortcuts?platform=windows)). Click the address bar, type **powershell** and press Enter. You should see the repository name at the end of the path. Run `Test-Path .\analysis\lab_qa\run.py`. If it prints False, check the branch and folder before continuing.

## 2. First use on this computer

Use 64-bit Python 3.11 with the Windows launcher. If the first command fails, have the lab install Python 3.11 and its launcher or point directly to that interpreter for the first two commands. Run one line at a time. This environment needs no activation.

```powershell
py -3.11 --version
py -3.11 -m venv .venv-qa
.\.venv-qa\Scripts\python.exe -m pip install -r .\analysis\lab_qa\requirements.txt
.\.venv-qa\Scripts\python.exe -m pytest -q .\analysis\lab_qa\test_session.py
```

Wait for the synthetic tests to pass. If any fail, send Jacob the test name and error privately. Repeat the install line after a requirements change. Leave GitHub Desktop's Changes list alone. Never commit new reports or lab files.

## 3. Check one session

Replace **all three** sample values with the exact coded ID including prefix and zeros, visit number and local date on the files. The example below uses invented values. Check for active exports in `data/sub-ID`, pre/post behavior under `stimulation/pre-stimulation-participant-responses` and EEG plus matching .info files in `stimulation/stimulation-data`. No pilot folders are needed.

```powershell
.\.venv-qa\Scripts\python.exe .\analysis\lab_qa\run.py --participant G19999 --visit 1 --date 2027-01-08 --task sst
Start-Process .\audit_private\session_qa\index.html
```

Use **Open** on the matching current row. The first printed path is its report.html. Append `--behavior-only` to the Python line for a quick check without EEG. It still checks sidecars. Full and quick checks have separate histories. Run full QA when complete files arrive.

## 4. Read the report

**Current** means the inputs matched at the last check. **Superseded** identifies an older run. **Stale** means the files, software or environment changed. **Incomplete** in the index state means a saved product changed or disappeared. Within a report, **PASS** means that screen passed, **REVIEW REQUIRED** calls for inspection, **MISSING** means an expected file or run is absent and **NOT YET EVALUABLE** means there is insufficient evidence. A current report can still have incomplete data. A dash is unavailable, never zero.

Read the history and notes first. Check all dates against the visit sheet, especially two dates under one visit, a gap below seven days or a legacy ID. The tool never joins IDs by their digits. The expected files table counts equivalent CSV/TSV copies once. A short restart can coexist with a usable attempt. Two distinct complete attempts for one slot are held for review. A timed pre or post block should last about five minutes. A deviation over 15 seconds triggers a local check.

**Active runs** normally have 91 trials in about 600 seconds each. Verify go plus stop counts, correct go responses, wrong responses and omissions. P10, median and P90 summarize go latencies in milliseconds. Slowing is second-half minus first-half mean go RT. Compare it with the change in correct fraction. Slowing over 150 ms is a local review flag. Deliberate waiting is one possibility. Practice, fatigue and chance can look similar.

**Stopping** shows success and its complement, the probability of responding on a stop trial. After successful stopping, the task delays the next signal by 50 ms, making stopping harder. After failure, the next signal comes earlier. This tends toward 50% success. Slower going alone can raise success without faster inhibition.

**Staircase** plots scheduled delay, saved value and logged onset difference by stop trial. The scheduled delay starts at 250 ms with limits of 50–900 ms. Active files save the updated state after the response. Scheduled and saved can legitimately differ. State flags check that update, timing flags check discrepancies with logged onset. Onset markers are software evidence. A response before display is a failed stop. It has no measured delay, so its scheduled delay contributes to used SSD. Compare before planned with early no display, and check missing signals.

**Response distributions** compare correct go with failed-stop RT. Failed stops should generally be faster, because faster go processes are harder to stop. In the [SST registration](https://osf.io/dg6yt/overview), flag a failed-stop mean at least as long as the correct-go mean, over 25% go omissions, go accuracy below 60%, stop-response probability outside 0.25–0.75 or negative SSRT. The tool also flags missing estimates and technical failures. Inspect reasons for each run.

**SSRT** estimates how long stopping takes. Sort all responding go times including direction errors. Replace each omitted go trial with the slowest observed response. Multiply total go count by the stop-response probability and round up to a one-based rank. For 300, 400, 500, 600 ms and one omission, the sorted list ends in two 600s. At 0.5, take rank 3, or 500 ms. Subtract a mean used delay of 250 ms to get 250 ms SSRT.

Use run-level estimates. Raw SSRT is an arithmetic diagnostic only. Eligibility requires at least 50 stops across usable active runs for the exact participant, excluding ambiguous dates. A first visit can pass behavior with eligibility pending. A later visit can change that status, so refresh and rerun earlier checks. The pooled visit row recomputes the rank over combined trials as a sensitivity check. It cannot replace a failed run.

Open the local HTML examples in Explorer. [Ordinary](examples/sst_ordinary.html) includes another visit on file. [Possible waiting](examples/sst_waiting.html) shows slowing. [Race failure](examples/sst_race.html) has slow failed stops. [Incomplete](examples/sst_incomplete.html) has a short second attempt. [Timing](examples/sst_timing.html) shows staircase and onset flags. The flagged examples are quick checks.

**Questionnaire coverage** checks ten consistent ratings and valences per active run. It does not establish separate baseline or hourly coverage. **EEG quality** gives recording length in samples, flat channels, gaps, median filtered scalp correlation and effective rank. Correlation over 0.90, fewer than six good scalp channels, timing gaps or flat signals merit review. A low rank means fewer independent signals. For pre/post EEG, an opposed flag means filtered F3 has over four times the median standard deviation of the other five leads and a median correlation below −0.80 with those leads. This exploratory screen came from the December review. Flag the waveform for Jacob without inferring a wiring fault or changing the montage. Open channels.csv for each lead's flagged two-second window fraction, range and drift. These screens do not distinguish eye movements from neural activity.

**Event timing** counts logged events inside and outside the sample span. Check missing, out-of-order or uncovered events, including the first and last. Residual is maximum absolute departure from the median Unix minus LSL clock offset. Over 20 ms triggers review. A blank residual means independent comparison is unavailable. A match cannot verify screen onset. **Run records** checks sidecars and sample-counter availability per active run. Zero, absent and positive counts all leave delivery unverified. Refer to Jacob without looking up conditions.

## 5. Log, correct and recheck

Record the coded ID, task, visit, date, report timestamp, affected slot, flag, file and action in the restricted study log. Ask Ryan about missing uploads or repeated labels, Avi about interruptions and Jacob about scoring, clocks or EEG. Do not rename, edit, delete or select a preferred export. Share only through the approved private channel.

After an authorized correction or upload, repeat steps 1 and 3 with the same values. The last table shows changed files, hashes and decisions. Check the new report against the prior one. Keep both. Files under `audit_private/session_qa/runs` include inventory.csv for every attempt, inputs.csv for file hashes, snapshot.json for software and decisions, plus the table CSVs. Summary.csv tracks all local runs. Run these commands after a pull or before relying on an existing report.

```powershell
.\.venv-qa\Scripts\python.exe .\analysis\lab_qa\run.py --refresh
Start-Process .\audit_private\session_qa\index.html
```

## Post-session checklist

- [ ] Match exact ID, visit and date. Confirm pre, runs 1 and 2, and post.
- [ ] Check go errors, stopping probability, staircase, early responses, race test and eligibility.
- [ ] Check questionnaire, EEG, events and both run records.
- [ ] Log unresolved flags privately. Refresh and rerun affected sessions after corrections.

## When files arrive in stages

Use the same command after syncing, then open the newest **CURRENT** full report. A changed file can make an older check stale even when its name is unchanged. A short restart can leave one scored run and a review flag. Keep both files and ask Avi to confirm the attempt. A missing .info file can leave a behavioral pass alongside incomplete acquisition. Keep the exact ID and prefix, flag uncertain identities to Ryan and leave delivery unevaluated. Jacob can use the [computer release checklist](JACOB_RELEASE.md).
