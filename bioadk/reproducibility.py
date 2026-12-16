"""Compare two independently prepared sets of Pass 2 scene specifications."""

import argparse
import json
from pathlib import Path

from .production import SHOT_IDS
from .worker import atomic_json, sha256_file


def compare_preparations(left, right):
    rows = {}
    for shot in SHOT_IDS:
        records = []
        for root in (Path(left), Path(right)):
            folder = root / shot
            report = json.loads((folder / "preparation-report.json").read_text(encoding="utf-8"))
            digest = sha256_file(folder / "scene-spec.json")
            records.append({
                "scene_spec_sha256": digest,
                "report_matches": report["shot_id"] == shot and report["scene_spec_sha256"] == digest,
                "preparation_code_sha256": report["preparation_code_sha256"],
                "sources": sorted((s["accession"], s["assembly"] or "", s["sha256"])
                                  for s in report["sources"]),
                "software": report["software"],
            })
        a, b = records
        rows[shot] = {"left": a, "right": b,
                      "passed": a["report_matches"] and b["report_matches"] and a == b}
    return {"schema_version": 1, "passed": all(r["passed"] for r in rows.values()), "shots": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("left", "right", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    result = compare_preparations(args.left, args.right)
    atomic_json(args.output, result)
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
