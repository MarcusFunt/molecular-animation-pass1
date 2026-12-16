"""Pinned RCSB Sequence Coordinates alignments for PDB polymer entities."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from .contracts import canonical_hash
from .pdb_ids import normalize_pdb_id
from .rcsb_metadata import _write_once
from .worker import atomic_json


ALIGNMENT_QUERY = """query BioADKAlignment($from:SequenceReference!,$to:SequenceReference!,$queryId:String!){
  alignments(from:$from,to:$to,queryId:$queryId){query_sequence alignment_length
    target_alignments{target_id orientation coverage{query_coverage query_length target_coverage target_length}
      aligned_regions{query_begin query_end target_begin target_end exon_shift}}}
}"""


def verify_sequence_snapshot(record, *, cache_dir=None):
    try:
        body = {k: v for k, v in record.items() if k != "snapshot_sha256"}
        digest = record["provenance"]["raw_sha256"]
        if (record["schema_version"] != 1 or record["from"] != "PDB_ENTITY" or record["to"] != "UNIPROT"
                or canonical_hash(body) != record["snapshot_sha256"]
                or not re.fullmatch(r"[0-9a-f]{64}", digest)
                or record["provenance"]["raw_relative_path"] != f"sequence-coordinates/raw/{digest}.json"):
            return False
        if cache_dir is not None:
            raw = (Path(cache_dir) / record["provenance"]["raw_relative_path"]).read_bytes()
            return hashlib.sha256(raw).hexdigest() == digest
        return True
    except (AttributeError, OSError, TypeError, ValueError, KeyError):
        return False


def fetch_sequence_alignment(client, accession, entity_id, *, offline=False):
    identifier = normalize_pdb_id(accession)
    if not identifier.legacy:
        raise ValueError("the current Sequence Coordinates PDB_ENTITY interface requires a legacy ID; use sequence alignment")
    if not isinstance(entity_id, str) or not re.fullmatch(r"[1-9][0-9]*", entity_id):
        raise ValueError("entity_id must be a positive numeric string")
    query_id = f"{identifier.legacy}_{entity_id}"
    cache = Path(client.cache_dir)
    index = cache / "sequence-coordinates" / "index" / f"{query_id}.json"
    if offline:
        try:
            digest = json.loads(index.read_text(encoding="utf-8"))["snapshot_sha256"]
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError("invalid snapshot pointer")
            record = json.loads((cache / "sequence-coordinates" / "records" / f"{digest}.json").read_text(encoding="utf-8"))
            if (not verify_sequence_snapshot(record, cache_dir=cache) or record["snapshot_sha256"] != digest
                    or record["query_id"] != query_id):
                raise ValueError("invalid sequence snapshot")
            return record
        except (OSError, KeyError, TypeError, ValueError) as exc:
            raise RuntimeError(f"no verified offline sequence mapping for {query_id}") from exc
    body = {"query": ALIGNMENT_QUERY, "variables": {"from": "PDB_ENTITY", "to": "UNIPROT", "queryId": query_id}}
    raw = client._request(client.sequence_url, body=json.dumps(body).encode("utf-8"), max_bytes=16 * 1024 * 1024)
    digest = hashlib.sha256(raw).hexdigest()
    relative = f"sequence-coordinates/raw/{digest}.json"
    _write_once(cache / relative, raw)
    try:
        response = json.loads(raw)
        if response.get("errors"):
            raise ValueError("GraphQL errors")
        alignment = response["data"]["alignments"]
        if (not isinstance(alignment, dict) or not isinstance(alignment.get("query_sequence"), str)
                or not isinstance(alignment.get("target_alignments"), list)):
            raise ValueError("missing alignment data")
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise RuntimeError(f"invalid Sequence Coordinates response for {query_id}") from exc
    record = {"schema_version": 1, "query_id": query_id, "from": "PDB_ENTITY", "to": "UNIPROT",
              "query_sequence": alignment["query_sequence"], "alignment_length": alignment.get("alignment_length"),
              "target_alignments": alignment["target_alignments"],
              "provenance": {"url": client.sequence_url, "raw_sha256": digest, "raw_relative_path": relative,
                             "request_sha256": canonical_hash(body), "retrieved_at": datetime.now(timezone.utc).isoformat()}}
    snapshot = canonical_hash(record)
    record["snapshot_sha256"] = snapshot
    encoded = (json.dumps(record, indent=2, allow_nan=False) + "\n").encode()
    _write_once(cache / "sequence-coordinates" / "records" / f"{snapshot}.json", encoded)
    atomic_json(index, {"snapshot_sha256": snapshot})
    return record
