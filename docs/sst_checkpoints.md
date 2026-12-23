# Test both 7.5-minute SST recordings and the blinded pre-SST checkpoints

**Rehearsal only. Hold executable builds and participant use.** The EEG task
is `code/sst_eeg.py`. The main SST, Bandit, assignments and stimulation
settings are unchanged. Pulling the repository does not update NIC's installed presets.

## Before the next participant

1. Use a separate test clone in GitHub Desktop. After PR #3 merges, select
   **main**, then **Fetch origin** and **Pull origin** if offered. Leave any
   local study changes intact. Open PowerShell at the repository root.
2. In the Python 3.11 validation environment run
   `python -m pytest tests/test_sst_checkpoints.py -q`. The tests simulate the
   display, keyboard and clock. No assignment key or device is needed.
3. On the lab computer, rehearse without a participant or stimulation.
   Check both files under `stimulation/protocols` in NIC,
   `TACS3_sst_pre-stim.neprot` and `TACS3_sst_post-stim.neprot`.
   Verify **EEG only, eight channels, 450 seconds each**. Stop if they differ.
4. Using the lab PsychoPy environment, run `python code/sst_eeg.py` twice,
   choosing **Beginning of visit** and then **End of visit** with a test ID.
   Confirm the blink prompt before both runs. The timer starts after instructions.
   A trial in progress may finish. Check each exported .info and .easy for
   450 seconds of EEG and verify the corresponding CSV and separate marker logs.
   By default both CSVs go to `stimulation/pre-stimulation-participant-responses`
   inside the test clone. Check any custom `paths.pre_stimulation_responses_dir`
   before rehearsal. Keep test files out of Git and study data.
5. Run the pre-only check below. Confirm both durations and the blink prompt
   in the team channel. Send the CSV or errors privately to Dave. Wait for
   review and confirmation of study approval before participant use.

For completed runs (`sst_complete=1`), both phases label cue onsets in
[0, 300) seconds as `matched` for comparison with historical five-minute data
and [300, 450) as `extension`. Both intervals are available for comparisons
between two extended runs. Historical files lack these fields.

## After NIC export

A blinded analyst runs this once per completed pre recording on a private
checkout in the validation environment. The task stores clocks and a random run token. It does not receive
the separate NIC file during the task. Set the paths to the exact pair
inside the checkout. Keep the same-stem .info next to the .easy.

```powershell
$eeg = Read-Host "Path to pre-SST .easy"
$events = Read-Host "Path to matching pre-SST CSV"
python code/calculate_theta_beta.py --sst-checkpoints --eeg "$eeg" --events "$events"
```

Open the new ignored `validation_outputs/sst_*/checkpoints.csv` privately.
Expect two rows with one token and seconds 300 and 450. Each rerun creates
a fresh directory. Deduplicate by token and seconds. Restrict access to the
source CSV and outputs. The token is linkable to the source. Neither the key
nor applied frequencies are inputs. No estimate appears on the participant
screen or console. Never use this file to generate a protocol.

* Check status, coverage, ocular source and clean_go first. Structural errors
  can prevent a report. Inspect the input pair before retrying.
* Fewer than 20 retained correct go trials leaves both frequencies blank.
  candidate_hz is descriptive. Only a pass populates beta_hz. A review or
  failure is a recorded result. Never substitute the other row or a default.
* The intervals are nested. Compare paired pass rates, counts and absolute
  frequency shifts. Do not interpret agreement as independent replication.

## Analysis and limits

The inputs must match by task, phase, subject and visit. The completed run
and file integrity are checked as a unit. Each interval uses its own samples
before filtering, channel quality checks, ocular screening and trial selection.
The pilot requires 99% temporal coverage to allow small NIC start delays,
no interpolation, consistent software clocks and complete trial windows.
This threshold is an engineering choice. It does not verify hardware latency.

Use FCz at 500 Hz, correct go RT 100–1500 ms, 700 ms screening margins,
cheek first with Fp1 fallback. Measure mean log power from 500 to 200 ms
before the cue minus 400 ms before through 100 ms after response. Positive
values indicate suppression. Use seven-cycle Morlet kernels truncated at
three sigma on a 10–40 Hz grid in 0.5 Hz steps. Require a unique interior
13–30 Hz maximum, at least 0.5 dB suppression and prominence, centered
maximum bootstrap p below .05 and at least 80% positive peaks within 2 Hz
over 4,000 circular five-trial block resamples. No split-half gate.

The automated test injects 20 Hz activity, changes late samples and checks
packet loss, truncation, abort and post rejection. Only new paired recordings
can establish whether the extension improves usable yield.
