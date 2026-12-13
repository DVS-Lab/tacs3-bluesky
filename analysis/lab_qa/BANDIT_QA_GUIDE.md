# Reward-learning QA for Rebecca and Dilver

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
.\.venv-qa\Scripts\python.exe .\analysis\lab_qa\run.py --participant G19999 --visit 1 --date 2027-01-08 --task bandit
Start-Process .\audit_private\session_qa\index.html
```

Use **Open** on the matching current row. The first printed path is its report.html. Append `--behavior-only` to the Python line for a quick check without EEG. It still checks sidecars. Full and quick checks have separate histories. Run full QA when complete files arrive.

## 4. Read the report

**Current** means the inputs matched at the last check. **Superseded** identifies an older run. **Stale** means the files, software or environment changed. **Incomplete** in the index state means a saved product changed or disappeared. Within a report, **PASS** means that screen passed, **REVIEW REQUIRED** calls for inspection, **MISSING** means an expected file or run is absent and **NOT YET EVALUABLE** means there is insufficient evidence. A current report can still have incomplete data. A dash is unavailable, never zero.

Read the history and notes first. Check all dates against the visit sheet, especially two dates under one visit, a gap below seven days or a legacy ID. The tool never joins IDs by their digits. The expected files table counts equivalent CSV/TSV copies once. A short restart can coexist with a usable attempt. Two distinct complete attempts for one slot are held for review. A timed pre or post block should last about five minutes. A deviation over 15 seconds triggers a local check.

**Active runs** should each last about 600 seconds. Trial count varies with pace. Fewer than 40 trials or more than 15 seconds away from 600 is a local completeness flag. Compare valid choices with omissions and missing RTs. P10, median and P90 in milliseconds show the fast edge, center and slow tail. Check the histogram for unusually many fast responses or stretch in the tail.

**Reward** is the fraction of scored outcomes rewarded. **Accuracy** is the fraction choosing the currently better flower. Rewards are probabilistic, so these can differ. Win-stay means choosing the same flower after a reward. Lose-shift means changing flowers after a loss. After wins and after losses give the eligible adjacent pairs. For example, 6 switches after 10 losses gives 0.60. Omissions and run boundaries break pairs. On the left plot, compare choice dots with the better-flower line around each dotted reversal. A delayed switch can reflect learning.

**Visit decision** combines both runs without joining their transitions. The [Bandit registration](https://osf.io/wcbu3/overview) excludes below 80% valid choices, unusable task or feedback data, too few transitions, over 95% one side or stimulus, or median RT below 200 ms. Exactly 80%, 95% or 200 ms passes that boundary. The audit interprets sufficient as at least one eligible transition after each outcome, with a separate sensitivity requiring at least ten of each and no run over 95% one flower. Dominant side and dominant flower are visit fractions. Most within run is the largest single-run flower fraction. Technical conflicts include incorrect flower maps, contingency changes and contradictory feedback. A model fit failure does not erase usable behavior.

The registered text contains no consecutive-loss switching exclusion. Shift after two measures switching after two consecutive losses choosing the same flower. After two is its denominator. Use this to understand strategy. Neither low switching nor poor learning alone disqualifies a visit.

Open the local HTML examples in Explorer. [Ordinary](examples/bandit_ordinary.html) shows valid choices and both outcome types. [Side bias](examples/bandit_side_bias.html) shows an extreme preference. [Conflict](examples/bandit_conflict.html) holds two different attempts and shows a missing run. The last two are quick checks.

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
- [ ] Review valid responses, side and flower shares, timing, transitions and reversals.
- [ ] Check questionnaire, EEG, events and both run records.
- [ ] Log unresolved flags privately. Refresh and rerun affected sessions after corrections.

## When files arrive in stages

Use the same command after syncing, then open the newest **CURRENT** full report. A changed file can make an older check stale even when its name is unchanged. A short restart can leave one scored run and a review flag. Keep both files and ask Avi to confirm the attempt. A missing .info file can leave a behavioral pass alongside incomplete acquisition. Keep the exact ID and prefix, flag uncertain identities to Ryan and leave delivery unevaluated. Jacob can use the [computer release checklist](JACOB_RELEASE.md).
