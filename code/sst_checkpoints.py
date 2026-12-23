"""Offline paired, blinded SST beta review. Never writes a stimulation protocol."""
import argparse
import csv
import json
from pathlib import Path
import re
import tempfile

import numpy as np
import pandas as pd
from scipy import signal

from build_rhythm_manifest import EEG, EVENT
import rhythm_validation_core as core
import rhythm_validation_io as io
from rhythm_validation_io import InputError

ROOT = Path(__file__).resolve().parents[1]
GRID = np.arange(10, 40.1, .5)
BAND = (GRID >= 13) & (GRID <= 30)
COLUMNS = ['run_token', 'seconds', 'coverage', 'status', 'ocular', 'clean_go', 'candidate_hz',
           'suppression_db', 'prominence_db', 'support', 'p_max', 'beta_hz']


def estimate(x):
    """Positive values are suppression. Resample contiguous blocks of five."""
    n = len(x)
    if n < 20:
        return dict(clean_go=n, status='insufficient_clean_go')
    v = x.mean(0)
    a = v[BAND]
    j = a.argmax()
    hz = GRID[BAND][j]
    prom = 0.
    if 13 < hz < 30 and np.sum(a == a[j]) == 1:
        prom = signal.peak_prominences(v, [np.flatnonzero(BAND)[j]])[0][0]
    rng = np.random.default_rng(112358)
    starts = rng.integers(n, size=(4000, (n+4)//5, 1))
    ix = ((starts + np.arange(5)) % n).reshape(4000, -1)[:, :n]
    weights = np.zeros((4000, n))
    np.add.at(weights, (np.arange(4000)[:, None], ix), 1)
    boot = (weights/n) @ x[:, BAND]
    support = np.mean((abs(boot.argmax(1)-j) <= 4) & (boot.max(1) > 0))
    p = (1 + np.sum((boot-a).max(1) >= a[j])) / 4001
    passed = prom >= .5 and a[j] >= .5 and p < .05 and support >= .8
    return dict(clean_go=n, candidate_hz=hz, suppression_db=a[j], prominence_db=prom,
                support=support, p_max=p, status='pass' if passed else 'review',
                beta_hz=hz if passed else None)


def suppression(trials):
    # Each FCz epoch starts 600 samples before the go cue at 500 Hz.
    end = max(len(ep) for ep, rt in trials)
    epochs = np.stack([np.pad(ep, (0, end-len(ep))) for ep, rt in trials])
    index = np.arange(len(trials))[:, None]
    response = 600 + np.array([round(rt*500) for ep, rt in trials])[:, None]
    values = []
    for hz in GRID:
        sigma = 7 / (2*np.pi*hz)
        radius = round(3*sigma*500)
        time = np.arange(-radius, radius+1)/500
        wave = np.exp(2j*np.pi*hz*time - time**2/(2*sigma**2))
        # The 700 ms guard on each side exceeds the longest half kernel.
        z = signal.fftconvolve(epochs, wave[None, :], mode='same', axes=-1)
        db = 10*np.log10(np.maximum(1e-24, abs(z)**2))
        values.append(db[:, 350:500].mean(1) -
                      db[index, response + np.arange(-200, 51)].mean(1))
    return np.stack(values, axis=1)


def analyze(raw, t, fs, names, rows, cfg):
    if fs != 500 or len(names) != 8:
        raise InputError('unexpected_montage_or_rate')
    logs = io.select_events(rows, 'sst', 'response_beta_erd', 'unix', {})
    io.alignment_qc(logs, rows, t, cfg)
    clean, filtered, roi, refs, _ = core.preprocess(raw, fs, names, cfg)
    labels = [names[i] for i in roi]
    if 'FCz' not in labels or len(roi) < cfg['min_roi_channels']:
        raise InputError('unusable_roi')
    src = core.select_ocular_source(filtered, fs, names, cfg, raw)
    if src.index is None:
        raise InputError('ocular_unavailable')
    screening = core.ocular_screen(clean, filtered, fs, names, roi, cfg, raw, src)
    trials = []
    for log, row in zip(logs, rows.itertuples()):
        rt = io.number(row.rt)
        if not log['eligible'] or log['reason'] or rt is None or not .1 <= rt <= 1.5:
            continue
        cue = row.stim_onset_unix_time / 1000
        if abs(log['event_sec']-cue-rt) > cfg['clock_residual_limit_sec']:
            continue
        log['event_sec'] = cue
        end = max(.4, rt+.1)
        spec = dict(epoch_sec=[-1.2, np.ceil((end+.7)*fs)/fs], cycles=7,
                    grid_hz=[10, 40, .5], baseline_sec=[-.5, -.2],
                    analysis_sec=[0, end], plot_sec=[-.5, end])
        ep, _, _ = core.epoch_data(clean, filtered, t, fs, names, roi, refs,
                                   [log], spec, cfg, raw, src, ocular_result=screening)
        if log['retained']:
            trials.append((ep[0, labels.index('FCz')], rt))
    result = estimate(suppression(trials) if trials else [])
    return dict(ocular=src.status, **result)


def pair(root, eeg, events):
    a, b = EEG.fullmatch(eeg.name), EVENT.fullmatch(events.name)
    if not a or not b or any(m['task'].lower() != 'sst' or m['phase'] != 'pre'
                             for m in (a, b)) or any(a[k] != b[k] for k in ('subject', 'session')):
        raise InputError('expected_matching_pre_sst')
    paths = dict(eeg=eeg, metadata=eeg.with_suffix('.info'), events=events)
    if 'EEG only mode' not in paths['metadata'].read_text():
        raise InputError('unconfirmed_eeg_only_recording')
    return dict(subject=a['subject'], session=a['session'], task='sst', phase='pre',
                run=a['run'], clock_domain='unix',
                sha256={k: io.sha256(v) for k, v in paths.items()},
                **{k: str(v.resolve().relative_to(root)) for k, v in paths.items()})


def review(root, job):
    rows = pd.read_csv(io.resolve(root, job['events']), dtype={'sst_run_token': str})
    required = {'sst_run_token', 'sst_phase', 'sst_complete', 'sst_planned_seconds',
                'run_start_unix_time', 'run_start_lsl_time', 'run_end_task_time', 'sst_segment', 'trialNumber',
                'subject_id', 'session_id', 'stim_onset_unix_time', 'stim_onset_lsl_time',
                'response_onset_unix_time', 'response_onset_lsl_time', 'rt', 'stop', 'go_correct'}
    if rows.empty or not required.issubset(rows) or rows[['subject_id', 'session_id']].isna().any().any():
        raise InputError('missing_checkpoint_metadata')
    token = rows.sst_run_token.iloc[0]
    start = rows.run_start_unix_time.iloc[0]/1000
    if not (re.fullmatch('[0-9a-f]{32}', str(token)) and rows.sst_run_token.eq(token).all()
            and rows.sst_phase.eq('pre-stim').all() and rows.sst_complete.eq(1).all()
            and rows.sst_planned_seconds.eq(450).all() and rows.run_end_task_time.ge(450).all()
            and rows.run_start_unix_time.nunique(dropna=False) == 1
            and np.array_equal(rows.trialNumber, np.arange(1, len(rows)+1))):
        raise InputError('invalid_or_incomplete_pre_run')
    cfg = json.loads(Path(__file__).with_name('rhythm_validation_config.json').read_text())['preprocessing']
    results = []
    for seconds in (300, 450):
        coverage = None
        try:
            raw, t, fs, names, d, _ = io.load_pair(root, job, cfg, nic_window=(start, start+seconds))
            coverage = round(min(1., (t[-1]-t[0]+1/fs)/seconds), 6)
            cue = d.stim_onset_unix_time/1000 - start
            if not np.isfinite(cue).all() or not (np.diff(cue) > 0).all() or cue.min() < 0:
                raise InputError('invalid_cue_clock')
            subset = d.loc[cue < seconds].copy()
            if (subset.empty or cue.loc[subset.index].max() < seconds-10
                    or cue.iloc[0] > 10 or np.any(np.diff(cue.loc[subset.index]) > 10)):
                raise InputError('incomplete_task_window')
            offset = subset.stim_onset_unix_time/1000 - subset.stim_onset_lsl_time
            elapsed_lsl = subset.stim_onset_lsl_time - subset.run_start_lsl_time
            if (not np.isfinite(offset).all() or not np.isfinite(elapsed_lsl).all()
                    or (offset-offset.median()).abs().max() > cfg['clock_residual_limit_sec']
                    or (cue.loc[subset.index]-elapsed_lsl).abs().max() > cfg['clock_residual_limit_sec']):
                raise InputError('invalid_cue_alignment')
            # Do not use responses after the cutoff, even for clock QC.
            subset = subset.loc[~(subset.response_onset_unix_time >= (start+seconds)*1000)]
            result = analyze(raw, t, fs, names, subset, cfg)
        except InputError as exc:
            result = dict(status=str(exc))
        results.append(dict(run_token=token, seconds=seconds, coverage=coverage, **result))
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--eeg', required=True, type=Path)
    parser.add_argument('--events', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        results = review(ROOT, pair(ROOT, args.eeg, args.events))
        base = ROOT / 'validation_outputs'
        base.mkdir(exist_ok=True)
        dest = Path(tempfile.mkdtemp(dir=base, prefix='sst_')) / 'checkpoints.csv'
        with dest.open('x', newline='', encoding='utf8') as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(results)
    except (OSError, ValueError, KeyError, TypeError):
        parser.error('Check the matching pre-SST CSV, NIC .easy and sibling .info in this checkout.')
    print(f'Blinded review saved under validation_outputs/{dest.parent.name}/checkpoints.csv')
    if any(r['status'] not in ('pass', 'review', 'insufficient_clean_go') for r in results):
        raise SystemExit('Incomplete review. Analyst should inspect checkpoint status.')


if __name__ == '__main__':
    main()
