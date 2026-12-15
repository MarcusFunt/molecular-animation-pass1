"""Inventory tracked Pass 1 videos and document the scope of visual review."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--root", type=Path, required=True)
args = parser.parse_args()
root = args.root.resolve()
out = root / "reports/closure-20261215"
out.mkdir(parents=True, exist_ok=True)
raw = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z", "--", "*.mp4"])
paths = sorted({s.decode("utf-8") for s in raw.split(b"\0") if s} |
               {"visual_improvements/deliverables/f02_molecularnodes.mp4"})
records = []
for name in paths:
    p = root / name
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    stem = p.stem
    improved = name.startswith("visual_improvements/deliverables/")
    changed = improved and stem in {"openmm_amplified", "assembly_orbit", "proteinblender_controllers", "f02_molecularnodes"}
    if changed:
        disposition = "Corrected output, sampled technical frame review"
        review = "Closure review and corresponding video. Full-speed human approval unrecorded."
    elif improved:
        disposition = "Diagnostic or contextual output, sampled sheet review"
        review = "Corresponding deliverables sheet inspected. Continuous playback unverified."
        if stem == "adk_linear":
            disposition = "Retained negative control for linear interpolation"
        if stem == "prody_mode":
            review = "Original endpoint sheet inspected. Extrema sheet regenerated for interpretation."
    elif name.startswith("runs/20261215-115735/"):
        disposition = "Historical catalogue output"
        review = "Historical review sheets and evidence retained under reports; no fresh full-speed approval claimed."
    else:
        disposition = "Earlier historical output"
        review = "Superseded by later catalogue runs. No new individual visual approval claimed."
    records.append({"path": name, "sha256": h.hexdigest(), "bytes": p.stat().st_size,
                    "disposition": disposition, "review_scope": review,
                    "artistic_approval": "not inspected"})
counts = collections.Counter(r["sha256"] for r in records)
for r in records:
    r["duplicate_content_count"] = counts[r["sha256"]]
(out / "visual-inventory.json").write_text(json.dumps({
    "scope": "Tracked video paths plus the new F02 output. Original historical videos are retained.",
    "reviewer": "Assistant, 2026-12-15",
    "limitations": "Frame and sheet inspection is technical only. Continuous normal-speed human review remains open.",
    "videos": records}, indent=2) + "\n", encoding="utf-8")
print("Visual inventory", len(records), "paths", len(counts), "unique hashes")
