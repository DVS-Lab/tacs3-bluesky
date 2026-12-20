# Blinded pre-SST duration pilot

**Source review only. Hold executable builds and participant use.** The EEG task is
`code/sst_eeg.py`. The separate main task, Bandit, assigned conditions and all
current settings are unchanged. The only NIC edit is the recording duration in
`stimulation/protocols/TACS3_sst_pre-stim.neprot`. A checked-out file does
not update the preset installed in NIC.

## Review before release

1. In GitHub Desktop select `codex/blinded-beta-review` in a separate clone and fetch updates.
   From the repository root in the Python 3.11 validation environment run
   `python -m pytest tests/test_sst_checkpoints.py -q`. This uses a simulated
   display, keyboard and clock. No device or assignment key is needed.
2. Before any participant use, confirm study approval and rehearse on the lab
   computer without a participant or stimulation. Check that the imported
   presets show EEG only, eight channels and 450 seconds for Beginning of visit
   or 300 for End of visit. Stop if these differ. Confirm the blink page appears
   before both runs. Verify the exported .info, sample coverage and task markers
   against the CSV. Keep pilot and study files separate.
3. The timer starts after instructions. An arrow already displayed can finish.
   For matched behavior use only rows with sst_complete equal to 1 and
   sst_segment equal to matched in both phases. Assignment uses arrow onset
   in [0, 300) seconds. The pre-only interval [300, 450) is calibration.
   Historical files lack these fields. Keep them separate.

## After NIC export

A blinded analyst runs this once per completed pre recording on a private
checkout. The task stores clocks and a random run token. It does not receive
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
