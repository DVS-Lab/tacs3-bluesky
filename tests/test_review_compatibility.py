"""Exercise the descriptive fit separately from primary carrier acceptance."""
from pathlib import Path
import json
import sys
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import validate_local_rhythms as local
from rhythm_validation_report import theta_secondary
from rhythm_validation_carrier import locate

CONFIG = json.loads((ROOT / "code/rhythm_validation_config.json").read_text())


def secondary(hz):
    t = np.arange(-1000, 1100) / 500
    epochs = np.random.default_rng(30).normal(size=(48, 2, len(t))) + 1.5 * np.sin(2 * np.pi * hz * t)
    result = theta_secondary(epochs, t, 500, np.zeros((1000, 1)), ["F3"],
                             {"F3": {"bad": False}}, CONFIG["theta_secondary"])
    json.dumps(result, allow_nan=False)
    return result["feedback_specparam"]


def test_installed_specparam_fit_and_outside_band():
    peak = secondary(6)
    assert peak["candidate_hz"] == pytest.approx(6, abs=.15)
    assert 0 < peak["r_squared"] <= 1
    assert secondary(10)["candidate_hz"] is None


@pytest.mark.parametrize("peaks, expected", [
    ([], None), ([[4, 5, 1], [8, 6, 1]], None),
    ([[3, 9, 1], [5, 1, 1], [6, 2, 1], [10, 8, 1]], 6),
])
def test_new_api_fits_full_range_and_filters_interior(monkeypatch, peaks, expected):
    class Fit:
        def __init__(self, **kwargs):
            self.results = SimpleNamespace(
                params=SimpleNamespace(periodic=SimpleNamespace(params=peaks)),
                metrics=SimpleNamespace(results={"gof_rsquared": .91}))

        def fit(self, freqs, psd, fit_range):
            assert fit_range == [2, 40]

    monkeypatch.setattr("specparam.SpectralModel", Fit)
    result = secondary(6)
    assert result["candidate_hz"] == expected
    assert result["r_squared"] == .91


@pytest.mark.parametrize("hz", [4, 4.04, 7.96, 8])
def test_primary_theta_boundary_gate(hz):
    spec = CONFIG["estimands"]["feedback_theta_enhancement"]
    freq = np.arange(3, 15.01, .05)
    power = .05 + 10 * np.exp(-.5 * ((freq - hz) / .3)**2)
    policy = CONFIG["carrier_estimation"]
    out = locate(freq, power, spec, {**policy["common"], **policy["theta"]})
    assert "carrier_at_or_near_band_boundary" in out["reasons"]


@pytest.mark.parametrize("completed, errors, status", [(True, 0, 0), (False, 0, 1), (True, 1, 1)])
def test_local_review_exit_status(tmp_path, monkeypatch, completed, errors, status):
    monkeypatch.setattr("builtins.input", lambda _: "demo")
    monkeypatch.setattr(local, "build_local_manifest", lambda _: tmp_path)
    monkeypatch.setattr(local, "run", lambda **kwargs: tmp_path)
    (tmp_path / "completion.json").write_text(json.dumps({
        "completed": completed, "execution_counts": {"ERROR": errors, "FAIL": 1}}))
    assert local.main() == status


def test_local_review_reports_failure_and_continues(tmp_path, monkeypatch):
    seen = []
    def missing(subject):
        seen.append(subject)
        raise ValueError("No recording")

    monkeypatch.setattr("builtins.input", lambda _: "A,B,A")
    monkeypatch.setattr(local, "build_local_manifest", missing)
    assert local.main() == 1
    assert seen == ["A", "B"]


def test_checked_out_behavioral_tables_have_headers():
    # Catch merge instructions or conflict markers substituted for a whole table.
    import csv

    directory = ROOT / "stimulation/pre-stimulation-participant-responses"
    tables = list(directory.glob("*.csv")) + list(directory.glob("*.tsv"))
    assert tables
    for table in tables:
        sep = "\t" if table.suffix == ".tsv" else ","
        with table.open(encoding="utf-8-sig", newline="") as f:
            header = next(csv.reader(f, delimiter=sep), [])
        assert len(header) > 1, "Invalid behavioral table header"
