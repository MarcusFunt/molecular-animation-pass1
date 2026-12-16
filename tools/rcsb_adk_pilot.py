"""Reproduce an AdK comparison from pinned Pass 2 assets and cached RCSB evidence."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from unittest.mock import patch

from bioadk.compare_view import build_comparison, install_viewer_assets
from bioadk.mmcif import prepare_mmcif
from bioadk.rcsb import RCSBClient
from bioadk.rcsb_metadata import collect_candidate_metadata
from bioadk.residue_mapping import map_residues
from bioadk.sequence_coordinates import fetch_sequence_alignment
from bioadk.selection import record_selection
from bioadk.structure_quality import assess_candidate, fetch_validation
from bioadk.structure_mapping import align_trace, transform_point


PINNED = {
    "4AKE": "fcb2ff49a3e255797fee277ce28e0acace67f6e6ddf432841f8451f00cbde9e9",
    "1AKE": "01f41b1b42318a1a5df7f650dbab881677aa0e8d825f7c42dd26ae16a94c0948",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True, help="Pass 2 assets directory")
    parser.add_argument("--metadata-cache", type=Path, required=True)
    parser.add_argument("--sequence-cache", type=Path, required=True)
    parser.add_argument("--quality-cache", type=Path, help="optional cached 4AKE validation report")
    parser.add_argument("--output", type=Path, required=True, help="new output directory")
    parser.add_argument("--molstar-package", type=Path, help="optional local Mol* 5.13.1 package")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    sources, chains = {}, {}
    for accession, expected in PINNED.items():
        path = (args.assets / (accession + ".cif")).resolve()
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"{accession}: pinned Pass 2 source hash mismatch")
        chains[accession] = prepare_mmcif(path, accession=accession)["chains"]["A"]
        sources[accession] = {"coordinate": {"accession": accession, "path": str(path),
            "sha256": expected, "assembly": None, "url": "local:pass2/assets/" + path.name},
            "assembly_id": "1", "chain_ids": ["A"], "annotations": [
                {"label_asym_id": "A", "label_seq_id": 10, "text": "Mapping review marker 10"}]}
    with patch.object(RCSBClient, "_request", side_effect=AssertionError("network used")):
        metadata = collect_candidate_metadata(RCSBClient(args.metadata_cache), ["1AKE", "4AKE"], offline=True)
        if any(c["status"] == "unavailable" for c in metadata):
            raise ValueError("verified metadata snapshots are required for both entries")
        client = RCSBClient(args.sequence_cache)
        refs = {side: fetch_sequence_alignment(client, accession, "1", offline=True)
                for side, accession in (("source", "4AKE"), ("target", "1AKE"))}
        mapping = map_residues(chains["4AKE"], chains["1AKE"], reference_mapping=refs)
        fit = align_trace(chains["4AKE"], chains["1AKE"], residue_mapping=mapping)
        points = ([r["coordinate_angstrom"] for r in chains["1AKE"]["residues"]]
                  + [transform_point(r["coordinate_angstrom"], fit) for r in chains["4AKE"]["residues"]])
        center = [(min(p[i] for p in points) + max(p[i] for p in points)) / 2 for i in range(3)]
        radius = max(math.dist(center, p) for p in points)
        camera = {"target": center, "position": [center[0], center[1], center[2] + radius * 2.35],
                  "up": [0, 1, 0]}
        options = {"sources": sources, "mappings": [mapping],
                   "fits": {"4AKE": {"reference_accession": "1AKE", "fit": fit}},
                   "cameras": {"1AKE": camera, "4AKE": camera}}
        first = build_comparison(metadata, args.output / "comparison", view_options=options)
        second = build_comparison(metadata, args.output / "reproduced", view_options=options)
        validation = (fetch_validation(RCSBClient(args.quality_cache), "4AKE", offline=True)
                      if args.quality_cache else None)
        assessments = []
        for candidate in metadata:
            accession = candidate["accession"]
            prepared = prepare_mmcif(sources[accession]["coordinate"]["path"], accession=accession,
                                     assembly="1", include_chains=["A"], assembly_from_deposited=True)
            assessments.append(assess_candidate(candidate, prepared, validation if accession == "4AKE" else None,
                requirements={"assembly_id": "1", "required_chain_ids": ["A"]}))
        intent = {"molecule": "ADENYLATE KINASE", "organism": "Escherichia coli", "mechanism": "domain motion"}
        candidates = [{"id": a, **intent} for a in ("1AKE", "4AKE")]
        draft = record_selection(intent, candidates, args.output / "selection-draft.json",
            candidate_metadata=metadata, assessments=assessments, mappings=[mapping],
            comparison=args.output / "comparison" / "comparison.json")
        for name, value in (("assessments.json", assessments), ("mappings.json", [mapping]),
                            ("intent.json", intent), ("candidates.json", candidates)):
            (args.output / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    if first != second:
        raise AssertionError("offline comparison manifests differ")
    if args.molstar_package:
        install_viewer_assets(args.molstar_package, args.output / "comparison")
    evidence = {"status": "passed", "network_disabled": True, "source_sha256": PINNED,
                "comparison_sha256": first["comparison_sha256"], "mapping_sha256": mapping["mapping_sha256"],
                "assessment_sha256": [a["assessment_sha256"] for a in assessments],
                "selection_status": draft["status"], "validation_4ake": bool(validation),
                "fit": fit["fit"], "scenes": [{k: c[k] for k in ("accession", "scene", "scene_sha256",
                    "assembly_id", "chain_ids", "missing_regions")} for c in first["candidates"]],
                "viewer_assets_installed": bool(args.molstar_package)}
    (args.output / "pilot-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
