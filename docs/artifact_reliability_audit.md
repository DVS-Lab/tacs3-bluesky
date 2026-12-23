# Artifact and frequency reliability audit

See [Bandit beta comparison and blinded handoff tests](beta_review.md) for the offline calculator command and the generator release hold.

For Windows review, start with [Test the PR with GitHub Desktop](#test-the-pr-with-github-desktop).

## December 3 review of the combined CSV

The draft PR supports offline EEG quality control. The current recordings do not support using this pipeline to select a stimulation frequency for a participant. The original GUI displays directions to the offline review. Rebuilding that GUI would package those directions.

Avi’s combined CSV contained 391 rows. Of those, 359 represented analyses requested for 143 actual recordings. The other 32 marked task/phase combinations absent from the inventory. In that export 197 analyses finished with a scientific QC failure, 162 encountered an input or timing error, and none yielded an individualized frequency.

Three changes affect how to interpret the next export.

- **Which files enter the analysis.** New recordings and behavioral matches come from the acquisition folders. Historical inputs in the archive can restore a reviewed link only when the original filename and checksum agree. The inventory also checks the actual file bytes against Git. An older Windows checkout can keep converted line endings after switching branches. The documented recovery keeps that folder intact.
- **Which signal screens for blinks.** Version 1.4 checks the cheek electrode labeled EXT or EOG1 first. If its signal is missing, ambiguous, flat, nonfinite or persistently noisy, the analysis checks Fp1. Both stay out of the scalp average reference. If neither is usable, retained trials can contribute descriptive spectra, but the frequency cannot pass. The CSV records the channel used and its quality. Estimating blink sensitivity still requires labeled native examples.
- **What a batch result means.** In the combined CSV, `FAIL` means the analysis reached a scientific decision and the estimate did not qualify. `ERROR` identifies an input, timing or processing problem. `MISSING` marks an expected combination absent from this inventory. A plot or secondary-theta fit failure leaves a warning alongside the primary result. An unexpected primary analysis or required-write failure leaves its row in error and marks the batch incomplete. An interrupted batch can leave a partial CSV. Check `completion.json` before interpreting the totals.

### Corrected cohort results

The run at analysis commit `9fb9ba8` accounted for all 359 requested analyses across 143 recordings. Compared row for row with Avi’s CSV, 46 additional analyses reached a scientific QC decision. All 197 that previously reached a decision still did. The corrected totals are 243 scientific QC failures, 116 input or timing errors and zero individualized frequencies. The 32 missing-combination rows are separate. The batch reported zero unexpected processing errors. The recorded reasons for the 243 scientific failures break down as follows.

- 101 had too few eligible trials before artifact screening.
- 34 were limited by scalp-channel quality or retained trial count.
- 10 had enough eligible trials but neither ocular channel could screen them.
- 98 had sufficient usable data to test for a task-related rhythm, and no frequency met the reliability criteria.

The 116 input or timing errors comprise 54 unresolved file matches or missing metadata, 40 clock, event-overlap or absent-timestamp errors, 13 identity or phase conflicts and nine missing event columns. The manifest has 123 complete sets of input paths. Having all paths does not guarantee usable timestamps or a correct identity. For follow-up, request the original visit record for the two conflicting Bandit phases and the original post-task behavior files for the newest visit. A blinded set of native blink labels is still needed to measure detection accuracy.

The local regression suite passed all 116 tests. The locked repeat of the existing held-out synthetic benchmark recovered all 54 planted frequencies within tolerance and accepted zero of 81 unsuitable controls. That benchmark tests the frequency estimator on simulated epochs. It cannot establish the blink detector’s accuracy on participant recordings. The Windows and Linux validation jobs passed, including the live-checkout Windows review case. [Cross-platform checks](https://github.com/DVS-Lab/tacs3-bluesky/actions/runs/47250755959)

On the 10034 review case, the Bandit-pre beta analysis used EXT and retained 115 of 120 response trials. The largest beta decrease occurred at 23 Hz. The recording lacked a reproducible spectral peak that would support reporting that value as the participant’s beta frequency. The SST stop-success event timestamps had insufficient overlap with EEG at both pre and post. Those two entries remain timing errors.

The combined `ALL_<run>.csv` is under `validation_outputs/output/`. Its `recording_id` and `estimand` columns link each real row to the per-recording output. The run directory also holds `qc_summary.csv`, `provenance.json` and `completion.json`. Compare candidate and individualized frequency columns separately. A fixed fallback is a protocol option and carries no evidence about an individual rhythm.

## November 17 results for version 1.3

Use the offline validation workflow below to distinguish unresolved inputs, insufficient usable observations, and lack of a reproducible task-related rhythm. Do not use a band maximum/minimum, an alpha-minus-five proxy, or a fixed default as evidence of an individualized theta/beta frequency. A failed frequency estimate does not establish that the EEG is bad.

This branch starts from main `ef109bc` and brings forward the separately reviewed v1.2 validation modules from `7c772d0`. They were not present on main when the November presentation was prepared. Version 1.3 adds explicit local ocular screening and raw-versus-filtered drift diagnostics. It does not loosen the carrier or reliability acceptance criteria.

## What the slides and current source establish

Avi's source applies 0.5–45 Hz filtering, a 60 Hz notch, a reference including Fp1, rejection above ±200 µV, and epoch detrending. Thus it has some artifact handling, but no explicit localized ocular screen or repeatability requirement. The batch output discards the peak's effect size and boundary flag. A forced maximum/minimum can be returned even without the expected direction or a localized peak.

The committed 1.5-second batch CSV contains 55 theta TFR values; 35 are exactly 4 or 8 Hz, and only three specparam theta values are present. With the 1.3-second window, 38 of 55 theta TFR values are boundaries. Nine change, with a mean absolute difference of 0.08636 Hz and maximum 1.75 Hz. This is window sensitivity, not independent reliability validation. Neither a boundary value nor lack of a specparam peak alone diagnoses bad EEG.

Specparam uses half-second Welch segments (2 Hz native bin spacing) after averaging channel voltages; opposite phases can cancel before power is measured. The decision baseline also reaches the epoch boundary without sufficient real-data wavelet support. The GUI selects a finite candidate/fallback without demonstrating reliability and previously could pair different phases or substitute an unrelated EEG file. These are analysis defects independent of electrode impedance.

The code uses a real `10*log10(power/baseline_power)` calculation. The presentation's example of subtracting linear powers and labelling the difference dB is a slide error, not that particular implementation bug. Its description of a 20 Hz beta fallback is not present in the inspected GUI source. Source inspection cannot establish which executable Avi installed.

## What changed

- File selection now requires explicit matching identity, session, task and phase; exact SHA256 duplicates are counted once. Ambiguous and missing pairs remain explicit failures. Numeric zero padding is supported without treating distinct alphanumeric identifiers as equal.
- Bad channels are screened before reference. Fp1 and EXT are excluded from the scalp reference. Reference contributors are also checked within each epoch so transient artifacts cannot spread silently through the reference.
- Local Fp1 deflections are detected using a recording-wide robust threshold and checked for local spread into the frontal ROI. Fp1-only events generate warnings. Missing, flat, nonfinite and poor-quality ocular proxies are explicitly labelled. This rejects suspect epochs; it does not subtract an ICA component or certify blink removal.
- Raw amplitude and slope are recorded alongside filtered amplitude. A removable slow trend is not automatically called unusable EEG. These drift diagnostics do not independently reject trials.
- Power is calculated per channel before averaging. Per-trial mean-log-ratio normalization, real-data wavelet padding, full-epoch carrier estimation, task modulation, split-half, cross-fit and block-bootstrap checks are retained from v1.2. They are provisional within-recording checks, not established cross-day test–retest reliability.
- The Python GUI's automatic stimulation-frequency export is disabled, with a direct pointer to the offline workflow. Its historical calculation functions remain for review. The existing `.exe` was not rebuilt or changed. No participant protocol, acquisition script or raw data was modified.

The ocular settings are provisional: 50 µV minimum Fp1 peak, six robust standard deviations, 10 Hz low-pass for detection, ±250 ms local window, at least 10 µV ROI deflection and absolute local correlation of 0.6. Rejecting anywhere in the full padded epoch is conservative. Fp1 is a proxy, not dedicated EOG; shared frontal neural activity can also correlate. Manual labels are needed before claiming native-blink sensitivity or specificity.

## Rerun and validation results

All **105 tests pass**, including 13 artifact challenges. The existing carrier benchmark was rerun under a source/config lock: **54/54 known-frequency cases accepted at the correct frequency, 0/81 unsuitable controls accepted**. This is a regression recheck of previously used simulation cases, not a fresh independent validation dataset. An additional continuous-signal test rejects all 44 repeated ocular theta bursts without producing an individualized frequency.

The full current-data run covers **139 recordings and 349 task-specific estimates; none passes all provisional acceptance criteria**. The previous v1.2 screen on these identical recordings also produces **0/349**, so the absence of qualifying frequencies is not caused solely by the new ocular screen. Carrier/reliability rules were unchanged.

The final v1.3 classification is:

- 106 estimates blocked by unresolved input/timing.
- 100 have too few eligible trials before artifact screening.
- 85 are limited by channel availability or retained-trial yield.
- 58 have adequate yield but no qualifying reproducible task-related carrier.

These are analysis counts, not independent participants. A recording contributes several task-specific estimates. None of these categories alone proves defective EEG acquisition or resolves the separate impedance question.

Among the 15,371 eligible estimand-trial instances that reach paired artifact screening, retention changes from **9,736 to 7,695**. All 2,041 additional exclusions come from the localized ocular-spread screen, with exactly identical filtered/referenced arrays and channel membership. Of these flags, 864 use a proxy labelled poor quality and 1,177 use the ordinary proxy status. They are **suspected ocular contamination, not 2,041 confirmed blinks**. Twenty-three estimates move from adequate-yield/carrier failure into the yield-limited category. This stricter screen needs manually labelled native examples before claiming a validated false-positive rate; retain v1.2 as a sensitivity comparator.

The final run was repeated after the alphanumeric identity guard fix, with identical counts, candidate frequencies, acceptance decisions and failure reasons. All inventoried raw-input hashes remain unchanged. `docs/artifact_reliability_results.json` records aggregate results and exact analysis hashes; participant-level results stay local in `validation_outputs/artifact_audit_final_20261117/`.

## Data available on GitHub

At main `ef109bc`, 380 tracked `.easy` files represent 342 unique byte contents and 38 duplicate copies; 358 `.info` files are tracked. Every inventoried tracked input is locally available and matches the fetched Git source.

The manifest includes 139 distinct pre/post task recordings: 38 historical and 101 additional. Of these, 121 have all required paths; 18 have unresolved inputs (nine historical unmatched behavior, four ambiguous behavioral matches, two missing metadata and three missing explicitly matched behavioral files). Complete paths do not guarantee valid identity, timing or EEG.

Another 203 unique EEG contents are excluded from this pre/post analysis. Importantly, 106 are numbered Bandit/SST runs without verified pre/post phase; the others have stimulation, template, generic-run, test or incomplete names. These are filename categories, not proof of stimulation delivery. They are inventoried rather than silently reassigned or discarded. A master acquisition/session log is needed to establish whether every collected recording is on GitHub and what those runs represent.

## Test the PR with GitHub Desktop

1. If you changed `exist_ok=False` locally, undo just that workaround in your editor. Preserve any other local work. A fresh run now chooses its own output directories.
2. In GitHub Desktop, select `tacs3-bluesky`, click **Fetch origin**, then **Current Branch → Pull Requests → #2**. If you already have the PR checked out, use **Pull origin** when offered. Your branch should be `codex/artifact-reliability-audit`. The review runs directly on this branch before merge. [GitHub Desktop checkout guide](https://docs.github.com/en/desktop/working-with-your-remote-repository-on-github-or-github-enterprise/viewing-a-pull-request-in-github-desktop)
3. From GitHub Desktop open the repository in VS Code. Open a **PowerShell** terminal at the repository root, the folder containing `requirements-validation.txt`. Use Python **3.11** for the pinned analysis dependencies. If `py -3.11 --version` fails, install Python 3.11 alongside your existing interpreter or use the full path to your installed 3.11 interpreter for the first command. Create the dedicated review environment once:

   ```powershell
   py -3.11 -m venv .venv-review
   .\.venv-review\Scripts\python.exe -m pip install -r requirements-validation.txt
   ```

4. Run the following command from the same folder. It builds a hash-checked inventory from the checked-out commit and runs the revised analysis for one historical participant. The initial inventory reads the tracked data and may take a few minutes.

   ```powershell
   .\.venv-review\Scripts\python.exe .\code\validate_rhythms.py --from-checkout --subject 10034 --skip-legacy
   ```

5. Open the **qc_summary.csv** path printed after **Review**. For 10034 expect four recordings and ten rows. Eight rows should say `FAIL` and two SST stop-success rows should say `ERROR` for low event/EEG overlap. The Bandit-pre response beta row should show `ocular_channel=EXT`, 115 retained of 120 eligible and an empty individualized frequency. A successful test has `completed: true` and `unexpected_errors: 0` in `completion.json`.

**If the inventory reports changed input bytes on Windows**, keep the existing checkout and any local edits. Pull the updated PR branch in GitHub Desktop first. From its repository root, these PowerShell commands use the Git bundled with Desktop when needed and create a fresh sibling copy directly on the PR branch. Use an unused sibling folder name. The local clone uses the current copy as its source. Use GitHub Desktop in the original folder for future PR updates.

```powershell
$desktopGit = & .\.venv-review\Scripts\python.exe -c "import sys; sys.path.insert(0, 'code'); from build_rhythm_manifest import find_git; print(find_git())"
& $desktopGit clone -c core.autocrlf=false --branch codex/artifact-reliability-audit . ..\tacs3-bluesky-byte-review
.\.venv-review\Scripts\python.exe ..\tacs3-bluesky-byte-review\code\validate_rhythms.py --from-checkout --subject 10034 --skip-legacy
```

The validator uses Git from PATH or a standard Windows GitHub Desktop installation. The Git commands run locally. The default data revision is `HEAD` (the checked-out commit). Earlier examples used `--ref origin/main` to select the tracked **input files** for the historical audit. That option does not change branches or choose which Python code runs. The inventory checks the selected inputs against the files on disk and records the resolved commit in `inventory.json`.

**Executable scope.** This PR delivers offline validation. `calculate_theta_beta.py` explains how to run the review, and its old automatic export is disabled. Packaging that file as `calculate_theta_beta.exe` would only package the notice. Keep participant-use executable replacement as a separate decision after the frequency workflow is validated.

## Reviewing local test recordings without a merge

Use the same review environment from the repository root. For a local test whose files are not committed, run the following command and enter the exact test ID at the prompt.

```powershell
.\.venv-review\Scripts\python.exe .\code\validate_local_rhythms.py
```

The helper checks the local stimulation data and pre-stimulation participant response folders. It hashes the files on disk and requires explicit subject, session, task and phase labels. It does not verify the inputs against a Git revision or recover historical archive links. Keep test files and derived results private. Use the full checkout command above to reproduce the tracked inventory.

Open the printed output folder. Check `completion.json`, `qc_summary.csv` and the warnings before comparing estimates. The helper tries all requested IDs and returns a nonzero exit code for an incomplete run, an input error or a missing ID. A completed run can contain scientific QC failures. In particular, a repeated candidate can fail the reliability checks in both runs.

The pinned environment uses SpecParam 2.0.0rc3. The secondary report also supports 2.0.0rc7. Record the exact installed version from `provenance.json`. The secondary fit uses 2–40 Hz and reports the strongest modeled peak strictly inside 4–8 Hz when present. A fitted center just inside the band can still reflect a boundary signal. The primary carrier estimator separately rejects near-boundary peaks. Neither a secondary estimate nor a displayed candidate authorizes stimulation.

CI checks out only code, tests, behavioral tables and selected historical recordings for speed. Its inventory is partial. Do not use CI counts for study coverage.

## Running other offline reviews

Omit `--subject 10034` for all inventoried recordings. Omit `--skip-legacy` to include the historical replay. To run the regression suite, use the review environment's Python with `-m pytest tests -q`.

To inspect an inventory before analysis, run `python code/build_rhythm_manifest.py` using the review environment. Copy the printed manifest path into `python code/validate_rhythms.py --manifest "<path>" --skip-legacy`. Both steps create fresh directories under ignored `validation_outputs/`. An explicit `--output-name` must be unused. Prior partial runs can stay in place. To reproduce the published inventory, pass `--ref ef109bc` to the builder with matching input files on disk.

Each recording has channel diagnostics when computable. Each estimate has a result and can have trial decisions, spectra and plots. Keep participant-level outputs local.

## Script codebook

- `code/build_rhythm_manifest.py`: inventory Git-tracked recordings and build explicit, hash-bound input pairs. It does not infer missing phase or timing.
- `code/validate_rhythms.py`: entry point for QC, estimation, plots, `qc_summary.csv` and the combined progress CSV.
- `code/rhythm_validation_io.py`: identities, units, channel metadata, clocks and event definitions.
- `code/rhythm_validation_core.py`: filtering/reference, artifact screening, epoching and normalized time-frequency power.
- `code/rhythm_validation_carrier.py`: spectral carrier identification and reliability/task-modulation checks.
- `code/rhythm_validation_report.py`: secondary descriptive estimates, plots and summary files.
- `code/rhythm_validation_config.json`: versioned, explicit preprocessing and acceptance settings.
- `analysis/Avi theta_beta_analysis/frequency_analysis.py`: historical exploratory batch calculation underlying the presentation; not the qualified-frequency workflow.
- `code/calculate_theta_beta.py` / `calculate_theta_beta.exe`: historical GUI source / existing executable; the new source blocks automatic export, but does not patch a previously built executable.

## Interpretation and next evidence

Keep task-specific estimands distinct. Theta from one task need not equal theta from another; the current validated event definitions include Bandit feedback theta, response beta and SST stop-related beta. A peak in one condition cannot fill a missing peak in another. Pre/post task changes also do not provide a pure independent repeatability test.

Synthetic tests can show that the estimator recovers known oscillations and rejects specified confounds. They cannot prove that a native recording contains the targeted biological generator or that an Fp1 event was a blink. The next external inputs should be existing records: the executable/build identity actually used, acquisition/channel/reference metadata, resolution of the manifest's specific missing/ambiguous links and a small manually labelled set of native artifact examples. Do not collect another unlabelled batch merely to obtain more numerical peaks.

Method references: MNE documents [peak-to-peak epoch rejection](https://mne.tools/stable/generated/mne.BaseEpochs.html) and the need to inspect artifacts when using [ICA correction](https://mne.tools/stable/auto_tutorials/preprocessing/40_artifact_correction_ica.html). Those references support separating filtering, rejection and correction; they do not validate this project's custom thresholds or justify automatic ICA on this sparse montage.
