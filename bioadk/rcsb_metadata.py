"""Batch RCSB entry discovery evidence and immutable local snapshots."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from .contracts import canonical_hash
from .pdb_ids import normalize_pdb_id
from .worker import atomic_json


DATA_QUERY = """query BioADKCandidates($ids:[String!]!){ entries(entry_ids:$ids){
  rcsb_id struct{title} exptl{method}
  rcsb_entry_info{resolution_combined}
  rcsb_accession_info{deposit_date initial_release_date revision_date}
  rcsb_primary_citation{title rcsb_journal_abbrev year pdbx_database_id_DOI}
  rcsb_entry_container_identifiers{polymer_entity_ids non_polymer_entity_ids branched_entity_ids assembly_ids}
  polymer_entities{rcsb_id rcsb_polymer_entity{pdbx_description pdbx_number_of_molecules}
    entity_poly{type rcsb_sample_sequence_length pdbx_seq_one_letter_code_can}
    rcsb_entity_source_organism{ncbi_scientific_name ncbi_taxonomy_id}
    rcsb_polymer_entity_container_identifiers{entity_id asym_ids auth_asym_ids
      reference_sequence_identifiers{database_name database_accession}}}
  nonpolymer_entities{rcsb_id rcsb_nonpolymer_entity{pdbx_description pdbx_number_of_molecules}
    rcsb_nonpolymer_entity_container_identifiers{entity_id asym_ids nonpolymer_comp_id auth_asym_ids}}
  branched_entities{rcsb_id rcsb_branched_entity{pdbx_description pdbx_number_of_molecules}
    rcsb_branched_entity_container_identifiers{entity_id asym_ids auth_asym_ids}}
  assemblies{rcsb_id rcsb_assembly_container_identifiers{entry_id assembly_id}
    rcsb_assembly_info{polymer_entity_instance_count nonpolymer_entity_instance_count polymer_composition}
    pdbx_struct_assembly{oligomeric_details oligomeric_count}
    pdbx_struct_assembly_gen{assembly_id oper_expression asym_id_list}}
} }"""

BATCH_SIZE = 20


def _now():
    return datetime.now(timezone.utc).isoformat()


def _list(value):
    return value if isinstance(value, list) else [] if value is None else [value]


def _dict(value):
    return value if isinstance(value, dict) else {}


def seal_candidate_record(record):
    """Return a content-addressed record. The digest excludes the digest field."""
    data = {k: v for k, v in record.items() if k != "record_sha256"}
    data.setdefault("canonical_accession", normalize_pdb_id(data["accession"]).canonical)
    return {**data, "record_sha256": canonical_hash(data)}


def verify_candidate_record(record, *, cache_dir=None):
    try:
        if not isinstance(record, dict) or record.get("schema_version") != 1:
            return False
        if normalize_pdb_id(record["accession"]).canonical != record["canonical_accession"]:
            return False
        if seal_candidate_record(record)["record_sha256"] != record["record_sha256"]:
            return False
        if cache_dir is not None:
            provenance = record["provenance"]
            digest = provenance["raw_sha256"]
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                return False
            relative = f"candidates/raw/{digest}.json"
            if provenance["raw_relative_path"] != relative:
                return False
            if hashlib.sha256((Path(cache_dir) / relative).read_bytes()).hexdigest() != digest:
                return False
        return True
    except (OSError, KeyError, TypeError, ValueError):
        return False


def candidate_metadata_index(records):
    if not isinstance(records, list) or not records:
        raise ValueError("candidate metadata must be a nonempty list")
    index = {}
    for record in records:
        if not verify_candidate_record(record):
            raise ValueError("candidate metadata failed its identity or hash check")
        key = record["canonical_accession"]
        if key in index and index[key]["record_sha256"] != record["record_sha256"]:
            raise ValueError("conflicting metadata snapshots for one entry")
        index[key] = record
    return index


def _write_once(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise RuntimeError(f"immutable snapshot is corrupt: {path}")


def _operation_count(expression):
    """Count products of PDBx assembly operator lists, or return unknown."""
    if not isinstance(expression, str):
        return None
    expression = re.sub(r"\s+", "", expression)
    if "(" in expression or ")" in expression:
        groups = re.findall(r"\(([^()]*)\)", expression)
        if not groups or "".join("(" + g + ")" for g in groups) != expression:
            return None
    else:
        groups = [expression]
    product = 1
    for group in groups:
        count = 0
        for token in group.split(","):
            span = re.fullmatch(r"([0-9]+)-([0-9]+)", token)
            if span:
                low, high = map(int, span.groups())
                if high < low:
                    return None
                count += high - low + 1
            elif re.fullmatch(r"[A-Za-z0-9_]+", token):
                count += 1
            else:
                return None
        product *= count
        if product > 1_000_000:
            return None
    return product


def _assembly_counts(generators, chain_entities):
    if not generators:
        return None, [], None
    counts, unknown = {}, set()
    for generator in generators:
        generator = _dict(generator)
        n = _operation_count(generator.get("oper_expression"))
        raw_chains = _list(generator.get("asym_id_list"))
        chains = [part.strip() for item in raw_chains if isinstance(item, str)
                  for part in item.split(",") if part.strip()]
        if n is None or not chains:
            unknown.add("unresolved assembly generator")
            continue
        for chain in chains:
            entity = chain_entities.get(chain)
            if entity is None:
                unknown.add(chain)
            else:
                counts[entity] = counts.get(entity, 0) + n
    known = dict(sorted(counts.items())) if counts else None
    return (None if unknown else known), sorted(unknown), known


def _belongs_to_entry(value, accession, separator):
    if not isinstance(value, str):
        return False
    parent, found, _ = value.rpartition(separator)
    try:
        return bool(found) and normalize_pdb_id(parent).canonical == normalize_pdb_id(accession).canonical
    except ValueError:
        return False


def _normalize_entry(entry):
    identifiers = _dict(entry.get("rcsb_entry_container_identifiers"))
    polymers, nonpolymers, branched, assemblies, missing = [], [], [], [], []
    chain_entities = {}
    for entity in _list(entry.get("polymer_entities")):
        entity = _dict(entity)
        if not _belongs_to_entry(entity.get("rcsb_id"), entry["rcsb_id"], "_"):
            missing.append("mismatched polymer entity identity")
            continue
        ids = _dict(entity.get("rcsb_polymer_entity_container_identifiers"))
        props, poly = _dict(entity.get("rcsb_polymer_entity")), _dict(entity.get("entity_poly"))
        entity_id = ids.get("entity_id")
        chains = _list(ids.get("asym_ids"))
        if entity_id is None:
            missing.append("polymer entity identifier")
            continue
        entity_id = str(entity_id)
        for chain in chains:
            if chain in chain_entities and chain_entities[chain] != entity_id:
                chain_entities[chain] = None
            else:
                chain_entities[chain] = entity_id
        organisms = [{"name": o.get("ncbi_scientific_name"), "taxonomy_id": o.get("ncbi_taxonomy_id")}
                     for o in map(_dict, _list(entity.get("rcsb_entity_source_organism")))]
        uniprot = sorted({r["database_accession"] for r in map(_dict, _list(ids.get("reference_sequence_identifiers")))
                          if str(r.get("database_name", "")).casefold() == "uniprot" and r.get("database_accession")})
        if not organisms:
            missing.append(f"polymer {entity_id} organism")
        if not uniprot:
            missing.append(f"polymer {entity_id} UniProt reference")
        polymers.append({"entity_id": entity_id, "description": props.get("pdbx_description"),
            "polymer_type": poly.get("type"), "sequence": poly.get("pdbx_seq_one_letter_code_can"),
            "sequence_length": poly.get("rcsb_sample_sequence_length"),
            "asymmetric_unit_copy_count": props.get("pdbx_number_of_molecules"),
            "label_asym_ids": chains, "author_asym_ids": _list(ids.get("auth_asym_ids")),
            "organisms": organisms, "uniprot": uniprot})
    for entity in _list(entry.get("nonpolymer_entities")):
        entity = _dict(entity)
        if not _belongs_to_entry(entity.get("rcsb_id"), entry["rcsb_id"], "_"):
            missing.append("mismatched nonpolymer entity identity")
            continue
        ids = _dict(entity.get("rcsb_nonpolymer_entity_container_identifiers"))
        props = _dict(entity.get("rcsb_nonpolymer_entity"))
        entity_id = ids.get("entity_id")
        if entity_id is None:
            missing.append("nonpolymer entity identifier")
            continue
        entity_id = str(entity_id)
        chains = _list(ids.get("asym_ids"))
        for chain in chains:
            if chain in chain_entities and chain_entities[chain] != entity_id:
                chain_entities[chain] = None
            else:
                chain_entities[chain] = entity_id
        nonpolymers.append({"entity_id": entity_id, "component_id": ids.get("nonpolymer_comp_id"),
            "description": props.get("pdbx_description"), "asymmetric_unit_copy_count": props.get("pdbx_number_of_molecules"),
            "label_asym_ids": chains, "author_asym_ids": _list(ids.get("auth_asym_ids"))})
    for entity in _list(entry.get("branched_entities")):
        entity = _dict(entity)
        if not _belongs_to_entry(entity.get("rcsb_id"), entry["rcsb_id"], "_"):
            missing.append("mismatched branched entity identity")
            continue
        ids = _dict(entity.get("rcsb_branched_entity_container_identifiers"))
        props = _dict(entity.get("rcsb_branched_entity"))
        if ids.get("entity_id") is None:
            missing.append("branched entity identifier")
            continue
        entity_id, chains = str(ids["entity_id"]), _list(ids.get("asym_ids"))
        for chain in chains:
            if chain in chain_entities and chain_entities[chain] != entity_id:
                chain_entities[chain] = None
            else:
                chain_entities[chain] = entity_id
        branched.append({"entity_id": entity_id, "description": props.get("pdbx_description"),
            "asymmetric_unit_copy_count": props.get("pdbx_number_of_molecules"),
            "label_asym_ids": chains, "author_asym_ids": _list(ids.get("auth_asym_ids"))})
    polymer_ids = {p["entity_id"] for p in polymers}
    for assembly in _list(entry.get("assemblies")):
        assembly = _dict(assembly)
        if not _belongs_to_entry(assembly.get("rcsb_id"), entry["rcsb_id"], "-"):
            missing.append("mismatched assembly identity")
            continue
        ids = _dict(assembly.get("rcsb_assembly_container_identifiers"))
        assembly_id = ids.get("assembly_id") or str(assembly.get("rcsb_id", "")).rpartition("-")[2]
        if not assembly_id:
            missing.append("assembly identifier")
            continue
        info, details = _dict(assembly.get("rcsb_assembly_info")), _dict(assembly.get("pdbx_struct_assembly"))
        generators = _list(assembly.get("pdbx_struct_assembly_gen"))
        counts, unknown, known = _assembly_counts(generators, chain_entities)
        polymer_counts = {k: v for k, v in (known or {}).items() if k in polymer_ids}
        polymer_total = info.get("polymer_entity_instance_count")
        polymer_verified = (known is not None and type(polymer_total) is int
                            and sum(polymer_counts.values()) == polymer_total)
        if counts is None:
            missing.append(f"assembly {assembly_id} entity copy counts")
        assemblies.append({"assembly_id": str(assembly_id), "polymer_instance_count": info.get("polymer_entity_instance_count"),
            "nonpolymer_instance_count": info.get("nonpolymer_entity_instance_count"),
            "composition": info.get("polymer_composition"), "oligomeric_details": details.get("oligomeric_details"),
            "oligomeric_count": details.get("oligomeric_count"), "generators": generators,
            "entity_copy_counts": counts, "known_entity_copy_counts": known,
            "polymer_entity_copy_counts": polymer_counts if polymer_verified else None,
            "unresolved_generator_chains": unknown})
    title = _dict(entry.get("struct")).get("title")
    methods = [m["method"] for m in map(_dict, _list(entry.get("exptl"))) if m.get("method")]
    resolution = _list(_dict(entry.get("rcsb_entry_info")).get("resolution_combined"))
    citation = _dict(entry.get("rcsb_primary_citation")) or None
    revision = _dict(entry.get("rcsb_accession_info")) or None
    if not title:
        missing.append("entry title")
    if not methods:
        missing.append("experimental method")
    resolution_applicable = any("DIFFRACTION" in method.upper() or "MICROSCOPY" in method.upper()
                                for method in methods)
    if not resolution and resolution_applicable:
        missing.append("resolution, if applicable")
    for name, actual in (("polymer_entity_ids", polymers), ("non_polymer_entity_ids", nonpolymers),
                         ("branched_entity_ids", branched),
                         ("assembly_ids", assemblies)):
        if len(_list(identifiers.get(name))) != len(actual):
            missing.append(name + " completeness")
    return {"entry": {"returned_id": entry["rcsb_id"], "title": title, "methods": methods,
                      "resolution_angstrom": resolution, "resolution_applicable": resolution_applicable,
                      "citation": citation, "revision": revision},
            "polymer_entities": sorted(polymers, key=lambda x: x["entity_id"]),
            "nonpolymer_entities": sorted(nonpolymers, key=lambda x: x["entity_id"]),
            "branched_entities": sorted(branched, key=lambda x: x["entity_id"]),
            "assemblies": sorted(assemblies, key=lambda x: x["assembly_id"]),
            "unavailable_fields": sorted(set(missing))}


def _unavailable(accession, message, *, provenance=None):
    return seal_candidate_record({"schema_version": 1, "accession": accession, "retrieved_at": _now() if provenance else None,
        "status": "unavailable", "entry": None, "polymer_entities": [], "nonpolymer_entities": [], "branched_entities": [],
        "assemblies": [], "unavailable_fields": ["entry metadata"], "errors": [message], "provenance": provenance})


def _cached(cache, accession):
    try:
        pointer = json.loads((cache / "candidates" / "index" / f"{accession}.json").read_text(encoding="utf-8"))
        digest = pointer["record_sha256"]
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            return None
        record = json.loads((cache / "candidates" / "records" / f"{digest}.json").read_text(encoding="utf-8"))
        if (record.get("record_sha256") == digest and verify_candidate_record(record, cache_dir=cache)
                and normalize_pdb_id(record["accession"]).canonical == normalize_pdb_id(accession).canonical):
            return record
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return None


def collect_candidate_metadata(client, ids: list[str], *, offline: bool = False) -> list[dict]:
    """Refresh explicitly online; offline reads only verified local snapshots.

    Duplicate aliases share one request and produce records in the input order.
    A failed batch never replaces a previously usable snapshot.
    """
    if not isinstance(ids, list) or not 1 <= len(ids) <= 1000:
        raise ValueError("provide a list of 1–1,000 PDB identifiers")
    requested = [normalize_pdb_id(value).accession for value in ids]
    unique = list(dict.fromkeys(requested))
    cache, results = Path(client.cache_dir), {}
    if offline:
        return [_cached(cache, value) or _unavailable(value, "No verified offline snapshot is available.")
                for value in requested]
    for start in range(0, len(unique), BATCH_SIZE):
        batch = unique[start:start + BATCH_SIZE]
        body = {"query": DATA_QUERY, "variables": {"ids": batch}}
        try:
            raw = client._request(client.graphql_url, body=json.dumps(body).encode("utf-8"), max_bytes=32 * 1024 * 1024)
        except (RuntimeError, OSError) as exc:
            for accession in batch:
                results[accession] = _unavailable(accession, f"RCSB request failed: {exc}")
            continue
        digest = hashlib.sha256(raw).hexdigest()
        relative = f"candidates/raw/{digest}.json"
        _write_once(cache / relative, raw)
        retrieved = _now()
        provenance = {"url": client.graphql_url, "retrieved_at": retrieved, "raw_sha256": digest,
                      "raw_relative_path": relative, "request_sha256": canonical_hash(body),
                      "request_ids": batch}
        try:
            response = json.loads(raw)
            rows = _dict(response.get("data")).get("entries")
            errors = _list(response.get("errors"))
            if not isinstance(rows, list):
                raise ValueError("missing entries")
        except (ValueError, TypeError, AttributeError):
            for accession in batch:
                results[accession] = _unavailable(accession, "Invalid or failed GraphQL response.", provenance=provenance)
            continue
        found = {}
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                continue
            try:
                key = normalize_pdb_id(row["rcsb_id"]).accession
            except (KeyError, ValueError):
                continue
            if key in batch:
                found[key] = (index, row)
        for accession in batch:
            if accession not in found:
                messages = "; ".join(str(_dict(e).get("message", "GraphQL error")) for e in errors)
                results[accession] = _unavailable(accession, messages or "Entry was not returned.", provenance=provenance)
                continue
            index, row = found[accession]
            row_errors = [_dict(e).get("message", "GraphQL error") for e in errors
                          if not _dict(e).get("path") or _dict(e)["path"][:2] == ["entries", index]]
            normalized = _normalize_entry(row)
            record = seal_candidate_record({"schema_version": 1, "accession": accession, "retrieved_at": retrieved,
                "status": "partial" if normalized["unavailable_fields"] or row_errors else "available",
                **normalized, "errors": row_errors, "provenance": provenance})
            record_digest = record["record_sha256"]
            encoded = (json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
            _write_once(cache / "candidates" / "records" / f"{record_digest}.json", encoded)
            atomic_json(cache / "candidates" / "index" / f"{accession}.json", {"record_sha256": record_digest})
            results[accession] = record
    return [results[value] for value in requested]
