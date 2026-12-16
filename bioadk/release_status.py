"""Summarize packaged evidence and review decisions without granting approval."""

import argparse
from datetime import datetime
import json
from pathlib import Path

from .worker import atomic_json, sha256_file

SHOTS = ("myosin-v", "myosin-ii", "atp-synthase", "folding", "transcription", "translation", "mitochondria")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def summarize(root, *, verify_masters=False):
    root = Path(root)
    shots = []
    for shot in SHOTS:
        folder = root / shot
        scene_hash = sha256_file(folder / "scene.blend")
        inspection = read(folder / "scene-inspection.json")
        if not inspection["passed"] or inspection["scene_sha256"] != scene_hash:
            raise ValueError(f"{shot}: scene inspection mismatch")
        if shot == "folding":
            checks = read(folder / "display-continuity.json")
            passed = not checks["display_continuity_warnings"] and checks["nonlocal_screen_passed"]
            scientific_hash = sha256_file(folder / "display-prepared.json")
        else:
            checks = read(folder / "scientific-checks.json")
            passed = checks["passed"]
            scientific_hash = sha256_file(folder / "scene-spec.json")
        if not passed:
            raise ValueError(f"{shot}: scientific screen failed")
        preview_hash = sha256_file(folder / "preview.mp4")
        if read(folder / "preview-settings.json")["video_sha256"] != preview_hash:
            raise ValueError(f"{shot}: preview hash mismatch")
        scientific = read(folder / "scientific-review.json")
        visual = read(folder / "visual-review.json")
        if scientific["artifact_hash"] != scientific_hash or visual["artifact_hash"] != preview_hash:
            raise ValueError(f"{shot}: review hash mismatch")
        row = {"id": shot, "technical": "passed", "scene_sha256": scene_hash,
               "preview_sha256": preview_hash, "scientific_review": scientific["decision"],
               "visual_preview_review": visual["decision"], "production": "pending",
               "scientific_production_review": "unreviewed", "visual_production_review": "unreviewed"}
        if (folder / "production.mp4").is_file():
            video_hash = sha256_file(folder / "production.mp4")
            settings = read(folder / "production-settings.json")
            media = read(folder / "production-media.json")
            color = read(folder / "production-color.json")
            index = read(folder / "master-index.json")
            if (settings["scene_sha256"] != scene_hash or settings["video_sha256"] != video_hash
                    or media["sha256"] != video_hash or not media["decoded_without_error"]
                    or color["video_sha256"] != video_hash or not color["screen_passed"]
                    or index["render_identity"] != settings["render_identity"] or not index["frames"]):
                raise ValueError(f"{shot}: production evidence mismatch")
            row.update(production="passed", production_sha256=video_hash, master_frames=len(index["frames"]))
            storage_path = folder/"master-storage.json"
            row["master_storage"] = "local cache only"
            if storage_path.is_file():
                storage = read(storage_path)
                if (storage["master_index_sha256"] != sha256_file(folder/"master-index.json")
                        or storage["frame_count"] != len(index["frames"])):
                    raise ValueError(f"{shot}: master storage index mismatch")
                for frame in index["frames"]:
                    master = folder/"masters"/frame["master_exr"]
                    if not master.is_file() or master.stat().st_size != frame["master_bytes"]:
                        raise ValueError(f"{shot}: missing master; run git lfs pull")
                    if verify_masters and sha256_file(master) != frame["master_sha256"]:
                        raise ValueError(f"{shot}: master hash mismatch: {master.name}")
                row["master_storage"] = "Git LFS verified" if verify_masters else "Git LFS size checked"
            for kind in ("scientific","visual"):
                reviews = []
                for review_path in folder.glob(f"production-{kind}-review*.json"):
                    review = read(review_path)
                    if review["artifact_hash"] != video_hash or review["review_type"] != kind:
                        raise ValueError(f"{shot}: production review hash mismatch")
                    reviews.append(review)
                if reviews:
                    latest = max(reviews,key=lambda r:datetime.fromisoformat(r["created_at"]))
                    row[kind+"_production_review"] = latest["decision"]
        shots.append(row)
    return {"schema_version": 1, "scope": "full Pass 2", "owner_acceptance": "unreviewed",
            "scope_exception": "none", "shots": shots}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="deliverables/pass2")
    parser.add_argument("--output", default="docs/pass2/shot-status.json")
    parser.add_argument("--verify-masters",action="store_true",help="hash every packaged EXR")
    args = parser.parse_args(argv)
    atomic_json(args.output, summarize(args.root,verify_masters=args.verify_masters))


if __name__ == "__main__":
    main()
