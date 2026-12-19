"""Offline review of local, explicitly named files, including uncommitted inputs."""
import json
import tempfile
import traceback
from pathlib import Path

import build_rhythm_manifest as inventory
from validate_rhythms import run

ROOT = Path(__file__).resolve().parents[1]


def build_local_manifest(subject):
    eeg_dir = ROOT / "stimulation/stimulation-data"

    behavior_dir = (
        ROOT / "stimulation/pre-stimulation-participant-responses"
    )

    paths = []

    # Find EEG and metadata files for this participant.
    for path in eeg_dir.rglob("*"):
        if not path.is_file():
            continue

        if path.suffix.lower() not in {".easy", ".info"}:
            continue

        match = inventory.EEG.fullmatch(
            path.with_suffix(".easy").name
        )

        if match and match["subject"] == subject:
            paths.append(path.relative_to(ROOT).as_posix())

    # Find behavioral files for this participant.
    for path in behavior_dir.rglob("*"):
        if not path.is_file():
            continue

        match = inventory.EVENT.fullmatch(path.name)

        if match and match["subject"] == subject:
            paths.append(path.relative_to(ROOT).as_posix())

    print(f"\nParticipant: {subject}")

    print(
        f"EEG files: "
        f"{sum(p.lower().endswith('.easy') for p in paths)}"
    )

    print(
        f"Metadata files: "
        f"{sum(p.lower().endswith('.info') for p in paths)}"
    )

    print(
        f"Behavioral files: "
        f"{sum(p.lower().endswith(('.csv', '.tsv')) for p in paths)}"
    )

    # Build the manifest using local files, without Git verification
    # or historical manifest requirements.
    manifest, _ = inventory.build(
        ROOT,
        paths,
        historical={"jobs": []}
    )

    if not manifest["jobs"]:
        raise ValueError(f"No matching recordings found for {subject}")

    for job in manifest["jobs"]:
        job["manifest_origin"] = "local_exact_explicit_filename_identity"

    base = ROOT / "validation_outputs"
    base.mkdir(parents=True, exist_ok=True)

    output_dir = Path(
        tempfile.mkdtemp(prefix="local_inventory_", dir=base)
    )

    manifest_path = output_dir / "manifest.json"

    manifest_path.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    return manifest_path


def main():
    print("\n=== Local EEG Rhythm Validation ===")
    print("Enter one or more participant IDs separated by commas.")

    subjects = input("Participant IDs: ").strip()

    subjects = list(dict.fromkeys(
        s.strip() for s in subjects.split(",") if s.strip()
    ))

    if not subjects:
        print("No participant IDs provided.")
        return 2

    failed = False
    config_path = ROOT / "code/rhythm_validation_config.json"

    for subject in subjects:
        try:
            manifest_path = build_local_manifest(subject)

            out = run(
                root=ROOT,
                manifest_path=manifest_path,
                config_path=config_path,
                subject=subject,
                replay=False
            )

            summary = json.loads((out / "completion.json").read_text(encoding="utf-8"))
            print(f"\n{subject} execution counts: {summary['execution_counts']}")
            if not summary["completed"] or summary["execution_counts"].get("ERROR", 0):
                failed = True
                print("Incomplete or input errors. Review completion.json and qc_summary.csv.")
            print(f"Results: {out}")

        except Exception as exc:
            failed = True
            print(f"\nERROR for {subject}: {exc}")
            traceback.print_exc()

    print("\nAll requested participants attempted.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
