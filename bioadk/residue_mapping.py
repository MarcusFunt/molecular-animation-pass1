"""Inspectable residue mappings with explicit numbering and ambiguity."""

from copy import deepcopy

from .contracts import canonical_hash
from .pdb_ids import normalize_pdb_id
from .sequence_coordinates import verify_sequence_snapshot


def _positions(chain):
    rows = chain.get("sequence_positions")
    if rows is None:
        residues = chain.get("residues", [])
        seq = chain.get("sequence", "")
        if len(seq) != len(residues):
            raise ValueError("observed sequence and residue counts differ")
        rows = [{"label_seq_id": r.get("label_seq_id"), "author_seq_id": r.get("author_seq_id"),
                 "insertion_code": r.get("insertion_code"), "component": r.get("component"),
                 "letter": seq[i], "observed": True, "coordinate_index": i, "altloc": r.get("altloc")}
                for i, r in enumerate(residues)]
    if not isinstance(rows, list) or not rows:
        raise ValueError("chain has no sequence positions")
    positions = {}
    residues = chain.get("residues", [])
    for row in rows:
        label = str(row.get("label_seq_id", ""))
        if not label.isdigit() or int(label) < 1 or label in positions:
            raise ValueError("invalid or duplicate polymer label sequence ID")
        index = row.get("coordinate_index")
        if row.get("observed"):
            if (type(index) is not int or not 0 <= index < len(residues)
                    or str(residues[index].get("label_seq_id")) != label
                    or residues[index].get("coordinate_angstrom") is None):
                raise ValueError("observed residue does not match its coordinate index")
        elif index is not None:
            raise ValueError("unobserved residue cannot have a coordinate index")
        letter = row.get("letter")
        if not isinstance(letter, str) or len(letter) != 1:
            raise ValueError("each sequence position needs one residue letter")
        positions[label] = {**row, "label_seq_id": label}
    return sorted(positions.values(), key=lambda p: int(p["label_seq_id"]))


def _identifier(chain, position):
    return {"entry_id": chain.get("entry_id"), "entity_id": chain.get("entity_id"),
            "label_asym_id": chain.get("label_asym_id"), "author_asym_id": chain.get("author_asym_id"),
            "assembly_id": chain.get("assembly_id"), "model_id": chain.get("model_id"),
            "chain_instance_id": chain.get("chain_instance_id"),
            **{k: position.get(k) for k in ("label_seq_id", "author_seq_id", "insertion_code",
                "component", "letter", "observed", "coordinate_index", "altloc", "numbering_conflict")}}


def _chain_identity(chain):
    return {k: chain.get(k) for k in ("entry_id", "entity_id", "label_asym_id",
                                      "author_asym_id", "assembly_id", "model_id", "chain_instance_id")}


def verify_mapping(record):
    try:
        body = {k: v for k, v in record.items() if k != "mapping_sha256"}
        return record.get("schema_version") == 1 and canonical_hash(body) == record["mapping_sha256"]
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


def _reference_positions(chain, snapshot):
    if not verify_sequence_snapshot(snapshot):
        raise ValueError("invalid Sequence Coordinates snapshot")
    entry, sep, entity = snapshot["query_id"].rpartition("_")
    if (not sep or not chain.get("entry_id") or not chain.get("entity_id")
            or normalize_pdb_id(entry).canonical != normalize_pdb_id(chain["entry_id"]).canonical
            or entity != str(chain["entity_id"])):
        raise ValueError("sequence snapshot belongs to a different PDB entity")
    if not chain.get("full_sequence") or snapshot["query_sequence"] != chain["full_sequence"]:
        raise ValueError("sequence snapshot does not match the declared polymer sequence")
    size = len(chain["full_sequence"])
    references, warnings = {}, []
    for alignment in snapshot["target_alignments"]:
        ref = alignment.get("target_id")
        if not isinstance(ref, str) or not ref or alignment.get("orientation") not in (None, "+"):
            warnings.append("An unsupported reference orientation or identifier was ignored.")
            continue
        mapping = references.setdefault(ref, {})
        for region in alignment.get("aligned_regions") or []:
            bounds = [region.get(k) for k in ("query_begin", "query_end", "target_begin", "target_end")]
            if (any(type(v) is not int for v in bounds) or not 1 <= bounds[0] <= bounds[1] <= size
                    or not 1 <= bounds[2] <= bounds[3] or bounds[1] - bounds[0] != bounds[3] - bounds[2]
                    or region.get("exon_shift") not in (None, 0)):
                warnings.append("An incomplete or non-contiguous reference region was ignored.")
                continue
            for offset in range(bounds[1] - bounds[0] + 1):
                mapping.setdefault(bounds[2] + offset, set()).add(bounds[0] + offset)
    return references, warnings


def map_residues(source_chain: dict, target_chain: dict, *, reference_mapping: dict | None = None) -> dict:
    source, target = _positions(source_chain), _positions(target_chain)
    s_by_label = {int(p["label_seq_id"]): p for p in source}
    t_by_label = {int(p["label_seq_id"]): p for p in target}
    edges, warnings, references = {}, [], {}
    method = "sequence_alignment"
    if reference_mapping is not None:
        if not isinstance(reference_mapping, dict) or set(reference_mapping) != {"source", "target"}:
            raise ValueError("reference_mapping requires source and target snapshots")
        sr, sw = _reference_positions(source_chain, reference_mapping["source"])
        tr, tw = _reference_positions(target_chain, reference_mapping["target"])
        warnings.extend(sw + tw)
        references = {k: v["snapshot_sha256"] for k, v in reference_mapping.items()}
        for ref in sorted(set(sr) & set(tr)):
            for position in sorted(set(sr[ref]) & set(tr[ref])):
                for s in sr[ref][position]:
                    for t in tr[ref][position]:
                        if s in s_by_label and t in t_by_label:
                            edges.setdefault((s, t), []).append({"reference_id": ref, "position": position})
        if edges:
            method = "rcsb_uniprot_reference"
        else:
            warnings.append("No shared usable UniProt positions; sequence alignment was used.")
    ambiguities = []
    if method == "sequence_alignment":
        from .structure_mapping import alignment_index_options
        s_seq = "".join(p["letter"] for p in source)
        t_seq = "".join(p["letter"] for p in target)
        options = alignment_index_options(s_seq, t_seq, polymer_type=source_chain.get("polymer_type", ""))
        if len(options) > 1:
            ambiguities.append({"reason": "multiple optimal sequence alignments",
                                "alternative_pair_counts": [len(o) for o in options]})
        else:
            for si, ti in options[0]:
                edges[(int(source[si]["label_seq_id"]), int(target[ti]["label_seq_id"]))] = []
        if not source_chain.get("sequence_complete") or not target_chain.get("sequence_complete"):
            warnings.append("At least one chain lacks a complete declared polymer sequence.")
    source_targets, target_sources = {}, {}
    for s, t in edges:
        source_targets.setdefault(s, set()).add(t)
        target_sources.setdefault(t, set()).add(s)
    ambiguous_s = {s for s, ts in source_targets.items() if len(ts) > 1}
    ambiguous_t = {t for t, ss in target_sources.items() if len(ss) > 1}
    for s in sorted(ambiguous_s):
        ambiguities.append({"source_label_seq_id": str(s), "target_label_seq_ids": [str(t) for t in sorted(source_targets[s])]})
    for t in sorted(ambiguous_t):
        ambiguities.append({"target_label_seq_id": str(t), "source_label_seq_ids": [str(s) for s in sorted(target_sources[t])]})
    pairs = []
    for (s, t), evidence in sorted(edges.items()):
        if s in ambiguous_s or t in ambiguous_t:
            continue
        sp, tp = s_by_label[s], t_by_label[t]
        pairs.append({"source": _identifier(source_chain, sp), "target": _identifier(target_chain, tp),
                      "reference_positions": evidence, "same_residue": sp["letter"] == tp["letter"]})
    used_s = {int(p["source"]["label_seq_id"]) for p in pairs}
    used_t = {int(p["target"]["label_seq_id"]) for p in pairs}
    identity = sum(p["same_residue"] for p in pairs) / len(pairs) if pairs else None
    observed_both = sum(p["source"]["observed"] and p["target"]["observed"] for p in pairs)
    if identity is not None and identity < 0.7:
        warnings.append("Sequence identity is below 70 percent; review the mapping.")
    if any(p.get("numbering_conflict") for p in source + target):
        warnings.append("Coordinate and sequence-scheme author numbering disagree at some positions.")
    result = {"schema_version": 1, "method": method,
        "status": "ambiguous" if ambiguities else "mapped" if pairs else "unmapped",
        "source_chain": _chain_identity(source_chain), "target_chain": _chain_identity(target_chain),
        "source_chain_sha256": canonical_hash(source_chain), "target_chain_sha256": canonical_hash(target_chain),
        "reference_snapshot_sha256": references, "pairs": pairs, "ambiguities": ambiguities,
        "unmapped_source": [_identifier(source_chain, p) for p in source if int(p["label_seq_id"]) not in used_s],
        "unmapped_target": [_identifier(target_chain, p) for p in target if int(p["label_seq_id"]) not in used_t],
        "coverage": {"source_positions": len(source), "target_positions": len(target), "mapped": len(pairs),
            "source_fraction": len(pairs) / len(source), "target_fraction": len(pairs) / len(target),
            "observed_in_both": observed_both, "identity_fraction": identity},
        "warnings": warnings, "biological_review": "required"}
    if reference_mapping is not None:
        result["reference_snapshots"] = deepcopy(reference_mapping)
    return {**result, "mapping_sha256": canonical_hash(result)}


def match_chain_candidates(source_chain, target_chains, *, reference_mappings=None):
    if not isinstance(target_chains, list) or not target_chains:
        raise ValueError("provide target chains")
    candidates = []
    for target in target_chains:
        identity = target.get("chain_instance_id")
        if not identity:
            raise ValueError("target chain needs an explicit instance identity")
        mapping = map_residues(source_chain, target, reference_mapping=(reference_mappings or {}).get(identity))
        c = mapping["coverage"]
        score = (c["identity_fraction"] or 0, c["source_fraction"], c["target_fraction"])
        candidates.append({"chain_instance_id": identity, "score": list(score), "mapping": mapping})
    candidates.sort(key=lambda c: (tuple(-v for v in c["score"]), c["chain_instance_id"]))
    best = [c for c in candidates if c["score"] == candidates[0]["score"]]
    unique = len(best) == 1 and best[0]["mapping"]["status"] == "mapped"
    return {"status": "unique" if unique else "ambiguous", "chosen_chain": best[0]["chain_instance_id"] if unique else None,
            "candidates": candidates, "biological_review": "required"}
