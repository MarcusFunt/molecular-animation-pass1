"""Bounded RCSB PDB discovery and immutable local retrieval."""

from datetime import datetime, timedelta, timezone
from http.client import IncompleteRead
import hashlib
import json
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import uuid

from .contracts import canonical_hash
from .pdb_ids import cif_identity, normalize_pdb_id
from .rcsb_query import validate_query
from .worker import atomic_json, sha256_file


def _accession(value):
    return normalize_pdb_id(value).accession


def _search_identifier(value, kind):
    if kind == "entry":
        return _accession(value)
    if not isinstance(value, str):
        raise ValueError("invalid RCSB result identifier")
    separator = "." if kind == "polymer_instance" else "-" if kind == "assembly" else "_"
    accession, found, suffix = value.rpartition(separator)
    pattern = r"[A-Za-z0-9]+" if kind == "polymer_instance" else r"[1-9][0-9]*"
    if not found or not re.fullmatch(pattern, suffix, flags=re.ASCII):
        raise ValueError("invalid RCSB result identifier")
    return _accession(accession) + separator + suffix


def _now():
    return datetime.now(timezone.utc)


def _basic_cif(data, accession, *, assembly=False):
    """Check a downloaded coordinate document against its requested entry.

    RCSB's biological-assembly CIF endpoint writes generated files with the
    placeholder block name ``data_XXXX`` (and sometimes omits ``_entry.id``).
    The URL and cached accession bind those files to the requested entry, so
    assembly mode accepts that format only when coordinates and a structure
    title are present. Ordinary entry files still require their accession in
    the data-block name.
    """
    return cif_identity(data, accession, assembly=assembly)["status"] != "rejected"


class RCSBClient:
    def __init__(self, cache_dir, *, search_url="https://search.rcsb.org/rcsbsearch/v2/query",
                 data_url="https://data.rcsb.org/rest/v1/core/entry",
                 files_url="https://files.rcsb.org/download", graphql_url="https://data.rcsb.org/graphql",
                 sequence_url="https://sequence-coordinates.rcsb.org/graphql",
                 retry_delay=0.25, timeout=20):
        self.cache_dir = Path(cache_dir).resolve()
        self.search_url, self.data_url, self.files_url = search_url, data_url.rstrip("/"), files_url.rstrip("/")
        self.graphql_url = graphql_url
        self.sequence_url = sequence_url
        self.retry_delay, self.timeout = retry_delay, timeout

    def _request(self, url, *, body=None, max_bytes=8 * 1024 * 1024):
        headers = {"User-Agent": "BioADK/0.1 (local research toolkit)", "Accept": "application/json, chemical/x-mmcif, */*"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(url, data=body, headers=headers)
        for attempt in range(3):
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    if response.status == 204:
                        return b""
                    declared = response.headers.get("Content-Length")
                    if declared is not None and (not declared.isdigit() or int(declared) > max_bytes):
                        raise RuntimeError("invalid or oversized source Content-Length")
                    data = response.read(max_bytes + 1)
                    if len(data) > max_bytes:
                        raise RuntimeError("source response exceeded the download limit")
                    if declared is not None and len(data) != int(declared):
                        raise IncompleteRead(data, int(declared) - len(data))
                    return data
            except HTTPError as exc:
                if exc.code not in {429, 500, 502, 503, 504} or attempt == 2:
                    raise RuntimeError(f"RCSB request failed with HTTP {exc.code}") from exc
            except (URLError, TimeoutError, OSError, IncompleteRead) as exc:
                if attempt == 2:
                    raise RuntimeError(f"RCSB request failed: {exc}") from exc
            time.sleep(self.retry_delay * (2 ** attempt))
        raise RuntimeError("RCSB request failed")

    def search(self, text, *, start=0, rows=10):
        if not isinstance(text, str) or not text.strip() or len(text) > 500:
            raise ValueError("search text must contain 1–500 characters")
        query = {"type": "terminal", "service": "full_text", "parameters": {"value": text.strip()}}
        return self.search_query(query, start=start, rows=rows)

    def search_query(self, query: dict, *, start: int = 0, rows: int = 10,
                     return_type: str = "entry") -> dict:
        validate_query(query)
        if return_type not in {"entry", "polymer_entity", "polymer_instance", "assembly", "non_polymer_entity"}:
            raise ValueError("unsupported RCSB return type")
        if type(start) is not int or type(rows) is not int or start < 0 or not 1 <= rows <= 100 or start + rows > 10000:
            raise ValueError("pagination must have start >= 0, 1–100 rows and remain within 10,000 hits")
        request = {"query": query, "return_type": return_type,
                   "request_options": {"paginate": {"start": start, "rows": rows}}}
        data = self._request(self.search_url, body=json.dumps(request).encode("utf-8"))
        try:
            response = json.loads(data) if data else {"total_count": 0, "result_set": []}
            if not isinstance(response, dict) or type(response.get("total_count")) is not int or response["total_count"] < 0:
                raise ValueError("invalid result count")
            results = response.get("result_set", [] if response["total_count"] == 0 else None)
            if not isinstance(results, list) or len(results) > rows:
                raise ValueError("invalid result set")
            ids = [_search_identifier(item["identifier"], return_type) for item in results]
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise RuntimeError("RCSB returned invalid search results") from exc
        offset = start + len(ids)
        warnings = list(response.get("warnings", [])) if isinstance(response.get("warnings", []), list) else []
        if not ids and start < response["total_count"]:
            warnings.append("RCSB returned an empty page before the reported total.")
        if offset >= 10000 and offset < response["total_count"]:
            warnings.append("The local 10,000-hit pagination limit was reached.")
        next_offset = offset if ids and offset < min(response["total_count"], 10000) else None
        from .rcsb_metadata import _write_once
        digest = hashlib.sha256(data).hexdigest()
        relative = f"search/raw/{digest}.body"
        _write_once(self.cache_dir / relative, data)
        retrieved = _now().isoformat()
        return {"schema_version": 2, "query": request, "request_options": request["request_options"],
                "retrieved_at": retrieved, "total_count": response["total_count"],
                "candidate_ids": ids, "identifier_type": return_type, "next_offset": next_offset,
                "provenance": {"url": self.search_url, "retrieved_at": retrieved, "raw_sha256": digest,
                    "raw_relative_path": relative, "request_sha256": canonical_hash(request)},
                "warnings": warnings,
                "scope_warning": "Entry-level matches may combine different entities; recheck candidate metadata.",
                "notice": "Search hits are leads; identity, assemblies, evidence and rights require review."}

    def metadata(self, accession, *, offline=False):
        accession = _accession(accession)
        path = self.cache_dir / "metadata" / f"{accession}.json"
        try:
            cached = json.loads(path.read_text(encoding="utf-8"))
            if (_accession(cached["metadata"].get("rcsb_id", "")) != accession
                    or canonical_hash(cached["metadata"]) != cached["metadata_sha256"]):
                raise ValueError("metadata cache identity mismatch")
            age = _now() - datetime.fromisoformat(cached["retrieved_at"])
            stale = age > timedelta(days=7)
            if offline or not stale:
                return {**cached, "reused": True, "stale": stale}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        if offline:
            raise RuntimeError(f"no verified offline metadata for {accession}")
        try:
            metadata = json.loads(self._request(f"{self.data_url}/{accession}"))
            if _accession(metadata.get("rcsb_id", "")) != accession:
                raise ValueError("entry identity mismatch")
        except (ValueError, TypeError, AttributeError) as exc:
            raise RuntimeError(f"invalid metadata for {accession}") from exc
        record = {"schema_version": 1, "accession": accession, "retrieved_at": _now().isoformat(),
                  "metadata": metadata, "metadata_sha256": canonical_hash(metadata)}
        atomic_json(path, record)
        return {**record, "reused": False, "stale": False}

    def fetch(self, accession, *, assembly=None, offline=False):
        accession = _accession(accession)
        if assembly is not None and (not isinstance(assembly, str) or not re.fullmatch(r"[1-9][0-9]{0,3}", assembly)):
            raise ValueError("assembly must be a positive numeric ID")
        name = accession + (f"-assembly{assembly}" if assembly else "")
        index = self.cache_dir / "records" / f"{name}.json"
        try:
            record = json.loads(index.read_text(encoding="utf-8"))
            cached = (self.cache_dir / record["relative_path"]).resolve()
            if (not cached.is_relative_to(self.cache_dir) or not cached.is_file()
                    or record["accession"] != accession or record["assembly"] != assembly
                    or sha256_file(cached) != record["sha256"]
                    or not _basic_cif(cached.read_bytes(), accession, assembly=assembly is not None)):
                raise ValueError("cached coordinate file failed validation")
            return {**record, "path": str(cached), "reused": True}
        except (OSError, ValueError, KeyError, TypeError):
            pass
        if offline:
            raise RuntimeError(f"no verified offline coordinate file for {name}")
        url = f"{self.files_url}/{name}.cif"
        data = self._request(url, max_bytes=100 * 1024 * 1024)
        if not _basic_cif(data, accession, assembly=assembly is not None):
            raise RuntimeError("download is not a recognizable PDBx/mmCIF coordinate file")
        import hashlib
        digest = hashlib.sha256(data).hexdigest()
        directory = self.cache_dir / "files"
        directory.mkdir(parents=True, exist_ok=True)
        destination = directory / f"{digest}.cif"
        if destination.exists() and sha256_file(destination) != digest:
            destination = directory / f"{digest}-recovered-{uuid.uuid4().hex}.cif"
        if not destination.exists():
            temporary = directory / (uuid.uuid4().hex + ".partial")
            try:
                temporary.write_bytes(data)
                os.replace(temporary, destination)
            finally:
                if temporary.exists():
                    temporary.unlink()
        record = {"schema_version": 1, "accession": accession,
                  "canonical_accession": normalize_pdb_id(accession).canonical,
                  "coordinate_identity": cif_identity(data, accession, assembly=assembly is not None),
                  "assembly": assembly, "url": url,
                  "retrieved_at": _now().isoformat(), "sha256": digest,
                  "relative_path": str(destination.relative_to(self.cache_dir)),
                  "validation": "mmCIF identity and coordinate markers; generated assemblies may require URL provenance",
                  "rights": "unresolved"}
        atomic_json(index, record)
        return {**record, "path": str(destination), "reused": False}
