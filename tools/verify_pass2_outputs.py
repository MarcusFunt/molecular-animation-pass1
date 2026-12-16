"""Read-only verification of the preserved Pass 2 scene and render identities."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

from bioadk.contracts import canonical_hash


SHOTS = ("myosin-v", "myosin-ii", "atp-synthase", "transcription", "translation", "mitochondria", "folding")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True, encoding="utf-8").strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True, help="original Pass 2 worktree")
    parser.add_argument("--followup", type=Path, required=True, help="follow-up worktree")
    parser.add_argument("--output", type=Path, required=True, help="new JSON evidence file")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    base, followup = args.baseline.resolve(), args.followup.resolve()
    evidence = {"schema_version": 1, "tested_at": datetime.now(timezone.utc).isoformat(),
        "baseline_head": git(base, "rev-parse", "HEAD"), "followup_head": git(followup, "rev-parse", "HEAD"),
        "baseline_tree": git(base, "rev-parse", "HEAD:deliverables/pass2"),
        "followup_tree": git(followup, "rev-parse", "HEAD:deliverables/pass2"),
        "baseline_lock": git(base, "rev-parse", "HEAD:manifests/pass2-pdb-lock.json"),
        "followup_lock": git(followup, "rev-parse", "HEAD:manifests/pass2-pdb-lock.json"),
        "baseline_tracked_status": git(base, "status", "--porcelain", "--untracked-files=no"),
        "shots": {}, "mismatches": []}
    if evidence["baseline_tree"] != evidence["followup_tree"] or evidence["baseline_lock"] != evidence["followup_lock"]:
        evidence["mismatches"].append("Pass 2 Git tree or source lock changed")
    if evidence["baseline_tracked_status"]:
        evidence["mismatches"].append("Original tracked worktree is dirty")
    for shot in SHOTS:
        directory = base / "deliverables" / "pass2" / shot
        item = {"frames_checked": 0}
        evidence["shots"][shot] = item
        try:
            inspection, media, index = (read(directory / name) for name in
                                        ("scene-inspection.json", "production-media.json", "master-index.json"))
            checks = [
                ("scene", inspection["scene_sha256"], digest(directory / "scene.blend")),
                ("video", media["sha256"], digest(directory / "production.mp4")),
            ]
            # Folding binds its interpolated display coordinates, while the
            # other shots bind the serialized scene specification.
            if shot == "folding":
                checks.append(("display_prepared", inspection["prepared_sha256"],
                               digest(directory / "display-prepared.json")))
            else:
                checks.append(("scene_spec", inspection["scene_spec_sha256"],
                               digest(directory / "scene-spec.json")))
            for name, expected, actual in checks:
                item[name] = {"expected": expected, "actual": actual, "matches": expected == actual}
                if expected != actual:
                    evidence["mismatches"].append(f"{shot}: {name}")
            frame_hashes = []
            for frame in index["frames"]:
                name = frame["master_exr"]
                path = (directory / "masters" / name).resolve()
                if not path.is_relative_to((directory / "masters").resolve()):
                    raise ValueError("master path escapes its directory")
                actual = digest(path)
                item["frames_checked"] += 1
                frame_hashes.append([frame["frame"], actual])
                if actual != frame["master_sha256"]:
                    evidence["mismatches"].append(f"{shot}: master {frame['frame']}")
            item["master_hashes_sha256"] = canonical_hash(frame_hashes)
            item["expected_frame_count"] = media["frame_count"]
            if item["frames_checked"] != media["frame_count"]:
                evidence["mismatches"].append(f"{shot}: frame count")
        except (OSError, ValueError, KeyError) as exc:
            evidence["mismatches"].append(f"{shot}: {type(exc).__name__}: {exc}")
    evidence["status"] = "passed" if not evidence["mismatches"] else "failed"
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(evidence, stream, indent=2)
        stream.write("\n")
    print(f"{evidence['status']}: {sum(s['frames_checked'] for s in evidence['shots'].values())} master frames")
    if evidence["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
