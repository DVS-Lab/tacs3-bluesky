"""Blinded, in-memory handoff rehearsal. This revision has no protocol writer.

The old GUI parsed unversioned text, silently filled defaults and overwrote files.
Do not package this module as a participant executable. See docs/beta_review.md.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from time import monotonic
from uuid import uuid4
from xml.etree import ElementTree as ET

COUNTERBALANCE = {
    "A": ["sham", "beta", "theta"],
    "B": ["sham", "theta", "beta"],
    "C": ["beta", "theta", "sham"],
    "D": ["beta", "sham", "theta"],
    "E": ["theta", "sham", "beta"],
    "F": ["theta", "beta", "sham"],
}
SLOTS = (("Bandit", 1), ("Bandit", 2), ("SST", 1), ("SST", 2))
BLOCKED = "Review required. No protocols written."
CHECKED = "Dry run complete. No protocols written."


def extract_frequency_values(*args, **kwargs):
    """Retired entry point. Never read a prior report, even for sham."""
    raise RuntimeError(BLOCKED)


def create_protocol(*args, **kwargs):
    raise RuntimeError(BLOCKED)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    record = dict(pairs)
    require(len(record) == len(pairs), "duplicate field")
    return record


@dataclass(frozen=True)
class Attempt:
    """Expected identity comes from the current request, never from a report."""
    subject: str
    visit: int
    acquisition: str
    eeg_sha256: str
    events_sha256: str
    metadata_sha256: str
    token: str


def validate_decision(payload, expected):
    """Dry-run schema only. An 'approved' string is not release authorization."""
    obj = json.loads(payload, object_pairs_hook=unique)
    require(isinstance(obj, dict) and set(obj) == {
        "schema", "attempt", "scope", "review_id", "theta", "beta"
    }, "unexpected decision fields")
    require(obj["schema"] == "simulated-decision-v1", "wrong schema")
    require(obj["scope"] == ["Bandit", "SST"], "wrong task scope")
    require(obj["attempt"] == asdict(expected) and type(obj["attempt"]["visit"]) is int,
            "wrong or stale request")
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", obj["review_id"]), "missing review")
    # Simulated legacy bounds only. No research method, implicit fallback or clipping.
    for name, low, high in (("theta", 4, 8), ("beta", 13, 30)):
        item = obj[name]
        require(isinstance(item, dict) and set(item) == {"qc", "source", "hz"}, "invalid band")
        require((item["qc"], item["source"]) in {
            ("passed", "reviewed_peak"), ("valid_no_peak", "reviewed_fallback")
        }, "unreviewed decision")
        hz = item["hz"]
        require(type(hz) in (int, float) and math.isfinite(hz) and low < hz < high,
                "boundary or invalid value")
    return obj


def inspect_template(data, expected_hash):
    """Check an independently pinned template without changing or serializing XML."""
    require(sha256(data).hexdigest() == expected_hash, "template changed")
    root = ET.fromstring(data)
    steps = root.findall("./Template/Step")
    require(root.tag == "ProtocolTemplates" and len(root.findall("Template")) == 1
            and len(steps) == 1, "unexpected structure")
    step = steps[0]
    fields = {}
    for tag in ("stepType", "rampUp", "rampDown", "rampSham", "stimulationSham"):
        require(len(step.findall(tag)) == 1 and step.findtext(tag), "invalid step")
        fields[tag] = step.findtext(tag)
    channels = step.findall("Channel")
    require(len(channels) == 8 and {c.findtext("index") for c in channels}
            == {str(i) for i in range(1, 9)}, "unexpected channels")
    return fields


class Rehearsal:
    """Single-use, in-process test context. No persistent active visit or approval.

    Only a test harness supplies the expected identity, review and template pins.
    There is deliberately no CLI for loading an approval file.
    """
    def __init__(self):
        self._pending = None
        self.message = BLOCKED
        self.private_reason = None

    def begin(self, subject, visit, acquisition, hashes, group, review_id):
        self._pending = None
        self.message = BLOCKED
        self.private_reason = None
        require(re.fullmatch(r"[A-Za-z0-9]+", subject) and type(visit) is int
                and 1 <= visit <= 3 and group in COUNTERBALANCE, "invalid request")
        require(re.fullmatch(r"[0-9]{14}", acquisition), "missing acquisition")
        require(set(hashes) == {"eeg", "events", "metadata"} and
                all(re.fullmatch("[a-f0-9]{64}", h) for h in hashes.values()), "bad hashes")
        req = Attempt(subject, visit, acquisition, hashes["eeg"], hashes["events"],
                      hashes["metadata"], uuid4().hex)
        self._pending = req, group, review_id, monotonic()
        return req

    def check(self, payload, templates, pins, output_dir):
        pending, self._pending = self._pending, None
        self.message = BLOCKED
        self.private_reason = None
        try:
            require(pending is not None, "no current attempt")
            req, group, review_id, started = pending
            require(0 <= monotonic() - started < 300, "expired simulation")
            decision = validate_decision(payload, req)
            require(decision["review_id"] == review_id, "wrong review")
            # Validate both templates and both bands regardless of allocation.
            require(set(pins) == set(templates) == {"active", "sham"}, "template set")
            for key in ("active", "sham"):
                inspect_template(templates[key], pins[key])
            mode = COUNTERBALANCE[group][req.visit - 1]
            for task, run in SLOTS:
                self._check_slot(output_dir, req, task, run, mode, decision)
            self.message = CHECKED
        except Exception as error:
            # Keep paths, template details and the hidden condition off the operator UI.
            self.private_reason = str(error)
        return self.message

    @staticmethod
    def _check_slot(output_dir, req, task, run, mode, decision):
        name = f"{req.subject}_visit{req.visit}_{task}_run{run}.neprot"
        path = Path(output_dir) / name
        require(not path.exists() and not path.is_symlink(), "existing outputs")
        require(mode == "sham" or mode in decision, "missing reviewed band")


def main():
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    try:
        messagebox.showinfo("Offline review only",
                            "Participant export is disabled. No protocols written. "
                            "See docs/beta_review.md for the offline tests.", parent=root)
    finally:
        root.destroy()


if __name__ == "__main__":
    main()
