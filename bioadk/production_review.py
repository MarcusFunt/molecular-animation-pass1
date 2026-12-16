"""Record a review against an exact production video without replacing prior decisions."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re

from .contracts import validate
from .release_status import SHOTS
from .worker import sha256_file


def record(folder, shot, kind, reviewer, decision, observations, unresolved, revision=None):
    folder = Path(folder)
    digest = sha256_file(folder/"production.mp4")
    settings = json.loads((folder/"production-settings.json").read_text(encoding="utf-8"))
    if settings["video_sha256"] != digest:
        raise ValueError("production video hash mismatch")
    if revision is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}",revision):
        raise ValueError("invalid review revision")
    suffix = "-"+revision if revision else ""
    result = {"schema_version":1,"id":shot+"-production-"+kind+"-review"+suffix,"review_type":kind,
              "reviewer":reviewer,"artifact_hash":digest,"decision":decision,"observations":observations,
              "unresolved_issues":unresolved,"created_at":datetime.now(timezone.utc).isoformat()}
    validate("review",result)
    with (folder/("production-"+kind+"-review"+suffix+".json")).open("x",encoding="utf-8") as stream:
        json.dump(result,stream,indent=2,ensure_ascii=False)
        stream.write("\n")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",default="deliverables/pass2")
    parser.add_argument("--shot",choices=SHOTS,required=True)
    parser.add_argument("--type",choices=("scientific","visual"),required=True)
    parser.add_argument("--reviewer",required=True)
    parser.add_argument("--decision",choices=("approved","needs work","unreviewed"),required=True)
    parser.add_argument("--revision",help="unique name for an additional review; preserves earlier decisions")
    parser.add_argument("--observation",action="append",default=[])
    parser.add_argument("--unresolved",action="append",default=[])
    args = parser.parse_args(argv)
    record(Path(args.root)/args.shot,args.shot,args.type,args.reviewer,args.decision,
           args.observation,args.unresolved,args.revision)


if __name__ == "__main__":
    main()
