"""The JSON command line uses the same operations as the Python interface."""

import argparse
import json
from pathlib import Path
import sys

from . import api
from .preparation import prepare_transition
from .worker import atomic_json


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bioadk")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="validate a versioned record")
    validate.add_argument("kind")
    validate.add_argument("path")
    select = sub.add_parser("select", help="compare supplied candidates against structured intent")
    select.add_argument("intent")
    select.add_argument("candidates")
    select.add_argument("--record",help="write a new comparison and selection record")
    select.add_argument("--source-lock",help="JSON with candidate IDs and source SHA-256 hashes")
    select.add_argument("--comparison",help="candidate comparison image")
    select.add_argument("--choose",help="explicit candidate ID after resolving intent")
    select.add_argument("--reason")
    select.add_argument("--reviewer")
    select.add_argument("--metadata", help="JSON candidate metadata snapshots")
    select.add_argument("--assembly", help="documented assembly ID for the chosen candidate")
    prepare = sub.add_parser("prepare-transition", help="prepare a modeled multi-model PDB path")
    prepare.add_argument("source")
    prepare.add_argument("--chain", required=True)
    prepare.add_argument("--output", required=True)
    pilot = sub.add_parser("pilot", help="build the Pass 1 AdK pilot in a new directory")
    pilot.add_argument("--output", required=True)
    pilot.add_argument("--blender", required=True)
    pilot.add_argument("--ffmpeg", required=True)
    pilot.add_argument("--ffprobe", required=True)
    folding = sub.add_parser("folding", help="build the Chignolin simulated folding shot")
    folding.add_argument("--output", required=True)
    folding.add_argument("--source-dir", required=True)
    folding.add_argument("--science-python", required=True)
    folding.add_argument("--blender", required=True)
    folding.add_argument("--ffmpeg", required=True)
    folding.add_argument("--ffprobe", required=True)
    recover = sub.add_parser("exercise-recovery", help="interrupt and resume a real Blender render")
    recover.add_argument("--scene", required=True)
    recover.add_argument("--output", required=True)
    recover.add_argument("--blender", required=True)
    recover.add_argument("--ffmpeg", required=True)
    recover.add_argument("--ffprobe", required=True)
    recover.add_argument("--frame-end", type=int, required=True)
    recover.add_argument("--width", type=int, default=320)
    recover.add_argument("--height", type=int, default=180)
    search = sub.add_parser("pdb-search", help="search RCSB PDB for candidate entries")
    search.add_argument("query")
    search.add_argument("--cache", required=True)
    search.add_argument("--start", type=int, default=0)
    search.add_argument("--rows", type=int, default=10)
    structured = sub.add_parser("pdb-search-query", help="run a validated RCSB query tree from JSON")
    structured.add_argument("query_file")
    structured.add_argument("--cache", required=True)
    structured.add_argument("--start", type=int, default=0)
    structured.add_argument("--rows", type=int, default=10)
    structured.add_argument("--return-type", default="entry",
        choices=("entry", "polymer_entity", "polymer_instance", "assembly", "non_polymer_entity"))
    metadata = sub.add_parser("pdb-metadata", help="retrieve or reuse PDB entry metadata")
    metadata.add_argument("accession")
    metadata.add_argument("--cache", required=True)
    metadata.add_argument("--offline", action="store_true")
    candidates = sub.add_parser("pdb-candidates", help="collect immutable candidate metadata snapshots")
    candidates.add_argument("ids_file", help="JSON array of PDB identifiers")
    candidates.add_argument("--cache", required=True)
    candidates.add_argument("--output", required=True, help="new JSON output file")
    candidates.add_argument("--offline", action="store_true")
    fetch = sub.add_parser("pdb-fetch", help="retrieve or reuse a PDB coordinate file")
    fetch.add_argument("accession")
    fetch.add_argument("--cache", required=True)
    fetch.add_argument("--assembly")
    fetch.add_argument("--offline", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            result = api.validate_file(args.kind, args.path)
        elif args.command == "select":
            intent = json.loads(Path(args.intent).read_text(encoding="utf-8"))
            candidates = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
            evidence = json.loads(Path(args.metadata).read_text(encoding="utf-8")) if args.metadata else None
            if args.record:
                from .selection import record_selection
                result = record_selection(intent,candidates,args.record,source_lock=args.source_lock,
                    comparison=args.comparison,choice=args.choose,reason=args.reason,reviewer=args.reviewer,
                    candidate_metadata=evidence,chosen_assembly=args.assembly)
            elif any((args.source_lock,args.comparison,args.choose,args.reason,args.reviewer,args.assembly)):
                raise ValueError("selection evidence and decisions require --record")
            else:
                result = api.select_candidates(intent,candidates,candidate_metadata=evidence)
        elif args.command == "prepare-transition":
            output = Path(args.output).resolve()
            if output.exists():
                raise ValueError("output already exists")
            prepared = prepare_transition(args.source, chain=args.chain)
            atomic_json(output, prepared)
            result = {"status": "passed", "output": str(output), "source_sha256": prepared["source_sha256"],
                      "diagnostics": prepared["diagnostics"]}
        elif args.command == "pilot":
            from .pilot import run_pilot
            result = run_pilot(args.output, blender=args.blender, ffmpeg=args.ffmpeg, ffprobe=args.ffprobe)
        elif args.command == "folding":
            from .folding import run_folding
            result = run_folding(args.output, source_dir=args.source_dir, science_python=args.science_python,
                                 blender=args.blender, ffmpeg=args.ffmpeg, ffprobe=args.ffprobe)
        elif args.command == "exercise-recovery":
            from .recovery import exercise_recovery
            profile = {"engine": "BLENDER_WORKBENCH", "width": args.width, "height": args.height, "fps": 24}
            result = exercise_recovery(args.scene, args.output, frames=list(range(1, args.frame_end + 1)),
                                       profile=profile, blender=args.blender, ffmpeg=args.ffmpeg, ffprobe=args.ffprobe)
        else:
            from .rcsb import RCSBClient
            client = RCSBClient(args.cache)
            if args.command == "pdb-search":
                result = client.search(args.query, start=args.start, rows=args.rows)
            elif args.command == "pdb-search-query":
                query = json.loads(Path(args.query_file).read_text(encoding="utf-8"))
                result = client.search_query(query, start=args.start, rows=args.rows, return_type=args.return_type)
            elif args.command == "pdb-metadata":
                result = client.metadata(args.accession, offline=args.offline)
            elif args.command == "pdb-candidates":
                from .rcsb_metadata import collect_candidate_metadata
                output = Path(args.output).resolve()
                if output.exists():
                    raise ValueError("output already exists")
                ids = json.loads(Path(args.ids_file).read_text(encoding="utf-8"))
                records = collect_candidate_metadata(client, ids, offline=args.offline)
                output.parent.mkdir(parents=True, exist_ok=True)
                with output.open("x", encoding="utf-8") as stream:
                    json.dump(records, stream, indent=2, ensure_ascii=False, allow_nan=False)
                    stream.write("\n")
                result = {"output": str(output), "count": len(records), "statuses": [r["status"] for r in records]}
            else:
                result = client.fetch(args.accession, assembly=args.assembly, offline=args.offline)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, RuntimeError, KeyError) as exc:
        print(json.dumps({"status": "error", "stage": args.command, "error": type(exc).__name__,
                          "message": str(exc), "recovery": "Inspect the input and job logs before retrying."}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
