"""Run the presentation loop without PsychoPy, LSL or a device."""
from pathlib import Path
import json
import sys
from types import SimpleNamespace as NS
from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'code'))
import sst_eeg as task
import sst_checkpoints as sc


def simulate(monkeypatch, tmp_path, phase, abort=False):
    cfg = json.loads((ROOT/'code/config.json').read_text())
    cfg['stimulation']['lsl']['enabled'] = False
    cfg['sst']['target_trials'] = 2
    args = NS(test_mode=False, auto_respond=False, duration_minutes=None, screen=0,
              windowed=True, localizer=True)
    now = [1800000000.]
    pages = []

    def wait(n):
        now[0] += n

    def choose(info, **kwargs):
        info.update({'Subject ID': 'X01', 'Session Number': '1', 'Run': phase})
        return NS(OK=True)

    def keys(**kwargs):
        if 'timeStamped' in kwargs:
            wait(.4)
            return [('z' if abort and now[0] > 1800000030 else '1', .4)]
        return ['equal']

    def text(*args, **kwargs):
        pages.append(kwargs['text'])
        return MagicMock()

    monkeypatch.setattr(task, 'PSYCHOPY_AVAILABLE', True)
    monkeypatch.setattr(task, 'time', NS(time=lambda: now[0]))
    monkeypatch.setattr(task, 'gui', NS(DlgFromDict=choose))
    monkeypatch.setattr(task, 'visual', NS(Window=MagicMock(), ImageStim=MagicMock(), TextStim=text))
    monkeypatch.setattr(task, 'event', NS(getKeys=keys, waitKeys=MagicMock()))
    monkeypatch.setattr(task, 'core', NS(wait=wait, Clock=lambda: NS(getTime=lambda: 0)))
    monkeypatch.setattr(task, 'random', NS(choice=lambda x: x[0], random=lambda: .99,
                                           uniform=lambda a, b: (a+b)/2))
    monkeypatch.setattr(task, 'TaskMarkerLogger', lambda *a, **kw:
                        NS(events=[], send=lambda *a: now[0]-1700000000))
    test = task.SSTTask(cfg, args)

    monkeypatch.setattr(task, '__file__', str(tmp_path/'code'/'sst_eeg.py'))
    monkeypatch.setattr(test, '_start_eeg_recording_if_requested', lambda: None)
    monkeypatch.setattr(test, '_stop_eeg_recording', lambda: None)
    test.run()
    assert task.BLINK_PAGE in pages
    path = test.pre_stimulation_response_path
    assert path.parent == tmp_path/'stimulation'/'pre-stimulation-participant-responses'
    assert test.visit_phase in test.marker_log_path.name
    assert test.visit_phase in test.eeg_summary_path.name
    return path


@pytest.mark.parametrize('phase,length', [('Beginning of visit', 450), ('End of visit', 450)])
def test_task(monkeypatch, tmp_path, phase, length):
    path = simulate(monkeypatch, tmp_path, phase)
    d = pd.read_csv(path)
    assert (d.sst_complete == 1).all() and (d.sst_planned_seconds == length).all()
    assert length <= d.run_end_task_time.iloc[0] < length+7
    t = (d.stim_onset_unix_time-d.run_start_unix_time)/1000
    assert (t < length).all() and (d.sst_segment.eq('matched') == (t < 300)).all()
    assert (d.sst_segment.eq('extension') == (t >= 300)).all()
    assert t.max() > 440
    if phase == 'End of visit':
        assert d.sst_phase.eq('post-stim').all()
        with pytest.raises(sc.InputError, match='invalid_or_incomplete_pre_run'):
            sc.review(tmp_path, dict(events=str(path.relative_to(tmp_path))))
        with pytest.raises(sc.InputError):
            sc.pair(tmp_path, tmp_path/'20270101120000_X01-1_SST_pre-stim.easy', path)


def test_abort(monkeypatch, tmp_path):
    path = simulate(monkeypatch, tmp_path, 'Beginning of visit', True)
    assert pd.read_csv(path).sst_complete.eq(0).all()
    with pytest.raises(sc.InputError, match='incomplete'):
        sc.review(tmp_path, dict(events=str(path.relative_to(tmp_path))))


def test_end_to_end(monkeypatch, tmp_path, capsys):
    events = simulate(monkeypatch, tmp_path, 'Beginning of visit')
    d = pd.read_csv(events)
    eeg = tmp_path/'20270101120000_X01-1_SST_pre-stim.easy'
    n = 450*500
    data = np.zeros((n, 13), dtype=np.int64)
    data[:, -1] = 1800000000000 + 2*np.arange(n)
    data[:, :8] = np.random.default_rng(3).normal(0, 1500, (n, 8))
    for cue in d.stim_onset_unix_time:
        offset = round((cue-1800000000000)/2)
        data[offset-320:offset, 2] += (12000*np.sin(2*np.pi*20*np.arange(320)/500)).astype(int)
    names = 'F3 Fp1 FCz FT7 F4 P4 P3 EXT'.split()
    eeg.with_suffix('.info').write_text(
        'Device class: STARSTIM (EEG only mode)\nEEG sampling rate: 500\nEEG units: nV\n(firstEEGtimestamp): 1800000000000\n'
        + ''.join(f'Channel {i+1}: {name}\n' for i, name in enumerate(names)))
    np.savetxt(eeg, data, fmt='%d')
    capsys.readouterr()
    monkeypatch.setattr(sc, 'ROOT', tmp_path)
    sc.main(['--events', str(events), '--eeg', str(eeg)])
    out = next(tmp_path.glob('validation_outputs/sst_*/checkpoints.csv'))
    assert 'X01' not in out.read_text() + capsys.readouterr().out
    result = pd.read_csv(out)
    assert list(result.columns) == sc.COLUMNS
    assert list(result.seconds) == [300, 450]
    assert result.run_token.eq(d.sst_run_token[0]).all()
    assert result.clean_go[1] > result.clean_go[0] > 40
    assert result.beta_hz.between(18, 22).all(), result.to_string()
    data[150000:, 2] = 0
    np.savetxt(eeg, data, fmt='%d')
    first, later = sc.review(tmp_path, sc.pair(tmp_path, eeg, events))
    assert first['support'] == pytest.approx(result.support[0])
    assert first['suppression_db'] == pytest.approx(result.suppression_db[0], abs=1e-12)
    assert later['status'] == 'unusable_roi'
    data[160000, -2] = 255
    np.savetxt(eeg, data, fmt='%d')
    a, b = sc.review(tmp_path, sc.pair(tmp_path, eeg, events))
    assert a['beta_hz'] == result.beta_hz[0]
    assert a['suppression_db'] == pytest.approx(result.suppression_db[0], abs=1e-12)
    assert b['status'] == 'nic_packet_loss_marker' and 'beta_hz' not in b
    np.savetxt(eeg, data[:150000], fmt='%d')
    assert sc.review(tmp_path, sc.pair(tmp_path, eeg, events))[1]['status'] == 'incomplete_nic_window'


def test_no_forced_peak():
    assert sc.estimate(np.zeros((19, 61)))['status'] == 'insufficient_clean_go'
    assert sc.estimate(np.ones((30, 61)))['beta_hz'] is None
    assert sc.estimate(np.tile(-abs(sc.GRID-13)+2, (30, 1)))['beta_hz'] is None


def test_recording_templates():
    import xml.etree.ElementTree as ET
    for phase, seconds in task.SST_SECONDS.items():
        path = ROOT/'stimulation/protocols'/f'TACS3_sst_{phase}.neprot'
        step, = ET.parse(path).findall('.//Step')
        assert int(step.findtext('stimulationTime')) == seconds
        assert step.findtext('waveForm') == 'NO_WAVEFORM'
        assert step.findtext('stepType') == '7'
        channels = step.findall('Channel')
        assert len(channels) == 8
        for channel in channels:
            assert channel.findtext('electrodeType') == '1'
            for field in ('atacsValue', 'atdcsValue', 'atrnsValue'):
                assert float(channel.findtext(field)) == 0
