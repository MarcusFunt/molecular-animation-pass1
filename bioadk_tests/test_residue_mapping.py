import importlib.util
from pathlib import Path
import tempfile
import unittest

from bioadk.contracts import canonical_hash
from bioadk.residue_mapping import map_residues, match_chain_candidates
from bioadk.structure_mapping import align_trace


def chain(entry, label="A", sequence="ACDE", missing=()):
    positions, residues = [], []
    for i, letter in enumerate(sequence, 1):
        observed = i not in missing
        position = {"label_seq_id": str(i), "author_seq_id": str(i + 9),
                    "insertion_code": "A" if i == 2 else None,
                    "component": {"A": "ALA", "C": "CYS", "D": "ASP", "E": "GLU"}.get(letter, "ALA"),
                    "letter": letter, "observed": observed, "coordinate_index": len(residues) if observed else None}
        positions.append(position)
        if observed:
            residues.append({"label_seq_id": str(i), "author_seq_id": position["author_seq_id"],
                "insertion_code": position["insertion_code"], "component": position["component"],
                "coordinate_angstrom": [float(i), float(i % 3), float(i % 5)], "altloc": "A"})
    return {"entry_id": entry, "entity_id": "1", "label_asym_id": label, "author_asym_id": label,
            "assembly_id": "1", "chain_instance_id": f"{entry}:1:{label}", "polymer_type": "polypeptide(L)",
            "sequence_complete": True,
            "full_sequence": sequence, "sequence": "".join(p["letter"] for p in positions if p["observed"]),
            "sequence_basis": "entity_poly_seq", "sequence_positions": positions, "residues": residues}


def reference(entry, sequence, target="P00001"):
    record = {"schema_version": 1, "query_id": entry + "_1", "from": "PDB_ENTITY", "to": "UNIPROT",
              "query_sequence": sequence, "target_alignments": [{"target_id": target, "orientation": None,
               "aligned_regions": [{"query_begin": 1, "query_end": len(sequence), "target_begin": 1,
                                    "target_end": len(sequence), "exon_shift": None}]}],
              "provenance": {"raw_sha256": "a" * 64, "raw_relative_path": "sequence-coordinates/raw/" + "a" * 64 + ".json"}}
    return {**record, "snapshot_sha256": canonical_hash(record)}


class ResidueMappingTests(unittest.TestCase):
    def test_insertion_codes_and_missing_coordinates(self):
        source, target = chain("4AKE", missing=(3,)), chain("1AKE", missing=(4,))
        mapping = map_residues(source, target, reference_mapping={
            "source": reference("4AKE", "ACDE"), "target": reference("1AKE", "ACDE")})
        self.assertEqual(mapping["method"], "rcsb_uniprot_reference")
        self.assertEqual(len(mapping["pairs"]), 4)
        self.assertEqual(mapping["pairs"][1]["source"]["insertion_code"], "A")
        self.assertFalse(mapping["pairs"][2]["source"]["observed"])
        self.assertFalse(mapping["pairs"][3]["target"]["observed"])
        self.assertEqual(mapping["coverage"]["observed_in_both"], 2)

    def test_ambiguous_chain_matches(self):
        source = chain("4AKE")
        targets = [chain("1AKE", "A"), chain("1AKE", "B")]
        refs = {t["chain_instance_id"]: {"source": reference("4AKE", "ACDE"),
                "target": reference("1AKE", "ACDE")} for t in targets}
        result = match_chain_candidates(source, targets, reference_mappings=refs)
        self.assertEqual(result["status"], "ambiguous")
        self.assertIsNone(result["chosen_chain"])
        self.assertEqual(len(result["candidates"]), 2)

    def test_mapping_change_invalidates_fit(self):
        seq = "A" * 24
        source, target = chain("4AKE", sequence=seq), chain("1AKE", sequence=seq)
        refs = {"source": reference("4AKE", seq), "target": reference("1AKE", seq)}
        first = map_residues(source, target, reference_mapping=refs)
        refs["source"]["provenance"]["raw_sha256"] = "b" * 64
        refs["source"]["provenance"]["raw_relative_path"] = "sequence-coordinates/raw/" + "b" * 64 + ".json"
        refs["source"].pop("snapshot_sha256")
        refs["source"]["snapshot_sha256"] = canonical_hash(refs["source"])
        second = map_residues(source, target, reference_mapping=refs)
        self.assertNotEqual(first["mapping_sha256"], second["mapping_sha256"])
        fit = align_trace(source, target, residue_mapping=first)
        self.assertEqual(fit["mapping_sha256"], first["mapping_sha256"])
        self.assertEqual(len(fit["pair_residuals"]), 24)
        with self.assertRaises(ValueError):
            align_trace(source, target, residue_mapping={**first, "method": "changed"})

    def test_mapping_change_invalidates_selection(self):
        from bioadk.rcsb_metadata import seal_candidate_record
        from bioadk.selection import record_selection, selection_is_current
        source, target = chain("4AKE"), chain("1AKE")
        refs = {"source": reference("4AKE", "ACDE"), "target": reference("1AKE", "ACDE")}
        first = map_residues(source, target, reference_mapping=refs)
        refs["source"]["provenance"]["raw_sha256"] = "b" * 64
        refs["source"]["provenance"]["raw_relative_path"] = "sequence-coordinates/raw/" + "b" * 64 + ".json"
        refs["source"].pop("snapshot_sha256")
        refs["source"]["snapshot_sha256"] = canonical_hash(refs["source"])
        second = map_residues(source, target, reference_mapping=refs)
        intent = {"molecule": "AdK", "organism": "E. coli", "mechanism": "domain motion"}
        candidates = [{"id": name, **intent} for name in ("4AKE", "1AKE")]
        metadata = [seal_candidate_record({"schema_version": 1, "accession": name, "status": "available",
                     "assemblies": [{"assembly_id": "1"}]}) for name in ("4AKE", "1AKE")]
        with tempfile.TemporaryDirectory() as temp:
            record = record_selection(intent, candidates, Path(temp) / "selection.json",
                                     candidate_metadata=metadata, mappings=[first])
            self.assertTrue(selection_is_current(record, intent, candidates, candidate_metadata=metadata, mappings=[first]))
            self.assertFalse(selection_is_current(record, intent, candidates, candidate_metadata=metadata, mappings=[second]))

    def test_reference_identity_and_no_shared_accession(self):
        source, target = chain("4AKE"), chain("1AKE")
        with self.assertRaises(ValueError):
            map_residues(source, target, reference_mapping={"source": reference("2AKE", "ACDE"),
                                                           "target": reference("1AKE", "ACDE")})

    @unittest.skipUnless(importlib.util.find_spec("Bio"), "Biopython is required")
    def test_alignment_fallback_and_ambiguous_gap(self):
        source, target = chain("4AKE"), chain("1AKE")
        mapped = map_residues(source, target, reference_mapping={
            "source": reference("4AKE", "ACDE", "P00001"), "target": reference("1AKE", "ACDE", "P00002")})
        self.assertEqual(mapped["method"], "sequence_alignment")
        self.assertEqual(len(mapped["pairs"]), 4)
        ambiguous = map_residues(chain("4AKE", sequence="AAAA"), chain("1AKE", sequence="AAA"))
        self.assertEqual(ambiguous["status"], "ambiguous")
        self.assertEqual(ambiguous["pairs"], [])


if __name__ == "__main__":
    unittest.main()
