"""Summarize packaged evidence and review decisions without granting approval."""

import argparse
import json
from pathlib import Path

from .worker import atomic_json, sha256_file

SHOTS = ("myosin-v", "myosin-ii", "atp-synthase", "folding", "transcription", "translation", "mitochondria")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def summarize(root):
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
               "visual_production_review": "unreviewed"}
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
            review_path = folder / "production-visual-review.json"
            if review_path.is_file():
                review = read(review_path)
                if review["artifact_hash"] != video_hash:
                    raise ValueError(f"{shot}: production review hash mismatch")
                row["visual_production_review"] = review["decision"]
        shots.append(row)
    return {"schema_version": 1, "scope": "full Pass 2", "owner_acceptance": "unreviewed",
            "scope_exception": "none", "shots": shots}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="deliverables/pass2")
    parser.add_argument("--output", default="docs/pass2/shot-status.json")
    args = parser.parse_args(argv)
    atomic_json(args.output, summarize(args.root))


if __name__ == "__main__":
    main()
