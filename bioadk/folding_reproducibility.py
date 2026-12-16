"""Recompute the display trajectory from the retained aligned source samples."""

import argparse
import json
from pathlib import Path

from .contracts import canonical_hash
from .trajectory_display import resample_display
from .worker import atomic_json, sha256_file


def verify(folder):
    folder = Path(folder)
    read = lambda name: json.loads((folder / name).read_text(encoding="utf-8"))
    source, expected = read("prepared.json"), read("display-prepared.json")
    expected_report, analysis = read("display-continuity.json"), read("analysis.json")
    start, end = expected_report["source_interval"]
    display, report = resample_display(source, first_source_frame=start, last_source_frame=end,
        substeps=expected_report["minimum_substeps_per_source_interval"], adaptive=expected_report["adaptive"],
        displacement_threshold=expected_report["display_displacement_threshold_angstrom"],
        nonlocal_threshold=expected_report["nonlocal_threshold_angstrom"])
    samples = {sample["source_frame"]: sample for sample in analysis["samples"]}
    report["source_endpoint_metrics"] = [samples[start], samples[end]]
    checks = {"display_matches": display == expected, "continuity_matches": report == expected_report,
              "no_display_warnings": not report["display_continuity_warnings"],
              "nonlocal_screen_passed": report["nonlocal_screen_passed"]}
    return {"schema_version": 1, "passed": all(checks.values()), "checks": checks,
            "source_sha256": sha256_file(folder / "prepared.json"),
            "display_file_sha256": sha256_file(folder / "display-prepared.json"),
            "display_recomputed_identity": canonical_hash(display),
            "display_expected_identity": canonical_hash(expected),
            "continuity_file_sha256": sha256_file(folder / "display-continuity.json")}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    result = verify(args.folder)
    atomic_json(args.output, result)
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
