"""PDB identifier normalization and conservative coordinate identity checks."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class PdbIdentifier:
    canonical: str
    original: str
    legacy: str | None

    @property
    def accession(self):
        """Use the historical spelling for existing caches and source locks."""
        return self.legacy or self.canonical


def normalize_pdb_id(value: str) -> PdbIdentifier:
    if not isinstance(value, str):
        raise ValueError("PDB identifier must be a string")
    if re.fullmatch(r"[0-9][A-Za-z0-9]{3}", value, flags=re.ASCII):
        return PdbIdentifier("pdb_0000" + value.lower(), value, value.upper())
    if re.fullmatch(r"pdb_[A-Za-z0-9]{8}", value, flags=re.IGNORECASE | re.ASCII):
        suffix = value[4:].lower()
        legacy = suffix[4:].upper() if re.fullmatch(r"0000[0-9][a-z0-9]{3}", suffix) else None
        return PdbIdentifier("pdb_" + suffix, value, legacy)
    raise ValueError("PDB identifier must be four legacy characters or pdb_ followed by eight alphanumerics")


def cif_identity(data: bytes, accession: str, *, assembly=False) -> dict:
    """Check available identifiers. Generated assemblies may lack an entry ID.

    A provenance-only result requires a caller to retain the requested URL
    and hash. It cannot independently establish the identity of the bytes.
    """
    expected = normalize_pdb_id(accession).canonical
    result = {"status": "rejected", "block_id": None, "entry_id": None}
    if not isinstance(data, bytes) or b"_atom_site." not in data.lower():
        return result
    header = re.match(rb"\s*data_([^\s#]+)", data, flags=re.IGNORECASE)
    if not header:
        return result
    try:
        block = header.group(1).decode("ascii")
        result["block_id"] = block
        item = re.search(rb"(?im)^\s*_entry\.id\s+(?:'([^'\r\n]+)'|\"([^\"\r\n]+)\"|([^\s#]+))", data)
        if item:
            entry = next(v for v in item.groups() if v is not None).decode("ascii")
            result["entry_id"] = entry
            if entry.upper() != "XXXX":
                if normalize_pdb_id(entry).canonical != expected:
                    return result
    except (ValueError, UnicodeDecodeError):
        return result
    try:
        block_matches = normalize_pdb_id(block).canonical == expected
    except ValueError:
        block_matches = False
    if block_matches:
        result["status"] = "verified"
    elif assembly and (result["block_id"] or "").upper() == "XXXX" and b"_struct.title" in data.lower():
        result["status"] = "verified" if result["entry_id"] and result["entry_id"].upper() != "XXXX" else "provenance_only"
    return result
