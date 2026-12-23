# Bandit beta review and blinded handoff tests

For the separate SST duration pilot see [blinded SST checkpoints](sst_checkpoints.md).


**Offline only. Do not replace either lab executable with this branch.** The calculator can run a private comparison. The generator contains an in-memory rehearsal and has no protocol writer. Double-clicking either rebuilt program would show a notice. Neither change patches existing binaries, including the copies at the repository root.

## Windows review from GitHub Desktop

Use a separate clone and select main in Current branch after PR #3 merges. Open the repository root in PowerShell. Use a private workstation without acquisition or NIC running. The commands below test the two estimates and the simulated handoff. They do not require participant assignments, REDCap, a device or the lab's Python installation.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-validation.txt
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe code\calculate_theta_beta.py --beta-review
.\.venv\Scripts\python.exe -m pytest tests\test_blinded_handoff.py tests\test_beta_review.py -q
```

Run the full inventory only from a full checkout. The builder verifies the checked-out input bytes against HEAD and can locate Git bundled with GitHub Desktop. For an existing reviewed manifest, append `--manifest "path\to\manifest.json"` to the calculator command. The frozen manifest path requires no Git and still verifies each linked file's SHA-256. Never choose the latest file by modification time. The existing [full EEG review](artifact_reliability_audit.md) remains separate.

Each attempt receives a new ignored directory under `validation_outputs/beta_review_*`. The path is printed. Keep it on the restricted review side of the blind. Never commit, paste or distribute raw logs, paths with participant IDs or individual results. Report only counts and software versions to the study team.

* `completion.json` records source, configuration and manifest hashes, batch token, counts and completion. Missing completion or a nonzero exit means the batch needs attention. A completed run can have invalid recordings.
* `research.jsonl` has one private record per inventoried pre-task Bandit recording, including failures. Each has a recording identity, acquisition, hashes if available, attempt, version and `export_allowed=false`. No theta, inhibition, condition key, behavioral treatment contrast or participant recommendation is calculated here.
* The historical choice estimate has its own independent trial count and status. A reward QC failure can coexist with a historical value. Neither value can supply the generator.

## How the two estimates differ

The historical replay uses the calculator's 500 Hz montage, timestamp alignment, filtering, scalp reference, rejection, detrending, wavelets and smoothed 13–30 Hz choice minimum. It preserves nonnegative and boundary results for comparison. The choice analysis window is −1.0 to −0.1 s with a −1.5 to −1.0 s reference.

The reward estimate adapts [Grover et al., pre-experiment EEG frequency tuning](https://reinhartlab.org/wp-content/uploads/2021/08/GroverEtal2021NatMed.pdf#page=9) to the available FCz electrode and sparse montage. We use the existing channel and artifact checks, nonocular reference and cheek-first ocular screen with Fp1 as a secondary proxy. No source reconstruction is attempted. Seven-cycle Morlet wavelets at 0.5 Hz spacing use real data on either side of feedback. Within each outcome, average trial power before conversion to dB against −100 to 0 ms. Average 200–500 ms inclusive and subtract loss from win. The 20–35 Hz maximum is descriptive. No offset or minimum frequency correction is applied.

Chronological halves use retained trials in recording order. The exploratory reward screen requires five wins and five losses in each half. Trial counts list wins and losses for the full recording, early half and late half, in that order. The two methods can retain different trials. The thresholds have not been validated for participant use.

| Status | Interpretation |
| --- | --- |
| invalid_input | Missing or ambiguous pair, conflicting identity, wrong acquisition, hashes, timestamps or recording format. Check the private reason. |
| failed_qc | No usable ocular screen or frontal montage for the reward comparison. |
| insufficient_trials | Too few retained trials for the outcome-by-half comparison. |
| no_positive_contrast | The entire full-visit contrast is nonpositive. A descriptive maximum is retained. |
| review_required | A boundary or nonpositive half, a boundary full maximum or an early/late difference greater than 2 Hz. |
| research_candidate | A positive interior maximum with positive interior halves agreeing within 2 Hz. This says nothing about benefit or clinical suitability. |
| processing_error | Unexpected exception. Continue with other recordings, mark the batch incomplete and exit nonzero. |

## Release boundary

The old source accepted a prior text report, silently substituted values when fields were absent, and edited template fields beyond the intended frequency. That path has been removed. The source rejects legacy entry points and does not read files on startup. Prior files on the lab computer still exist.

The test-only `Rehearsal` checks a fresh, single-use simulated decision against a separate expected identity, visit, acquisition, three input hashes, review ID and random attempt token. Both reviewed bands are mandatory for every assignment. An explicit valid-no-peak fallback is exercised only with a simulated review. Legacy bounds are test guardrails. No fallback is inferred from the research results. The simulated five-minute expiry is a test timeout. Test JSON, even with a review ID, is not an authorization mechanism.

Tests cover 18 group/visit routes, both templates, all four expected task/run names, collisions, an injected third-slot failure, invalid inputs, expired retries and identical blinded messages. The template tests pin the two source files at the reviewed repository revision. They do not establish NIC semantics. No staging, publishing, XML rewriting or device call occurs. A full local checkout also checks rejection of archived text and generated research rows. That optional negative test skips in sparse CI.

Before a participant release, the PI and designated reviewer need to reconcile the deployed binary hashes, authorized task-specific method and fallback policy, deviations and template behavior in the installed NIC version, including stepType and rampSham. A future writer would require independently authorized decisions, current file verification, all-or-nothing publication, and separate Windows and device validation. No participant build or deployment is part of this review.
