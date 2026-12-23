"""Research-only replay. No assignments or participant outputs."""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import beta_review as review


def job():
    return dict(subject="X01", session="1", run="20261001090000", id="test",
                task="bandit", phase="pre", event_unit="ms", clock_domain="unix",
                eeg="20261001090000_X01-1_Bandit_pre-stim.easy",
                metadata="20261001090000_X01-1_Bandit_pre-stim.info",
                events="sub-X01-1_task-bandit_pre-stim_2026-10-01_08-59-59.csv")


@pytest.mark.parametrize("field,bad", [
    ("subject", "X02"), ("phase", "post"), ("task", "sst"), ("session", "2"),
    ("metadata", "other.info"), ("run", "20261001100000"), ("event_unit", "s"),
    ("events", "sub-X01-1_task-bandit_post-stim_2026-10-01_08-59-59.csv"),
    ("events", "sub-X01-1_task-bandit_pre-stim_2026-10-02_08-59-59.csv"),
    ("events", None), ("missing_reason", "ambiguous_behavior"),
])
def test_explicit_pre_identity(field, bad):
    review.check_pair(job())
    with pytest.raises(review.io.InputError):
        review.check_pair(dict(job(), **{field: bad}))


def test_recovery_signed_power_and_counts():
    rng = np.random.default_rng(524)
    t = np.arange(1850) / 500 - 1.6
    wins = np.arange(28) % 2 == 0
    ep = rng.normal(size=(28, len(t)))
    ep[wins] += np.cos(2*np.pi*26*t) * ((t > .16) & (t < .54))
    a = review.feedback_summary(ep, wins)
    b = review.feedback_summary(ep, ~wins)
    assert abs(a["full"]["hz"] - 26) <= 2
    np.testing.assert_allclose(a["contrast_db"], -np.array(b["contrast_db"]))
    assert a["counts_win_loss"] == [[14, 14], [7, 7], [7, 7]]
    assert review.feedback_summary(ep[:19], wins[:19])["status"] == "insufficient_trials"
    assert review.feedback_summary(ep, np.ones(len(ep), bool))["status"] == "insufficient_trials"


def test_flags_and_abstention(monkeypatch):
    s = np.zeros((3, len(review.GRID)))
    monkeypatch.setattr(review, "reward_spectra", lambda *_: (np.ones((3, 2)), s))
    assert review.feedback_summary(None, [])["status"] == "no_positive_contrast"
    s[0, 0] = s[1, 1] = s[2, -2] = 1
    a = review.feedback_summary(None, [])
    assert a["status"] == "review_required"
    assert a["flags"] == ["boundary", "split_disagreement"]
    s[:, 12] = 2
    assert review.feedback_summary(None, [])["status"] == "research_candidate"


def test_batch_isolation_and_restarts(tmp_path, monkeypatch):
    (tmp_path / "code").mkdir()
    (tmp_path / "code/rhythm_validation_config.json").write_text('{"preprocessing": {}}')
    manifest = tmp_path / "mock.json"
    jobs = [job(), dict(job(), id="restart"), dict(job(), id="bad", subject="X02"),
            dict(job(), id="ok", subject="X03"), dict(job(), id="ignore", phase="post")]
    manifest.write_text(json.dumps(dict(schema="rhythm-input-manifest-v1", jobs=jobs)))

    def mock(root, entry, cfg):
        if entry["id"] == "bad":
            raise RuntimeError("simulated processing failure")
        return {"status": "failed_qc"}

    monkeypatch.setattr(review, "analyze", mock)
    path, result = review.run(tmp_path, manifest)
    second, other = review.run(tmp_path, manifest)
    assert path != second and result["attempt"] != other["attempt"]
    assert not result["completed"] and not result["export_allowed"]
    rows = list(map(json.loads, (path / "research.jsonl").read_text().splitlines()))
    assert [r["status"] for r in rows] == ["invalid_input"]*2 + ["processing_error", "failed_qc"]
    assert rows[0]["reason"] == rows[1]["reason"] == "ambiguous_restart"
    assert all(r["export_allowed"] is False for r in rows)


def test_archived_pilot_both_estimators():
    manifest = json.loads((ROOT / "validation/pilot_manifest.json").read_text())
    j, = [j for j in manifest["jobs"] if j["subject"] == "10034" and
          j["phase"] == "pre" and j["task"] == "bandit"]
    cfg = json.loads((ROOT / "code/rhythm_validation_config.json").read_text())
    row = review.analyze(ROOT, j, cfg["preprocessing"])
    assert row["choice"]["full"]["boundary"] and row["choice"]["full"]["nonnegative"]
    assert row["choice"]["full"]["hz"] == 13
    assert row["reward"]["full"]["hz"] == 22
    assert row["reward"]["full"]["db"] == pytest.approx(1.266838, abs=.0001)
    assert row["status"] == "review_required"


def test_zero_overlap_fails_before_calculation(monkeypatch):
    import pandas as pd
    rows = pd.DataFrame(dict(subject_id=["X01"], session_id=["1"], run=["X01-1"],
                             choice=[1], outcome=["win"], choice_onset_unix_time=[1700000100000],
                             feedback_onset_unix_time=[1700000100500]))
    channels = ["F3", "Fp1", "FCz", "FT7", "F4", "P4", "P3", "EXT"]
    monkeypatch.setattr(review.io, "load_pair", lambda *_: (
        np.zeros((500, 8)), 1700000000 + np.arange(500)/500, 500, channels, rows, {}))
    with pytest.raises(review.io.InputError, match="overlap_below_threshold"):
        review.analyze(ROOT, job(), {"min_event_overlap_fraction": .8})


def test_archived_text_and_research_records_blocked_offline(tmp_path):
    """Optionally replay every archived text file and private run, without logging IDs."""
    import protocol_generator as pg
    reports = list((ROOT / "stimulation/calculated-theta-beta").glob("*_pre-stim_theta-beta.txt"))
    payloads = [p.read_bytes() for p in reports]
    for file in (ROOT / "validation_outputs").glob("beta_review_*/research.jsonl"):
        payloads.extend(file.read_bytes().splitlines())
    if not payloads:
        pytest.skip("full private replay needs a local study checkout")
    ctx = pg.Rehearsal()
    hashes = {name: "f"*64 for name in ("eeg", "events", "metadata")}
    for item in payloads:
        for group in pg.COUNTERBALANCE:
            for visit in (1, 2, 3):
                ctx.begin("DEMO", visit, "20260101000000", hashes, group, "test")
                # Ensure rejection by the contract itself, before any template check.
                assert ctx.check(item, {}, {}, tmp_path) == pg.BLOCKED
                assert ctx.private_reason != "template set"
    assert not list(tmp_path.iterdir())
