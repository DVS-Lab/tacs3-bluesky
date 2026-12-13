# December 2026 BlueSky audit

Start with the [scientific report and team handoff](results/README.md). The same report is available as [local HTML](results/index.html) with five adjacent figures. The [numerical ledger](results/ledger.csv) and [registration crosswalk](results/preregistration.csv) contain aggregate results.

**Scope.** This is a fixed, blinded research snapshot from December 11, 2026. It cannot generate a participant protocol or run a device. No treatment contrast is reported. The active sample is recorded under provisional labels. Frequency suggestions, programmed parameters and NIC settings never substitute for assigned groups or evidence of actual delivery.

## Reproduce

Use a full clone of this branch, Git on PATH, the original tracked data and an isolated Python 3.11 environment. The tested environment used Python 3.11.17, R 4.5.2 with lme4 2.0.1 and the Python packages in [requirements.txt](requirements.txt). Run from the repository root. Use a restricted research machine with sufficient local storage for temporary EEG arrays, trial data and the November replay. Full runs take several minutes. First-time scientific imports and verification of the EEG file hashes can take additional time.

```sh
git fetch origin codex/artifact-reliability-audit codex/rhythm-estimation-validation codex/impedance-diagnostics-consolidation
python3.11 -m venv .venv-audit
.venv-audit/bin/python -m pip install -r analysis/december_audit/requirements.txt
Rscript -e 'stopifnot(requireNamespace("lme4", quietly=TRUE))'
.venv-audit/bin/python analysis/december_audit/run.py
```

Keep the local environment outside version control. On Windows use the virtual environment's Scripts/python.exe. Rscript and Git must be available to that process. Use the original binary and text bytes without Git line-ending conversion. The entry point invokes the unchanged behavioral package with an explicit root, verifies required inputs, extracts earlier analysis modules from local Git objects, runs simulations, renders the reports and exercises both synthetic and real-data integration checks. It needs no private key, live API, cloud upload or operator edits.

For a partial rerun use the same command followed by `--stage` and a name below. Each stage uses existing results from earlier stages. Run `--stage report` then `--stage verify` after changing the analysis. The written interpretation and regression tests are deliberately specific to this snapshot. Review those passages and expected counts before applying the methods to another dataset.

| Stage | Scripts and outputs in the private folder |
|---|---|
| inventory | common.py extracts pinned modules and resolves explicitly timed restarts. inventory.py writes sources.csv, master_manifest.csv, visit_runs.csv and all_visits.csv. history.py replays the original November pipeline. The behavior folder includes the original discovery log, frequency estimates, task QC, exclusions and source digests. |
| behavior | behavior.py writes visits.csv, bandit_visits.csv, sst_runs.csv, sst_pooled.csv, mood.csv and learning_trials.csv. Use analysis_eligible for SSRT after the visit-date hold and the person-level recount. |
| models | models.py runs models.R for blinded checks and standalone synthetic formulas. learning.py fits the four models and writes held-out and PSIS scores, recovery summaries, predictive checks and the simulated joint condition analysis. |
| signals | signals.py inspects unique EEG streams even without behavior. See eeg_quality.csv and channel_quality.csv. |
| rhythms | carriers.py writes carriers.csv and trial decisions under events. spectra.py writes spectra.csv, tfr.csv and pooled.csv. timing.py writes clock_review.csv and recording_links.csv. carrier_control.py reruns the locked historical benchmark. |
| events | events.py applies pipeline_core.py and method_config.json for F3 retention, waveforms and sensitivities. Inspect erp_inputs.csv, erp_trials.csv, erp_means.csv and waves.npz. challenge.py runs raw signal injections and spectral controls. |
| delivery | delivery.py writes protocol_history.csv, asset_history.csv, device_metadata.json, run_delivery.csv, visit_delivery.csv, impedance.csv and impedance_summary.csv. Filter on current before counting present paths. |
| report | integrate.py creates the matched trajectory.csv, erp_pairs.csv, repeats.csv and estimates.csv. figures.py exports individual_trajectories.png privately. ledger.py and publication.py rebuild the aggregate report from these outputs, registration.tsv and the reviewed section files. |
| verify | test_audit.py and the original behavioral tests exercise the pinned data, wavelets, estimator checks, arm separation, timing, anonymization and delivery decisions. complete.json records the verified state, environment, code and result hashes. |

## Evidence and reproducibility

The input snapshot is [8d9cfdd506](https://github.com/DVS-Lab/tacs3-bluesky/commit/8d9cfdd506407c5fd3085e756017483bf034e361). The November behavioral tree at e5514a6 is identical to the current tree after its move into analysis. The earlier consolidation at 947a3d0 supplied the pattern for paired eligibility, date conflicts and delivery uncertainty. The two archived carrier methods at 7c772d0 and 47c9082 and the impedance parser at 9a6214b are read without switching or merging branches. See common.py for immutable IDs. The previous November segmented filter is preserved in pipeline_core.py and method_config.json. The archive is never modified.

The [reference reinforcement-learning pipeline](https://github.com/DVS-Lab/tacs_bandit/tree/0d254c5a56ac93f0fb02b541da5873bec7d2a3fc) informed the choice model, hierarchy and results ledger. The two public OSF registration responses were reviewed directly. To check their digests, retrieve the OSF registrations API records for [dg6yt](https://api.osf.io/v2/registrations/dg6yt/) and [wcbu3](https://api.osf.io/v2/registrations/wcbu3/). Compute SHA-256 on the UTF-8 bytes of Python's `json.dumps(response["data"]["attributes"]["registration_responses"], sort_keys=True)` with default separators. This excludes mutable API metadata. The report uses the reviewed mapping offline.

The ledger records the statistic, unit, contributing IDs where applicable, denominator, interval, decision, code, pinned snapshot and analysis-input digest. Diagnostic rows can be counts, fitted values or simulated values. A blank interval means none was calculated. Counts of task events, files, recordings and visits are different denominators. Fractional changes are displayed in percentage points in the report. Simulation parameter indices follow positive or shared learning rate, optional negative learning rate, inverse temperature and optional repetition. Synthetic contrast labels refer only to generation codes. The public outputs suppress estimates based on fewer than four IDs and contain no individual traces.

All participant-level products, marked cases, source paths, repeated visits, clinical status gaps and device fields remain in the ignored `audit_private/december` directory. Keep access restricted. Never force-add private outputs. The embedded local HTML scientific_audit.html links to local aggregate files. The shared results folder contains only aggregate outputs. A filename match is a recorded association. The private visit table lists missing evidence for each date. Refer to the team handoff before attributing any effect to treatment.
