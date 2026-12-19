"""Check distinctions between scientific QC, missing inputs and runner failures."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'code'))
import validate_rhythms as runner
from rhythm_validation_io import alignment_qc, InputError


@pytest.fixture
def batch(tmp_path, monkeypatch):
    job = dict(id='synthetic-bandit', subject='demo', session='1', task='bandit', phase='pre',
               run='01', clock_domain='lsl', sha256={})
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps(dict(schema='synthetic', jobs=[job])))

    fs = 100
    times = np.arange(3000) / fs
    names = ['F3', 'FCz', 'F4', 'P3', 'EXT', 'Fp1']
    raw = np.random.default_rng(3).normal(0, 2, (len(times), len(names)))
    trials = pd.DataFrame(dict(choice=[1], outcome=['win'], choice_onset_lsl_time=[11.],
                               feedback_onset_lsl_time=[12.]))
    monkeypatch.setattr(runner, 'load_pair', lambda *_: (raw, times, fs, names, trials, {}))

    def execute():
        out = runner.run(tmp_path, manifest, ROOT / 'code/rhythm_validation_config.json',
                         replay=False, output_name='review')
        all_rows = pd.read_csv(out.parent / 'output/ALL_review.csv')
        qc_rows = pd.read_csv(out / 'qc_summary.csv').set_index('estimand')
        counts = json.loads((out / 'completion.json').read_text())
        assert (all_rows.execution_status == 'MISSING').sum() == 8
        assert len(qc_rows) == 2
        assert counts['estimates'] == 2
        return out, qc_rows, counts

    return execute


def fail_plot(*args):
    raise RuntimeError('synthetic diagnostic failure')


def test_optional_outputs_cannot_mask_primary_results(batch, monkeypatch):
    for method in ('plot_channels', 'plot_result', 'theta_secondary'):
        monkeypatch.setattr(runner, method, fail_plot)
    _, rows, completion = batch()
    assert set(rows.execution_status) == {'FAIL'}
    assert rows.n_retained.tolist() == [1, 1]
    assert rows.warnings.str.contains('channel_plot_failed').all()
    assert rows.warnings.str.contains('spectrum_plot_failed').all()
    assert 'secondary_theta_failed' in rows.loc['feedback_theta_enhancement', 'warnings']
    assert completion['completed'] and completion['unexpected_errors'] == 0
    assert completion['warnings'][0].startswith('historical_fixture_failed')


def test_required_output_error_is_isolated_and_marks_run_incomplete(batch, monkeypatch):
    original = runner.write_json

    def fail_first_result(path, value):
        if path.name == 'result.json' and path.parent.name == 'response_beta_erd':
            raise OSError('synthetic write failure')
        original(path, value)

    monkeypatch.setattr(runner, 'write_json', fail_first_result)
    out, rows, completion = batch()
    first = rows.loc['response_beta_erd']
    assert first.execution_status == 'ERROR' and pd.isna(first.individualized_frequency_hz)
    assert 'synthetic write failure' in first.error_message
    assert rows.loc['feedback_theta_enhancement', 'execution_status'] == 'FAIL'
    assert not completion['completed'] and completion['unexpected_errors'] == 1
    all_rows = pd.read_csv(out.parent / 'output/ALL_review.csv')
    real = all_rows[all_rows.execution_status != 'MISSING'].set_index('estimand')
    pd.testing.assert_series_equal(rows.execution_status.sort_index(), real.execution_status.sort_index())


def test_eligible_trials_with_no_timestamps_are_an_input_error():
    with pytest.raises(InputError, match='missing_all_eligible_event_timestamps'):
        alignment_qc([dict(eligible=True, event_sec=None)], None, None, {})
    with pytest.raises(InputError, match='no_eligible_events'):
        alignment_qc([dict(eligible=False, event_sec=None)], None, None, {})
