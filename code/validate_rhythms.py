#!/usr/bin/env python3
"""Reproducible offline pilot validation. Never generates stimulation protocols."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import traceback
import sys

import numpy as np
import pandas as pd

import build_rhythm_manifest as inventory
from rhythm_validation_io import InputError, alignment_qc, load_pair, resolve, select_events, sha256, validate_identity
from rhythm_validation_core import POWER_NORMALIZATION, estimate, preprocess, preview
from rhythm_validation_report import (initialize_subject_results, legacy_replay, plot_channels, plot_result,
                                     summarize, task_estimands, theta_secondary, write_json, write_subject_csv)

ROOT = Path(__file__).resolve().parents[1]


def create_output(root, requested=None):
    # All runs confined to a dedicated derived directory, always exclusive creation.
    base = root / 'validation_outputs'
    name = requested or datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    if Path(name).name != name or name in {'.', '..'}:
        raise InputError('output_name_must_be_a_single_directory_name')
    out = base / name
    out.mkdir(parents=True, exist_ok=False)
    return out


def fixture_values(root):
    frame = pd.read_csv(root/'validation/historical_beta_fixture.csv',dtype={'subject':str})
    return {(r.subject,r.task,r.phase):None if pd.isna(r.frequency_hz) else float(r.frequency_hz) for r in frame.itertuples()}



def mark_error(row, exc):
    traceback.print_exception(type(exc), exc, exc.__traceback__)
    row.update(execution_status='ERROR', qc='FAIL', reliable=False,
               status='analysis_error', analysis_limiting_stage='unexpected_analysis_error',
               candidate_hz=None, individualized_frequency_hz=None, approved_stimulation_frequency_hz=None,
               error_message=f'{type(exc).__name__}: {exc}', failure_reasons=['unexpected_analysis_error'])


def optional_diagnostic(warnings, name, function, *args):
    """Record a failed diagnostic without losing the primary estimate."""
    try:
        return function(*args)
    except Exception as exc:
        warning = f'{name}_failed: {type(exc).__name__}: {exc}'
        warnings.append(warning)
        print(warning, flush=True)
        return None


def evaluate_estimand(job, estimand, cfg, cfg_hash, recording_out, replay_result,
                      recording_warnings, failure, inputs):
    spec = cfg['estimands'][estimand]

    result = {k: job[k] for k in ('subject', 'session', 'task', 'phase', 'run')}
    result.update(recording_id=job['id'], estimand=estimand, analysis_version=cfg['analysis_version'],
                  config_sha256=cfg_hash, power_normalization=POWER_NORMALIZATION,
                  input_paths={k: job.get(k) for k in ('eeg', 'events', 'metadata')},
                  input_sha256=job['sha256'], intended_use='offline_validation_only',
                  approved_stimulation_frequency_hz=None,
                  legacy_reproduction=replay_result if estimand == 'response_beta_erd' else [])
    dest = recording_out / estimand
    dest.mkdir()
    logs = []

    try:
        if failure is not None:
            raise failure
        (raw, t, fs, names, rows, clocks), (clean, filtered, roi, refs, channel_qc) = inputs
        result['timestamp_diagnostics'] = clocks
        logs = select_events(rows, job['task'], estimand, job['clock_domain'], job)
        result['timestamp_diagnostics'] = {**clocks, **alignment_qc(logs, rows, t, cfg['preprocessing'])}
        assessed, arrays, epochs, times = estimate(clean, filtered, t, fs, names, roi, refs, logs,
                                                    spec, cfg, raw=raw)
        result.update(assessed)
        result['warnings'] += [
            'software_timestamp_latency_unvalidated',
            'sparse_frontal_montage_not_motor_cortex'
        ]

        result['warnings'] += sorted({
            x['warning']
            for x in logs
            if x.get('warning')
        })

        result['warnings'].append(
            'EOG_artifact_thresholds_provisional_not_manual_blink_validation'
        )

        optional_diagnostic(result['warnings'], 'spectrum_plot', plot_result, dest, result, arrays, spec)

        pd.DataFrame({
            'frequency_hz': arrays['freqs'],
            'change_db': arrays['trials'].mean(0) if len(epochs) else np.nan,
            'baseline_power_uv2': arrays['base'].mean(0) if len(epochs) else np.nan,
            'analysis_power_uv2': arrays['active'].mean(0) if len(epochs) else np.nan,
        }).to_csv(dest / 'spectrum.csv', index=False)
        pd.DataFrame({
            'frequency_hz': arrays['psd_freqs'],
            'power_uv2_per_hz': arrays['psds'].mean(0) if len(epochs) else np.nan,
        }).to_csv(dest / 'carrier_spectrum.csv', index=False)

        if estimand == 'feedback_theta_enhancement':
            result['secondary_theta'] = optional_diagnostic(
                result['warnings'], 'secondary_theta', theta_secondary, epochs, times, fs,
                clean, names, channel_qc, cfg['theta_secondary'])

    except InputError as exc:
        result['timestamp_diagnostics'] = {
            **result.get('timestamp_diagnostics', {}),
            **exc.diagnostics
        }

        result.update(
            reliable=False,
            qc='FAIL',
            status='unreliable_no_individualized_frequency',
            candidate_hz=None,
            individualized_frequency_hz=None,
            effect_db=None,
            fallback_option_hz=spec['fallback_option_hz'],
            n_eligible=sum(x['eligible'] for x in logs),
            n_retained=0,
            retention_fraction=0,
            failure_reasons=[str(exc)],
            warnings=[]
        )

        for log in logs:
            if log['eligible']:
                log['reason'] = str(exc)

    if not result.get('estimator'):
        result['analysis_limiting_stage'] = (
            'too_few_eligible_trials_before_artifact_screening'
            if result['failure_reasons'] == ['no_eligible_events']
            else 'input_or_timing_unresolved'
        )

    elif result['n_eligible'] < cfg['reliability']['min_epochs']:
        result['analysis_limiting_stage'] = (
            'too_few_eligible_trials_before_artifact_screening'
        )

    elif 'ocular_screen_unavailable' in result.get('data_adequacy_reasons', []):
        result['analysis_limiting_stage'] = 'ocular_screen_unavailable'

    elif result.get('data_adequacy_reasons'):
        result['analysis_limiting_stage'] = (
            'channel_or_retained_trial_yield_limited'
        )

    else:
        result['analysis_limiting_stage'] = (
            'candidate_passes_provisional_checks'
            if result['reliable']
            else 'no_qualified_task_related_carrier'
        )

    result['warnings'].extend(recording_warnings)

    if failure:
        execution_status = 'ERROR'
        result['error_message'] = str(failure)

    elif result.get('analysis_limiting_stage') == 'input_or_timing_unresolved':
        execution_status = 'ERROR'
        result['error_message'] = '; '.join(
            result.get('failure_reasons', [])
        )

    elif result.get('reliable'):
        execution_status = 'PASS'

    else:
        execution_status = 'FAIL'

    result['execution_status'] = execution_status

    if logs:
        pd.DataFrame(logs).to_csv(
            dest / 'events.csv',
            index=False
        )

    write_json(
        dest / 'recommendation_preview.json',
        preview(result)
    )

    write_json(dest / 'result.json', result)

    print(
        f"  {estimand}: {execution_status} "
        f"{result['n_retained']}/{result['n_eligible']} "
        f"{','.join(result['failure_reasons'])}",
        flush=True
    )
    return result


def run(root, manifest_path, config_path, subject=None, output_name=None, replay=True):
    cfg = json.loads(config_path.read_text())
    manifest = json.loads(manifest_path.read_text())

    jobs = [
        j for j in manifest['jobs']
        if subject is None or j['subject'] == subject
    ]

    if not jobs:
        raise InputError('no_recordings_for_subject')

    ids = [j['id'] for j in jobs]

    if len(ids) != len(set(ids)):
        raise InputError('duplicate_manifest_recording_id')

    if any(not name or Path(name).name != name or name in {'.', '..'} for name in ids):
        raise InputError('recording_id_must_be_a_single_directory_name')
    out = create_output(root, output_name)

    # Initialize cumulative subject results CSV.
    subject_rows = initialize_subject_results(jobs)

    csv_prefix = subject if subject is not None else 'ALL'

    subject_csv = (
        root
        / 'validation_outputs'
        / 'output'
        / f'{csv_prefix}_{out.name}.csv'
    )

    write_subject_csv(subject_csv, subject_rows)

    print(
        f'Subject results CSV: {subject_csv}',
        flush=True
    )

    os.environ.setdefault('MPLCONFIGDIR', str(out / 'mpl_cache'))

    write_json(out / 'config.json', cfg)
    write_json(
        out / 'manifest.json',
        dict(schema=manifest['schema'], jobs=jobs)
    )

    cfg_hash = sha256(config_path)

    try:
        git_sha = inventory.git_output(
            root, 'rev-parse', 'HEAD'
        ).decode('ascii').strip()

    except (OSError, ValueError):
        git_sha = None

    code_hashes = {
        p.name: sha256(p)
        for p in sorted((root / 'code').glob('*validation*.py'))
    }

    code_hashes['validate_rhythms.py'] = sha256(Path(__file__))
    code_hashes['build_rhythm_manifest.py'] = sha256(
        Path(inventory.__file__)
    )

    provenance = dict(
        created_at=datetime.now(timezone.utc).isoformat(),
        python=platform.python_version(),
        platform=platform.platform(),
        git_commit=git_sha,
        source_sha256=code_hashes,
        config_sha256=cfg_hash,
        manifest_sha256=sha256(manifest_path),
        packages={
            p: importlib.metadata.version(p)
            for p in [
                'numpy',
                'scipy',
                'pandas',
                'matplotlib',
                'specparam'
            ]
        }
    )

    write_json(out / 'provenance.json', provenance)

    run_warnings = []
    unexpected_errors = 0

    for job in jobs:
        try:
            print(job['id'], flush=True)

            recording_out = out / job['id']
            recording_out.mkdir()

            replay_result = []
            recording_warnings = []

            # Historical replays are separate from corrected
            # inputs and never authorize them.
            if replay and job.get('eeg') and job.get('events'):
                try:
                    for key in ('eeg', 'events'):
                        if (
                            sha256(resolve(root, job[key]))
                            != job['sha256'][key]
                        ):
                            raise InputError(f'{key}_hash_mismatch')

                    behavior = pd.read_csv(
                        root / job['events'],
                        sep='\t' if job['events'].endswith('.tsv') else ','
                    )

                    validate_identity(job, behavior)
                    replay_result = legacy_replay(root, job)

                except Exception as exc:
                    replay_result = [dict(error=str(exc))]
                    recording_warnings.append(f'legacy_replay_failed: {type(exc).__name__}: {exc}')

                write_json(
                    recording_out / 'legacy_reproduction.json',
                    replay_result
                )

            failure = None
            inputs = None

            try:
                pair = load_pair(root, job, cfg['preprocessing'])
                raw, _, fs, names, _, _ = pair
                processed = preprocess(raw, fs, names, cfg['preprocessing'])
                inputs = pair, processed
                channel_qc = processed[-1]

                write_json(
                    recording_out / 'channels.json',
                    channel_qc
                )

                optional_diagnostic(recording_warnings, 'channel_plot', plot_channels, recording_out, channel_qc)

            except InputError as exc:
                failure = exc

            for estimand in task_estimands(job['task']):
                csv_key = (job['id'], estimand)

                subject_rows[csv_key]['execution_status'] = 'RUNNING'

                write_subject_csv(
                    subject_csv,
                    subject_rows
                )
                try:
                    subject_rows[csv_key].update(evaluate_estimand(
                        job, estimand, cfg, cfg_hash, recording_out, replay_result,
                        recording_warnings, failure, inputs))
                except Exception as exc:
                    unexpected_errors += 1
                    mark_error(subject_rows[csv_key], exc)

                write_subject_csv(subject_csv, subject_rows)

        except Exception as exc:
            unexpected_errors += 1
            for key, row in subject_rows.items():
                if key[0] == job['id'] and row['execution_status'] in ('NOT_RUN', 'RUNNING'):
                    mark_error(row, exc)

            write_subject_csv(subject_csv, subject_rows)

    results = [r for r in subject_rows.values() if r['execution_status'] != 'MISSING']
    fixture = optional_diagnostic(run_warnings, 'historical_fixture', fixture_values, root)
    summarize(out, results, fixture or {})
    counts = Counter(row['execution_status'] for row in subject_rows.values())
    write_json(
        out / 'completion.json',
        dict(
            completed=not unexpected_errors and len(results) == counts['PASS'] + counts['FAIL'] + counts['ERROR'],
            recordings=len(jobs),
            estimates=len(results),
            passing_estimates=counts['PASS'],
            execution_counts=dict(counts),
            unexpected_errors=unexpected_errors,
            warnings=run_warnings,
        )
    )

    print(f'Outputs: {out}', flush=True)

    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--subject',help='One participant, e.g. 10034; omit for all pilot recordings')
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument('--manifest', type=Path, default=ROOT/'validation/pilot_manifest.json')
    inputs.add_argument('--from-checkout', action='store_true',
                        help='Build a fresh inventory from HEAD and validate it in one run')
    parser.add_argument('--config',type=Path,default=ROOT/'code/rhythm_validation_config.json')
    parser.add_argument('--output-name',help='Optional NEW directory name within validation_outputs')
    parser.add_argument('--skip-legacy',action='store_true',help='Skip historical replay; revised analysis unchanged')

    # Interactive mode when launched without command-line arguments.
    if len(sys.argv) == 1:
        print("\n=== EEG Rhythm Validation ===")
        print("Enter a participant ID or ALL to analyze everyone.")

        subject = input("Participant ID: ").strip()

        while not subject:
            subject = input("Please enter a participant ID or ALL: ").strip()

        arguments = ['--from-checkout', '--skip-legacy']

        if subject.upper() != 'ALL':
            arguments.extend(['--subject', subject])

        args = parser.parse_args(arguments)

    else:
        args = parser.parse_args()


    try:
        manifest = inventory.build_inventory(ROOT) if args.from_checkout else args.manifest.resolve()
        out = run(ROOT, manifest, args.config.resolve(), args.subject, args.output_name, not args.skip_legacy)
        print(f'Review: {out / "qc_summary.csv"}')
        if not json.loads((out / 'completion.json').read_text())['completed']:
            parser.exit(1, f'Incomplete analysis. See {out / "completion.json"} and the ERROR rows.\n')
    except (ValueError, OSError) as exc:
        parser.exit(2, f'Input error: {exc}\n')


if __name__=='__main__':main()
