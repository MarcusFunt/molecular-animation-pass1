"""Persist a candidate comparison and an explicit, hash-bound selection."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re

from .api import select_candidates
from .contracts import canonical_hash
from .worker import sha256_file


def selection_inputs(intent, candidates, source_lock=None, comparison=None):
    source_hashes = {}
    if source_lock:
        lock = json.loads(Path(source_lock).read_text(encoding="utf-8"))
        source_hashes = lock["sha256"]
        if any(c["id"] not in source_hashes for c in candidates):
            raise ValueError("source lock does not cover every candidate")
        source_hashes = {c["id"]:source_hashes[c["id"]] for c in candidates}
        if any(not isinstance(h,str) or not re.fullmatch(r"[0-9a-f]{64}",h) for h in source_hashes.values()):
            raise ValueError("source lock contains an invalid hash")
    preview_hash = sha256_file(comparison) if comparison else None
    return {"intent":intent,"candidates":candidates,"source_sha256":source_hashes,"comparison_sha256":preview_hash}


def selection_is_current(record, intent, candidates, *, source_lock=None, comparison=None):
    current = canonical_hash(selection_inputs(intent,candidates,source_lock,comparison))
    return record.get("input_identity") == canonical_hash(record.get("inputs")) == current


def record_selection(intent, candidates, output, *, source_lock=None, comparison=None,
                     choice=None, reason=None, reviewer=None):
    result = select_candidates(intent,candidates)
    inputs = selection_inputs(intent,candidates,source_lock,comparison)
    decision = None
    if choice:
        if not reason or not reason.strip() or not reviewer or not reviewer.strip():
            raise ValueError("an explicit choice requires a reason and reviewer")
        if choice not in {c["id"] for c in result["candidates"]}:
            raise ValueError("selected candidate does not match the intent")
        if not all(key in intent for key in ("organism","mechanism")):
            raise ValueError("resolve organism and mechanism before selecting")
        decision = {"candidate_id":choice,"reason":reason,"reviewer":reviewer,
                    "created_at":datetime.now(timezone.utc).isoformat()}
    elif reason or reviewer:
        raise ValueError("reason and reviewer require an explicit choice")
    record = {"schema_version":1,"input_identity":canonical_hash(inputs),"inputs":inputs,
              "comparison":result,"decision":decision,"status":"selected" if decision else
              ("selection_needed" if result["status"]=="selected" else result["status"])}
    output = Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("x",encoding="utf-8") as stream:
        json.dump(record,stream,indent=2,ensure_ascii=False)
        stream.write("\n")
    return record
