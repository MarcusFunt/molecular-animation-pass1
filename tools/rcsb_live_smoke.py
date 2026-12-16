"""Explicit online smoke test for RCSB search and candidate metadata."""

import argparse
import json
from pathlib import Path
import time

from bioadk.rcsb import RCSBClient
from bioadk.rcsb_metadata import collect_candidate_metadata
from bioadk.rcsb_query import RESOLUTION, UNIPROT, build_attribute_query


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True, help="directory for immutable public responses")
    parser.add_argument("--output", type=Path, required=True, help="new JSON evidence file")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    client = RCSBClient(args.cache)
    query = build_attribute_query([
        {"attribute": UNIPROT, "operator": "exact_match", "value": "P69441"},
        {"attribute": RESOLUTION, "operator": "less_or_equal", "value": 2.5},
    ])
    result = {"schema_version": 1}
    start = time.monotonic()
    try:
        result["search"] = client.search_query(query, rows=3, return_type="polymer_entity")
        result["candidates"] = collect_candidate_metadata(client, ["4AKE", "1AKE", "4HHB"])
        result["offline_matches"] = result["candidates"] == collect_candidate_metadata(
            client, ["4AKE", "1AKE", "4HHB"], offline=True)
        result["status"] = ("passed" if result["offline_matches"] and
                            all(r["status"] != "unavailable" for r in result["candidates"]) else "partial")
    except (OSError, ValueError, RuntimeError) as exc:
        result.update(status="failed", error=f"{type(exc).__name__}: {exc}")
    result["elapsed_seconds"] = round(time.monotonic() - start, 3)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
    print(f"{result['status']}: {args.output}")
    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
