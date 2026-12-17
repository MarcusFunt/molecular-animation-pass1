"""Record an explicit owner decision against the current reviewed release."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from .contracts import canonical_hash
from .release_status import SHOTS, latest_production_review, summarize
from .worker import sha256_file


def evidence(root, *, verify_masters=False):
    root = Path(root)
    status = summarize(root, verify_masters=verify_masters)
    subjects = {}
    for shot in status["shots"]:
        folder = root/shot["id"]
        row = {key:shot.get(key) for key in ("scene_sha256","preview_sha256","production_sha256","production")}
        for kind in ("scientific","visual"):
            latest = latest_production_review(folder,kind,shot["production_sha256"]) if "production_sha256" in shot else None
            row[kind+"_review"] = ({"decision":latest[0]["decision"],"reviewer":latest[0]["reviewer"],
                                    "sha256":sha256_file(latest[1])} if latest else None)
        if (folder/"master-index.json").is_file():
            row["master_index_sha256"] = sha256_file(folder/"master-index.json")
        row["master_storage"] = shot.get("master_storage")
        subjects[shot["id"]] = row
    return subjects


def can_accept(subjects):
    return set(subjects) == set(SHOTS) and all(row["production"] == "passed" and "master_index_sha256" in row
               and row["master_storage"] == "Git LFS verified"
               and all(row[kind+"_review"] and row[kind+"_review"]["decision"] == "approved"
                       and row[kind+"_review"]["reviewer"].casefold() not in ("", "unassigned")
                       and not row[kind+"_review"]["reviewer"].casefold().startswith("codex")
                       for kind in ("scientific","visual")) for row in subjects.values())


def write_decision(root, output, owner, decision, notes):
    if not owner.strip() or decision not in ("accepted","needs work","unreviewed") or not notes:
        raise ValueError("owner, decision and notes are required")
    subjects = evidence(root, verify_masters=decision == "accepted")
    if decision == "accepted" and not can_accept(subjects):
        raise ValueError("full acceptance requires production and approved human scientific and visual reviews for every shot")
    record = {"schema_version":1,"owner":owner,"decision":decision,"notes":notes,
              "release_identity":canonical_hash(subjects),"subjects":subjects,
              "created_at":datetime.now(timezone.utc).isoformat()}
    output = Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("x",encoding="utf-8") as stream:
        json.dump(record,stream,indent=2,ensure_ascii=False)
        stream.write("\n")
    return record


def check_decision(root, path):
    record = json.loads(Path(path).read_text(encoding="utf-8"))
    if (record.get("schema_version") != 1 or record.get("decision") not in ("accepted","needs work","unreviewed")
            or not record.get("owner") or not record.get("notes")):
        raise ValueError("invalid owner decision")
    subjects = evidence(root, verify_masters=record["decision"] == "accepted")
    if (record["release_identity"] != canonical_hash(subjects) or record["subjects"] != subjects
            or record["decision"] == "accepted" and not can_accept(subjects)):
        raise ValueError("owner decision is stale or lacks required reviews")
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",default="deliverables/pass2")
    parser.add_argument("--output",required=True)
    parser.add_argument("--owner",required=True)
    parser.add_argument("--decision",choices=("accepted","needs work","unreviewed"),required=True)
    parser.add_argument("--note",action="append",required=True)
    args = parser.parse_args(argv)
    write_decision(args.root,args.output,args.owner,args.decision,args.note)

if __name__ == "__main__":
    main()
