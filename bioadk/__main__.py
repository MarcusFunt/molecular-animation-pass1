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
    select.add_argument("--assessments", help="JSON scientific assessments to bind to the selection")
    select.add_argument("--mappings", help="JSON residue mappings to bind to the selection")
    select.add_argument("--assembly", help="documented assembly ID for the chosen candidate")
    select.add_argument("--entity", help="matching polymer entity ID when more than one matches")
    select.add_argument("--verified", action="store_true", help="require passed quality, coverage and bound residue mapping evidence")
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
    discovery = sub.add_parser("pdb-discover", help="search and assess candidates in one bounded run")
    discovery.add_argument("request", help="JSON discovery request")
    discovery.add_argument("--cache", required=True)
    discovery.add_argument("--output", required=True, help="new directory for discovery evidence")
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
    recheck = sub.add_parser("pdb-recheck", help="recheck entity-scoped conditions on pinned metadata")
    recheck.add_argument("metadata", help="JSON array of candidate records")
    recheck.add_argument("conditions", help="JSON array of entity-scoped AND conditions")
    validation = sub.add_parser("pdb-validation", help="retrieve or reuse a wwPDB validation report")
    validation.add_argument("accession")
    validation.add_argument("--cache", required=True)
    validation.add_argument("--offline", action="store_true")
    validation.add_argument("--archive", choices=("current", "beta"))
    assess = sub.add_parser("pdb-assess", help="assess candidate evidence for a requested shot")
    assess.add_argument("candidate_file", help="JSON candidate record or array of records")
    assess.add_argument("--prepared")
    assess.add_argument("--validation")
    assess.add_argument("--requirements")
    assess.add_argument("--output", required=True, help="new JSON output file")
    fetch = sub.add_parser("pdb-fetch", help="retrieve or reuse a PDB coordinate file")
    fetch.add_argument("accession")
    fetch.add_argument("--cache", required=True)
    fetch.add_argument("--assembly")
    fetch.add_argument("--offline", action="store_true")
    prepare_pdb = sub.add_parser("pdb-prepare", help="prepare a pinned mmCIF structure for review")
    prepare_pdb.add_argument("accession")
    prepare_pdb.add_argument("--cache", required=True)
    prepare_pdb.add_argument("--assembly")
    prepare_pdb.add_argument("--assembly-from-deposited", action="store_true",
        help="use deposited coordinates and select the assembly's chains without expanding copies")
    prepare_pdb.add_argument("--model", type=int, help="explicit coordinate model identifier")
    prepare_pdb.add_argument("--chain", action="append", dest="chains")
    prepare_pdb.add_argument("--download", action="store_true", help="allow fetching missing coordinates")
    prepare_pdb.add_argument("--output", required=True, help="new JSON output file")
    sequence = sub.add_parser("pdb-sequence-map", help="retrieve or reuse a PDB entity to UniProt mapping")
    sequence.add_argument("accession")
    sequence.add_argument("entity")
    sequence.add_argument("--cache", required=True)
    sequence.add_argument("--offline", action="store_true")
    mapping = sub.add_parser("pdb-map", help="map two prepared chains for scientific review")
    mapping.add_argument("source")
    mapping.add_argument("target")
    mapping.add_argument("--source-chain", required=True)
    mapping.add_argument("--target-chain", required=True)
    mapping.add_argument("--source-reference")
    mapping.add_argument("--target-reference")
    mapping.add_argument("--fit", action="store_true")
    mapping.add_argument("--output", required=True, help="new JSON output file")
    comparison = sub.add_parser("pdb-compare", help="build a pinned molecular comparison")
    comparison.add_argument("metadata", help="JSON array of candidate metadata")
    comparison.add_argument("--options", required=True, help="JSON source, assembly, chain and view choices")
    comparison.add_argument("--output", required=True, help="new comparison directory")
    viewer = sub.add_parser("pdb-viewer-assets", help="copy the pinned local Mol* viewer build")
    viewer.add_argument("comparison", help="comparison directory")
    viewer.add_argument("--molstar-package", required=True, help="local Mol* 5.13.1 package directory")
    view_validation = sub.add_parser("pdb-validate-views", help="validate scenes with pinned MolViewSpec")
    view_validation.add_argument("comparison", help="comparison directory")
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            result = api.validate_file(args.kind, args.path)
        elif args.command == "select":
            intent = json.loads(Path(args.intent).read_text(encoding="utf-8"))
            candidates = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
            evidence = json.loads(Path(args.metadata).read_text(encoding="utf-8")) if args.metadata else None
            assessments = json.loads(Path(args.assessments).read_text(encoding="utf-8")) if args.assessments else None
            mappings = json.loads(Path(args.mappings).read_text(encoding="utf-8")) if args.mappings else None
            if args.record:
                from .selection import record_selection
                result = record_selection(intent,candidates,args.record,source_lock=args.source_lock,
                    comparison=args.comparison,choice=args.choose,reason=args.reason,reviewer=args.reviewer,
                    candidate_metadata=evidence,chosen_assembly=args.assembly,chosen_entity=args.entity,
                    assessments=assessments,mappings=mappings,require_verified=args.verified)
            elif any((args.source_lock,args.comparison,args.choose,args.reason,args.reviewer,args.assembly,args.entity,args.assessments,args.mappings,args.verified)):
                raise ValueError("selection evidence and decisions require --record")
            else:
                result = api.select_candidates(intent,candidates,candidate_metadata=evidence)
        elif args.command == "pdb-recheck":
            from .rcsb_query import recheck_candidate_entities
            metadata = json.loads(Path(args.metadata).read_text(encoding="utf-8"))
            conditions = json.loads(Path(args.conditions).read_text(encoding="utf-8"))
            result = recheck_candidate_entities(metadata, conditions)
        elif args.command == "pdb-compare":
            from .compare_view import build_comparison
            metadata = json.loads(Path(args.metadata).read_text(encoding="utf-8"))
            options = json.loads(Path(args.options).read_text(encoding="utf-8"))
            result = build_comparison(metadata, Path(args.output), view_options=options)
        elif args.command == "pdb-viewer-assets":
            from .compare_view import install_viewer_assets
            result = install_viewer_assets(Path(args.molstar_package), Path(args.comparison))
        elif args.command == "pdb-validate-views":
            from .compare_view import validate_molviewspec
            result = validate_molviewspec(Path(args.comparison))
        elif args.command == "pdb-map":
            from .residue_mapping import map_residues
            from .structure_mapping import align_trace
            if bool(args.source_reference) != bool(args.target_reference):
                raise ValueError("supply both reference snapshots or neither")
            def read_mapping_file(path):
                return json.loads(Path(path).read_text(encoding="utf-8"))
            source = read_mapping_file(args.source)["chains"][args.source_chain]
            target = read_mapping_file(args.target)["chains"][args.target_chain]
            refs = ({"source": read_mapping_file(args.source_reference), "target": read_mapping_file(args.target_reference)}
                    if args.source_reference else None)
            mapped = map_residues(source, target, reference_mapping=refs)
            data = {"mapping": mapped, "fit": align_trace(source, target, residue_mapping=mapped) if args.fit else None}
            output = Path(args.output).resolve()
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("x", encoding="utf-8") as stream:
                json.dump(data, stream, indent=2, allow_nan=False)
                stream.write("\n")
            result = {"output": str(output), "mapping_sha256": mapped["mapping_sha256"], "status": mapped["status"]}
        elif args.command == "pdb-assess":
            from .structure_quality import assess_candidate
            def read_json(path):
                return json.loads(Path(path).read_text(encoding="utf-8")) if path else None
            records = read_json(args.candidate_file)
            records = records if isinstance(records, list) else [records]
            prepared, validation = read_json(args.prepared), read_json(args.validation)
            if not records or (len(records) != 1 and (prepared is not None or validation is not None)):
                raise ValueError("prepared and validation files require exactly one candidate")
            requirements = read_json(args.requirements)
            assessed = [assess_candidate(c, prepared, validation, requirements=requirements) for c in records]
            output = Path(args.output).resolve()
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("x", encoding="utf-8") as stream:
                json.dump(assessed, stream, indent=2, allow_nan=False)
                stream.write("\n")
            result = {"output": str(output), "count": len(assessed)}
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
            elif args.command == "pdb-discover":
                from .discovery import run_discovery
                request = json.loads(Path(args.request).read_text(encoding="utf-8"))
                report = run_discovery(request, client, args.output)
                result = {"output": str(Path(args.output).resolve()), "count": len(report["candidates"]),
                          "truncated": report["truncated"], "selection_status": report["selection_status"]}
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
            elif args.command == "pdb-validation":
                from .structure_quality import fetch_validation
                result = fetch_validation(client, args.accession, offline=args.offline, archive=args.archive)
            elif args.command == "pdb-prepare":
                from .mmcif import prepare_mmcif
                output = Path(args.output).resolve()
                if output.exists():
                    raise ValueError("output already exists")
                if args.assembly_from_deposited and not args.assembly:
                    raise ValueError("--assembly-from-deposited requires --assembly")
                source = client.fetch(args.accession, assembly=None if args.assembly_from_deposited else args.assembly,
                                      offline=not args.download)
                prepared = prepare_mmcif(source["path"], accession=source["accession"],
                    assembly=args.assembly, include_chains=args.chains, model=args.model,
                    assembly_from_deposited=args.assembly_from_deposited)
                prepared["source_record"] = {k: source.get(k) for k in
                    ("accession", "assembly", "url", "retrieved_at", "sha256")}
                output.parent.mkdir(parents=True, exist_ok=True)
                with output.open("x", encoding="utf-8") as stream:
                    json.dump(prepared, stream, indent=2, allow_nan=False)
                    stream.write("\n")
                result = {"output": str(output), "source_sha256": source["sha256"],
                          "chain_ids": sorted(prepared["chains"])}
            elif args.command == "pdb-sequence-map":
                from .sequence_coordinates import fetch_sequence_alignment
                result = fetch_sequence_alignment(client, args.accession, args.entity, offline=args.offline)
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
