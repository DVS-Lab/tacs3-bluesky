"""No device, condition key, Windows path, write callback or real participant file."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import protocol_generator as pg


def template(tag):
    channels = "".join(f"<Channel><index>{i}</index></Channel>" for i in range(1, 9))
    return (f"<ProtocolTemplates><Template><Step><stepType>{tag}</stepType>"
            "<rampUp>test</rampUp><rampDown>test</rampDown><rampSham>test</rampSham>"
            f"<stimulationSham>mock</stimulationSham>{channels}</Step></Template>"
            "</ProtocolTemplates>").encode()


TEMPLATES = {"active": template("mock-a"), "sham": template("mock-b")}
PINS = {key: sha256(value).hexdigest() for key, value in TEMPLATES.items()}
HASHES = {key: sha256(key.encode()).hexdigest() for key in ("eeg", "metadata", "events")}


def start(ctx, group="A", visit=1):
    req = ctx.begin("DEMO", visit, "20260101000000", HASHES, group, "test-review")
    return dict(schema="simulated-decision-v1", attempt=asdict(req), review_id="test-review",
                scope=["Bandit", "SST"],
                theta=dict(qc="passed", source="reviewed_peak", hz=5.5),
                beta=dict(qc="valid_no_peak", source="reviewed_fallback", hz=19))


@pytest.mark.parametrize("group,expected", zip("ABCDEF", ["sbt", "stb", "bts", "bst", "tsb", "tbs"]))
@pytest.mark.parametrize("visit", (1, 2, 3))
def test_all_routes_are_blind_and_write_nothing(group, expected, visit, tmp_path, monkeypatch):
    ctx = pg.Rehearsal()
    seen = []
    original = ctx._check_slot

    def record(folder, req, task, run, mode, decision):
        seen.append((task, run, mode[0]))
        original(folder, req, task, run, mode, decision)

    monkeypatch.setattr(ctx, "_check_slot", record)
    payload = json.dumps(start(ctx, group, visit))
    assert ctx.check(payload, TEMPLATES, PINS, tmp_path) == pg.CHECKED
    assert seen == [(task, run, expected[visit-1]) for task in ("Bandit", "SST") for run in (1, 2)]
    assert ctx.check(payload, TEMPLATES, PINS, tmp_path) == pg.BLOCKED
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("path,value", [
    ("schema", "bandit-beta-research-v1"), ("scope", ["Bandit"]), ("review_id", "different"),
    ("attempt.subject", "X"), ("attempt.visit", True), ("attempt.visit", 3),
    ("attempt.acquisition", "20260101000001"), ("attempt.eeg_sha256", "0"*64),
    ("attempt.events_sha256", "0"*64), ("attempt.metadata_sha256", "0"*64),
    ("attempt.token", "old"), ("theta.qc", "failed_qc"), ("theta.qc", "valid_no_peak"),
    ("theta.hz", 4), ("theta.hz", 8), ("theta.hz", True), ("theta.hz", None),
    ("beta.hz", 13), ("beta.hz", 30), ("beta.hz", 35), ("beta.hz", float("nan")),
    ("beta.hz", float("inf")), ("beta.hz", "19"), ("beta.qc", "invalid_input"),
    ("beta.qc", "insufficient_trials"), ("beta.qc", "processing_error"),
    ("beta.qc", "review_required"), ("beta.source", "research_candidate"),
    ("beta.source", "reviewed_peak"), ("beta", {}), ("beta.unverified", True)
])
def test_reject_on_every_assignment_including_sham(path, value, tmp_path):
    ctx = pg.Rehearsal()
    for group in "ACE":
        record = start(ctx, group)
        obj = record
        for key in path.split(".")[:-1]:
            obj = obj[key]
        obj[path.split(".")[-1]] = value
        assert ctx.check(json.dumps(record), TEMPLATES, PINS, tmp_path) == pg.BLOCKED
    assert not list(tmp_path.iterdir())


def test_stale_failed_retry_and_expiry(tmp_path, monkeypatch):
    ctx = pg.Rehearsal()
    old = json.dumps(start(ctx))
    start(ctx)
    assert ctx.check(old, TEMPLATES, PINS, tmp_path) == pg.BLOCKED
    old = json.dumps(start(ctx))
    with pytest.raises(ValueError):
        start(ctx, visit=0)
    assert ctx.check(old, TEMPLATES, PINS, tmp_path) == pg.BLOCKED
    record = start(ctx)
    monkeypatch.setattr(pg, "monotonic", lambda: 1e20)
    assert ctx.check(json.dumps(record), TEMPLATES, PINS, tmp_path) == pg.BLOCKED
    assert not list(tmp_path.iterdir())


def test_never_parse_text_or_partial_or_duplicate_fields(tmp_path):
    ctx = pg.Rehearsal()
    for value in ("", "{}", "Beta stimulation frequency: 19 Hz", '{"theta":1,"theta":2}', None):
        start(ctx)
        assert ctx.check(value, TEMPLATES, PINS, tmp_path) == pg.BLOCKED
    record = json.dumps(start(ctx)).replace('"hz": 19', '"hz": 21, "hz": 19')
    assert ctx.check(record, TEMPLATES, PINS, tmp_path) == pg.BLOCKED
    assert ctx.private_reason == "duplicate field"
    for entry in (pg.extract_frequency_values, pg.create_protocol):
        with pytest.raises(RuntimeError, match="No protocols written"):
            entry("DEMO", 1)
    assert not list(tmp_path.iterdir())


def test_third_slot_failure_does_not_retain_success(tmp_path, monkeypatch):
    ctx = pg.Rehearsal()
    assert ctx.check(json.dumps(start(ctx)), TEMPLATES, PINS, tmp_path) == pg.CHECKED
    calls = []

    def fail(*args):
        calls.append(args)
        if len(calls) == 3:
            raise OSError("private template path")

    monkeypatch.setattr(ctx, "_check_slot", fail)
    pending = start(ctx)
    assert ctx.message == pg.BLOCKED
    assert ctx.check(json.dumps(pending), TEMPLATES, PINS, tmp_path) == pg.BLOCKED
    assert len(calls) == 3 and ctx.private_reason not in ctx.message
    assert not list(tmp_path.iterdir())


def test_template_drift_and_collisions(tmp_path):
    ctx = pg.Rehearsal()
    changed = dict(TEMPLATES, active=template("changed"))
    assert ctx.check(json.dumps(start(ctx)), changed, PINS, tmp_path) == pg.BLOCKED
    old = tmp_path / "DEMO_visit1_SST_run2.neprot"
    old.write_text("sentinel")
    assert ctx.check(json.dumps(start(ctx)), TEMPLATES, PINS, tmp_path) == pg.BLOCKED
    assert list(tmp_path.iterdir()) == [old] and old.read_text() == "sentinel"


def test_archived_templates_are_read_only():
    # Regression fingerprints from the reviewed snapshot. No device interpretation.
    directory = ROOT / "stimulation/protocols"
    for name, pin in [
        ("PROTOCOL_TEMPLATE.neprot", "cdcdf13fb351eca62b86f52cca8de4c7f8e539c735865a1a50aa560762d485e9"),
        ("PROTOCOL_SHAM_TEMPLATE.neprot", "085da890da6bced1140fbbedba9bcf6c9d4357e0e923e9d71ca225608220e6c9"),
    ]:
        path = directory / name
        original = path.read_bytes()
        fields = pg.inspect_template(original, pin)
        assert {"stepType", "rampSham", "stimulationSham"} <= fields.keys()
        assert path.read_bytes() == original


def test_research_record_cannot_be_reused(tmp_path):
    import beta_review
    ctx = pg.Rehearsal()
    req = start(ctx)
    payload = dict(req, schema=beta_review.VERSION, export_allowed=False)
    assert ctx.check(json.dumps(payload), TEMPLATES, PINS, tmp_path) == pg.BLOCKED
    assert not list(tmp_path.iterdir())
