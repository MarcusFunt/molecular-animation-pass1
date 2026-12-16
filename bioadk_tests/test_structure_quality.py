import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bioadk.rcsb import RCSBClient
from bioadk.rcsb_metadata import seal_candidate_record
from bioadk.structure_quality import (assess_candidate, fetch_validation,
                                      parse_validation_report)


# Entry attributes transcribed from wwPDB validation XML for the named entries.
def report(accession, bins, attributes):
    return (f'<wwPDB-validation-information><Entry pdbid="{accession}" extended_pdbid="{accession}" '
            f'percentilebins="all,{bins}" {attributes}/></wwPDB-validation-information>').encode()


XRAY = report("4AKE", "2.2,xray", 'PDB-resolution="2.20" PDB-R="0.1830" PDB-Rfree="NotAvailable" '
              'clashscore="15.26" percent-rama-outliers="1.65"')
EM = report("8H9T", "em", 'PDB-resolution="2.77" EMDB-resolution="2.77" PDB-Rfree="NotAvailable" '
            'Q_score="0.515" clashscore="11.27" percent-rama-outliers="0.10"')
NMR = report("1D3Z", "nmr", 'PDB-resolution="NotAvailable" PDB-Rfree="NotAvailable" '
             'clashscore="3.07" percent-rama-outliers="0.00"')


def candidate(accession="4AKE", method="X-RAY DIFFRACTION"):
    return seal_candidate_record({"schema_version": 1, "accession": accession, "status": "available",
        "entry": {"methods": [method]}, "polymer_entities": [{"entity_id": "1", "sequence_length": 4,
            "sequence": "ACDE", "label_asym_ids": ["A"]}], "nonpolymer_entities": [],
        "assemblies": [{"assembly_id": "1"}]})


class QualityTests(unittest.TestCase):
    def test_method_specific_metrics(self):
        xray = parse_validation_report(XRAY, "4AKE", source_url="fixture:xray")
        em = parse_validation_report(EM, "8H9T", source_url="fixture:em")
        nmr = parse_validation_report(NMR, "1D3Z", source_url="fixture:nmr")
        self.assertEqual(xray["metrics"]["resolution"]["value"], 2.2)
        self.assertEqual(xray["metrics"]["r_free"]["status"], "unavailable")
        self.assertEqual(em["metrics"]["q_score"]["value"], 0.515)
        self.assertEqual(em["metrics"]["r_free"]["status"], "not_applicable")
        self.assertEqual(nmr["metrics"]["resolution"]["status"], "not_applicable")
        self.assertEqual(nmr["metrics"]["rama_outliers"]["value"], 0.0)

    def test_missing_validation_is_unverified(self):
        prepared = {"accession": "4AKE", "source_sha256": "a" * 64, "assembly": "1",
                    "model_id": "1", "coordinate_basis": "deposited_asu_assembly_chains",
                    "chains": {"A": {"entity_id": "1", "residues": [
                        {"label_seq_id": "1", "coordinate_angstrom": [0, 0, 0]},
                        {"label_seq_id": "3", "coordinate_angstrom": [1, 0, 0]}]}}}
        assessment = assess_candidate(candidate(), prepared, requirements={
            "assembly_id": "1", "required_entity_ids": ["1"], "required_component_ids": ["ATP"]})
        self.assertEqual(assessment["criteria"]["validation"]["status"], "unverified")
        self.assertEqual(assessment["criteria"]["coverage"]["chains"]["A"]["fraction"], 0.5)
        self.assertEqual(assessment["criteria"]["components"]["status"], "unverified")
        self.assertEqual(assessment["scientific_review"], "required")

    def test_report_identity_mismatch(self):
        with self.assertRaises(ValueError):
            parse_validation_report(XRAY, "1AKE", source_url="fixture")
        validation = parse_validation_report(XRAY, "4AKE", source_url="fixture")
        with self.assertRaises(ValueError):
            assess_candidate(candidate("1AKE"), validation=validation)
        with self.assertRaises(ValueError):
            assess_candidate(candidate("4AKE", "ELECTRON MICROSCOPY"), validation=validation)
        with self.assertRaises(ValueError):
            parse_validation_report(b"<bad", "4AKE", source_url="fixture")
        with self.assertRaises(ValueError):
            parse_validation_report(b"<!DOCTYPE x><x/>", "4AKE", source_url="fixture")

    def test_explicit_requirements_report_exclusions(self):
        prepared = {"accession": "4AKE", "source_sha256": "a" * 64, "assembly": "1",
                    "model_id": "1", "coordinate_basis": "deposited_asu_assembly_chains",
                    "observed_components": [], "chains": {"A": {"entity_id": "1", "residues": [
                        {"label_seq_id": "1", "coordinate_angstrom": [0, 0, 0]}]}}}
        result = assess_candidate(candidate(), prepared, requirements={
            "minimum_observed_fraction": 0.75, "required_component_ids": ["ATP"]})
        self.assertEqual(result["criteria"]["coverage"]["status"], "unmet")
        self.assertEqual(result["criteria"]["components"]["status"], "unmet")
        self.assertEqual([x["criterion"] for x in result["exclusions"]], ["coverage", "components"])

    def test_cached_report_and_changed_assessment(self):
        with tempfile.TemporaryDirectory() as temp:
            client = RCSBClient(temp)
            with patch.object(client, "_request", return_value=gzip.compress(XRAY)):
                first = fetch_validation(client, "4AKE")
            with patch.object(client, "_request", side_effect=AssertionError("network used")):
                cached = fetch_validation(client, "pdb_00004ake", offline=True)
            self.assertEqual(first, cached)
            old = assess_candidate(candidate(), validation=first)
            changed_xml = XRAY.replace(b"15.26", b"16.26")
            with patch.object(client, "_request", return_value=gzip.compress(changed_xml)):
                second = fetch_validation(client, "4AKE")
            new = assess_candidate(candidate(), validation=second)
            self.assertNotEqual(old["assessment_sha256"], new["assessment_sha256"])
            self.assertTrue((Path(temp) / "validation" / "records" / (first["report_sha256"] + ".json")).is_file())


if __name__ == "__main__":
    unittest.main()
