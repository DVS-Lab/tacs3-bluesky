"""Private offline Bandit PRE comparison. Never a source of protocol decisions."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import re
from pathlib import Path
import tempfile
from uuid import uuid4

import numpy as np
from scipy.signal import fftconvolve

import build_rhythm_manifest as inventory
import calculate_theta_beta as historical
import rhythm_validation_core as core
import rhythm_validation_io as io

ROOT = Path(__file__).resolve().parents[1]
VERSION = "bandit-beta-research-v1"
GRID = np.arange(20, 35.1, 0.5)
MIN_PER_OUTCOME_PER_HALF = 5  # Reproduce the exploratory analysis, not a release rule.
EPOCH = dict(epoch_sec=[-1.6, 2.1], cycles=7, grid_hz=[20, 35, .5],
             analysis_sec=[.2, .5], baseline_sec=[-.1, 0], plot_sec=[-.5, 1])


def reward_spectra(epochs, wins):
    """500 Hz FCz, time zero at sample 800. Average power before dB conversion."""
    n = len(epochs)
    early = np.arange(n) < n // 2
    groups = [half & outcome for half in (np.ones(n, bool), early, ~early)
              for outcome in (wins, ~wins)]
    counts = np.array([int(mask.sum()) for mask in groups]).reshape(3, 2)
    if counts.min() < MIN_PER_OUTCOME_PER_HALF:
        return counts, None

    # Match the frozen analysis exactly: [-1, 2) s of real samples,
    # 7 cycles, +/- 3 sigma, [-100, 0) baseline, [200, 500] ms response.
    data = epochs[:, 300:1800]
    spectra = []
    for hz in GRID:
        sigma = 7 / (2 * np.pi * hz)
        radius = round(3 * sigma * 500)
        t = np.arange(-radius, radius + 1) / 500
        kernel = np.exp(2j * np.pi * hz * t - t**2 / (2 * sigma**2))
        power = abs(fftconvolve(data, kernel[None, :], axes=-1, mode="same"))**2
        db = []
        for mask in groups:
            mean = power[mask].mean(axis=0)
            if not np.isfinite(mean).all() or mean.min() <= 0:
                raise io.InputError("invalid_feedback_power")
            db.append((10 * np.log10(mean[600:751] / mean[450:500].mean())).mean())
        spectra.append(np.subtract(db[::2], db[1::2]))
    return counts, np.array(spectra).T


def feedback_summary(epochs, wins):
    counts, spectra = reward_spectra(epochs, wins)
    out = dict(counts_win_loss=counts.tolist(), retained=len(wins))
    if spectra is None:
        return dict(out, status="insufficient_trials")
    peaks = []
    for spectrum in spectra:
        i = int(spectrum.argmax())
        peaks.append(dict(hz=float(GRID[i]), db=float(spectrum[i]),
                          boundary=i in (0, len(GRID) - 1), nonpositive=bool(spectrum[i] <= 0)))
    full, early, late = peaks
    unstable = abs(early["hz"] - late["hz"]) > 2
    # Keep the maximum even on a flat/negative spectrum for retrospective checks.
    flags = []
    if any(x["boundary"] for x in peaks):
        flags.append("boundary")
    if any(x["nonpositive"] for x in peaks):
        flags.append("nonpositive")
    if unstable:
        flags.append("split_disagreement")
    status = "no_positive_contrast" if full["nonpositive"] else (
        "review_required" if flags else "research_candidate")
    return dict(out, status=status, flags=flags, full=full, early=early, late=late,
                grid_hz=GRID.tolist(), contrast_db=spectra[0].tolist())


def choice_summary(raw, t, rows):
    """Use the historical calculator's full choice timestamps and artifact rule."""
    y = historical.preprocess(raw, 500, list(range(7)))
    timestamps = historical.get_event_times(rows, historical.DECISION_EVENT_COL)
    epochs, times, _ = historical.epoch_from_unix(
        y, t * 1000, 500, timestamps, *historical.DECISION_EPOCH,
        reject_uv=historical.EPOCH_REJECT_UV, reject_ch_idx=list(range(7)))
    result = dict(retained=len(epochs))
    if len(epochs) < 2:
        return dict(result, status="insufficient_trials")
    for name, group in zip(("full", "early", "late"), (epochs, *np.array_split(epochs, 2))):
        hz, value, edge = historical.beta_analysis(group, times, 500, [0, 2, 4])
        if not np.isfinite([hz, value]).all():
            raise io.InputError("invalid_choice_power")
        result[name] = dict(hz=float(hz), db=float(value), boundary=bool(edge),
                            nonnegative=bool(value >= 0))
    result["split_disagreement"] = abs(result["early"]["hz"] - result["late"]["hz"]) > 2
    return dict(result, status="historical_only")


def check_pair(job):
    if job.get("missing_reason") or not all(job.get(k) for k in ("eeg", "metadata", "events")):
        raise io.InputError(job.get("missing_reason") or "incomplete_pair")
    if job["task"] != "bandit" or job["phase"] != "pre":
        raise io.InputError("bandit_pre_only")
    eeg = inventory.EEG.fullmatch(Path(job["eeg"]).name)
    event = inventory.EVENT.fullmatch(Path(job["events"]).name)
    key = (job["subject"], str(job["session"]), "bandit", "pre")
    if not eeg or inventory.identity(eeg) != key or eeg["run"] != job["run"]:
        raise io.InputError("eeg_identity_or_acquisition")
    if not event or inventory.identity(event) != key:
        raise io.InputError("explicit_pre_behavior_required")
    date = re.search(r"_(\d{4})-(\d{2})-(\d{2})_", event.string)
    if not date or "".join(date.groups()) != job["run"][:8]:
        raise io.InputError("acquisition_date_mismatch")
    if Path(job["metadata"]).name != Path(job["eeg"]).with_suffix(".info").name:
        raise io.InputError("metadata_acquisition")
    if job.get("event_columns") or job.get("event_unit") != "ms" or job["clock_domain"] != "unix":
        raise io.InputError("expected_unix_ms")


def analyze(root, job, cfg):
    check_pair(job)
    raw, t, fs, names, rows, _ = io.load_pair(root, job, cfg)
    if fs != 500 or names[:7] != ["F3", "Fp1", "FCz", "FT7", "F4", "P4", "P3"]:
        raise io.InputError("unexpected_montage_or_rate")
    if len(names) != 8 or names[7] not in core.OCULAR_CHANNELS or not np.isfinite(raw).all():
        raise io.InputError("invalid_channels_or_samples")
    for col in ("subject_id", "session_id", "run"):
        if col not in rows or rows[col].isna().any():
            raise io.InputError("incomplete_behavior_identity")
    if not rows.run.astype(str).eq(f"{job['subject']}-{job['session']}").all():
        raise io.InputError("unexpected_behavior_run")
    if not {"choice", "outcome"}.issubset(rows):
        raise io.InputError("missing_choice_or_outcome")
    choice = io.select_events(rows, "bandit", "response_beta_erd", "unix", job)
    feedback = io.select_events(rows, "bandit", "feedback_theta_enhancement", "unix", job)
    for logs in (choice, feedback):
        if any(log["eligible"] and log["reason"] for log in logs):
            raise io.InputError("missing_eligible_timestamp")
        io.alignment_qc(logs, rows, t, cfg)
    result = dict(choice=choice_summary(raw, t, rows))
    clean, filtered, roi, refs, _ = core.preprocess(raw, fs, names, cfg)
    source = core.select_ocular_source(filtered, fs, names, cfg, raw)
    result.update(ocular=source.status, ocular_channel=names[source.index] if source.index is not None else None,
                  reference=[names[i] for i in refs])
    if source.index is None or 2 not in roi or len(roi) < cfg["min_roi_channels"]:
        return dict(result, status="failed_qc", reason="no_usable_ocular_or_frontal_montage")
    epochs, _, logs = core.epoch_data(clean, filtered, t, fs, names, roi, refs, feedback,
                                     EPOCH, cfg, raw, source)
    keep = [log["row"] - 1 for log in logs if log["retained"]]
    wins = rows.iloc[keep].outcome.str.lower().eq("win").to_numpy(dtype=bool)
    reward = feedback_summary(epochs[:, roi.index(2)], wins)
    return dict(result, status=reward["status"], reward=reward,
                rejected=dict(Counter(x["reason"] for x in logs if not x["retained"])))


def run(root, manifest):
    manifest_hash = io.sha256(manifest)
    content = json.loads(manifest.read_text(encoding="utf-8"))
    if content.get("schema") != "rhythm-input-manifest-v1":
        raise io.InputError("unknown_manifest_schema")
    jobs = [j for j in content["jobs"] if (j["task"], j["phase"]) == ("bandit", "pre")]
    if not jobs or len({j["id"] for j in jobs}) != len(jobs):
        raise io.InputError("missing_or_duplicate_recordings")
    counts = Counter((j["subject"], j["session"]) for j in jobs)
    config = root / "code/rhythm_validation_config.json"
    config_hash = io.sha256(config)
    cfg = json.loads(config.read_text(encoding="utf-8"))["preprocessing"]
    base = io.resolve(root, "validation_outputs")
    base.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="beta_review_", dir=base))
    attempt = uuid4().hex
    totals = Counter()
    with (out / "research.jsonl").open("x", encoding="utf-8") as stream:
        for job in jobs:
            record = dict(schema=VERSION, attempt=attempt, export_allowed=False,
                          recording=job["id"], task="bandit", phase="pre", acquisition=job["run"],
                          input_sha256=job.get("sha256"), subject=job["subject"], visit=job["session"])
            try:
                if counts[job["subject"], job["session"]] > 1:
                    raise io.InputError("ambiguous_restart")
                record.update(analyze(root, job, cfg))
            except io.InputError as exc:
                record.update(status="invalid_input", reason=str(exc))
            except Exception as exc:
                record.update(status="processing_error", reason=type(exc).__name__, detail=str(exc))
            totals[record["status"]] += 1
            stream.write(json.dumps(record, allow_nan=False) + "\n")
    sources = {p.name: io.sha256(p) for p in
               map(Path, (__file__, historical.__file__, core.__file__, io.__file__))}
    summary = dict(source_sha256=sources, schema=VERSION, attempt=attempt, config_sha256=config_hash,
                   manifest_sha256=manifest_hash, counts=dict(totals),
                   completed=not totals["processing_error"], export_allowed=False)
    (out / "completion.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return out, summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, help="Existing reviewed inventory (default: build from HEAD)")
    args = parser.parse_args(argv)
    out, summary = run(ROOT, args.manifest or inventory.build_inventory(ROOT))
    print("Private research results:", out)
    print("Counts:", summary["counts"])
    if not summary["completed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
