"""Regression coverage for shot-specific quality and coordinated discovery."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bioadk.compare_view import build_comparison
from bioadk.contracts import canonical_hash
from bioadk.discovery import run_discovery, validate_discovery_request
from bioadk.mmcif import prepare_mmcif
from bioadk.rcsb import RCSBClient
from bioadk.rcsb_metadata import seal_candidate_record
from bioadk.residue_mapping import map_residues
from bioadk.selection import record_selection, selection_is_current
from bioadk.structure_quality import assess_candidate, parse_validation_report
from bioadk_tests.test_scientific_provenance import long_fixture


def scientific_fixture(root):
    metadata, sources = long_fixture(root)
    for i, record in enumerate(metadata):
        entity = {**record["polymer_entities"][0], "sequence_length": 24}
        metadata[i] = seal_candidate_record({**record, "polymer_entities": [entity]})
    return metadata, sources


def validation(accession, resolution=2.2, free=0.25):
    xml = (f'<wwPDB-validation-information><Entry pdbid="{accession}" '
           f'percentilebins="all,xray" PDB-resolution="{resolution}" PDB-Rfree="{free}"/>'
           '</wwPDB-validation-information>').encode()
    return parse_validation_report(xml, accession, source_url="fixture:validation")


def requirements():
    return {"assembly_id": "1", "required_chain_ids": ["A"],
            "required_residue_ranges": {"A": [[1, 2]]},
            "minimum_observed_fraction": 0.9,
            "minimum_mapped_fraction": 0.9, "minimum_sequence_identity": 0.9,
            "validation_limits": {"resolution": {"max": 3.0}, "r_free": {"max": 0.3}}}


def request():
    return {"schema_version": 1,
            "intent": {"molecule": "Alpha", "organism": "Homo sapiens", "mechanism": "reviewed state"},
            "query": {"type": "terminal", "service": "full_text", "parameters": {"value": "Alpha"}},
            "requirements": requirements(),
            "limits": {"max_candidates": 2, "page_size": 1, "max_assemblies_per_candidate": 2}}


class QualityPolicyTests(unittest.TestCase):
    def test_explicit_bounds_pass_fail_and_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            metadata, sources = scientific_fixture(Path(temp))
            prepared = prepare_mmcif(sources["4AKE"]["coordinate"]["path"], accession="4AKE",
                                    assembly="1", include_chains=["A"], assembly_from_deposited=True)
            good = assess_candidate(metadata[0], prepared, validation("4AKE"), requirements=requirements())
            bad = assess_candidate(metadata[0], prepared, validation("4AKE", free=0.8), requirements=requirements())
            missing = assess_candidate(metadata[0], prepared, requirements=requirements())
            self.assertEqual(good["criteria"]["quality"]["status"], "passed")
            self.assertEqual(bad["criteria"]["quality"]["status"], "unmet")
            self.assertEqual(missing["criteria"]["quality"]["status"], "unverified")
            self.assertIn("quality", [row["criterion"] for row in bad["exclusions"]])
            self.assertTrue(missing["warnings"])

    def test_invalid_or_inapplicable_limits_are_not_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            metadata, _ = scientific_fixture(Path(temp))
            for limits in ({"r_free": {"max": 1.1}}, {"bogus": {"max": 1}},
                           {"resolution": {"min": 4, "max": 2}}, {"r_free": {"max": True}}):
                with self.subTest(limits=limits), self.assertRaises(ValueError):
                    assess_candidate(metadata[0], requirements={"validation_limits": limits})
            em = parse_validation_report(
                b'<wwPDB-validation-information><Entry pdbid="4AKE" percentilebins="all,em" '
                b'EMDB-resolution="2.2"/></wwPDB-validation-information>',
                "4AKE", source_url="fixture:em")
            em_candidate = seal_candidate_record({**metadata[0], "entry": {"methods": ["ELECTRON MICROSCOPY"]}})
            result = assess_candidate(em_candidate, validation=em,
                requirements={"validation_limits": {"r_free": {"max": 0.3}}})
            self.assertEqual(result["criteria"]["quality"]["status"], "unverified")

    def test_required_local_residues_are_checked_independently_of_global_coverage(self):
        with tempfile.TemporaryDirectory() as temp:
            metadata, sources = scientific_fixture(Path(temp))
            prepared = prepare_mmcif(sources["4AKE"]["coordinate"]["path"], accession="4AKE",
                                    assembly="1", include_chains=["A"], assembly_from_deposited=True)
            req = {**requirements(), "minimum_observed_fraction": 0.8, "required_residue_ranges": {"A": [[2, 4]]}}
            result = assess_candidate(metadata[0], prepared, validation("4AKE"), requirements=req)
            self.assertEqual(result["criteria"]["coverage"]["status"], "unmet")
            self.assertEqual(result["criteria"]["coverage"]["required_regions"][0]["observed_residues"], 2)
            with self.assertRaises(ValueError):
                assess_candidate(metadata[0], requirements={**req, "required_residue_ranges": {"A": [[4, 2]]}})

    def test_verified_selection_requires_bound_evidence_and_passed_policy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = scientific_fixture(root)
            intent = request()["intent"]
            candidates = [{"id": row["accession"], **intent} for row in metadata]
            common = {"candidate_metadata": metadata, "choice": "4AKE", "chosen_assembly": "1",
                      "reason": "Reviewed source and state", "reviewer": "Reviewer", "require_verified": True}
            with self.assertRaisesRegex(ValueError, "verified|assessment|comparison"):
                record_selection(intent, candidates, root / "missing.json", **common)
            prepared = [prepare_mmcif(sources[r["accession"]]["coordinate"]["path"], accession=r["accession"],
                        assembly="1", include_chains=["A"], assembly_from_deposited=True) for r in metadata]
            assessments = [assess_candidate(r, p, validation(r["accession"]), requirements=requirements())
                           for r, p in zip(metadata, prepared)]
            chains = [prepare_mmcif(sources[r["accession"]]["coordinate"]["path"], accession=r["accession"])
                      ["chains"]["A"] for r in metadata]
            mapping = map_residues(chains[0], chains[1])
            view = root / "view"
            build_comparison(metadata, view, view_options={"sources": sources, "mappings": [mapping]})
            options = {"assessments": assessments, "mappings": [mapping], "comparison": view / "comparison.json"}
            record = record_selection(intent, candidates, root / "selected.json", **common, **options)
            self.assertEqual(record["inputs"]["selection_policy"], "verified_v1")
            self.assertTrue(selection_is_current(record, intent, candidates, candidate_metadata=metadata,
                require_verified=True, **options))
            self.assertFalse(selection_is_current(record, intent, candidates, candidate_metadata=metadata, **options))
            bad = list(assessments)
            bad[0] = assess_candidate(metadata[0], prepared[0], validation("4AKE", free=0.8),
                                     requirements=requirements())
            with self.assertRaisesRegex(ValueError, "quality|unmet"):
                record_selection(intent, candidates, root / "bad.json", **common, **{**options, "assessments": bad})
            forged = json.loads(json.dumps(bad))
            forged[0]["criteria"]["quality"]["status"] = "passed"
            forged[0]["assessment_sha256"] = canonical_hash({k: v for k, v in forged[0].items() if k != "assessment_sha256"})
            with self.assertRaisesRegex(ValueError, "criteria"):
                record_selection(intent, candidates, root / "forged.json", **common, **{**options, "assessments": forged})
            forged_mapping = json.loads(json.dumps(mapping))
            forged_mapping["pairs"][0]["same_residue"] = False
            forged_mapping["mapping_sha256"] = canonical_hash({k: v for k, v in forged_mapping.items() if k != "mapping_sha256"})
            build_comparison(metadata, root / "forged-view", view_options={"sources": sources, "mappings": [forged_mapping]})
            with self.assertRaisesRegex(ValueError, "mapping differs"):
                record_selection(intent, candidates, root / "forged-map.json", **common,
                    **{**options, "mappings": [forged_mapping], "comparison": root / "forged-view" / "comparison.json"})
            assembly = {**metadata[0]["assemblies"][0], "polymer_entity_copy_counts": {},
                        "known_entity_copy_counts": {"1": 1}}
            partial = [seal_candidate_record({**metadata[0], "assemblies": [assembly]}), metadata[1]]
            partial_assessments = [assess_candidate(partial[0], prepared[0], validation("4AKE"),
                                                    requirements=requirements()), assessments[1]]
            build_comparison(partial, root / "partial-view", view_options={"sources": sources, "mappings": [mapping]})
            with self.assertRaisesRegex(ValueError, "verified assembly copy counts"):
                record_selection(intent, candidates, root / "partial.json",
                    **{**common, "candidate_metadata": partial}, **{**options, "assessments": partial_assessments,
                    "comparison": root / "partial-view" / "comparison.json"})


class DiscoveryOperationTests(unittest.TestCase):
    def test_search_pages_automatically_feed_metadata_and_assessment(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = scientific_fixture(root)
            client = RCSBClient(root / "cache")
            pages = [{"candidate_ids": ["4AKE"], "next_offset": 1},
                     {"candidate_ids": ["1AKE"], "next_offset": None}]
            def source(accession, **_):
                return sources[accession]["coordinate"]
            with patch.object(client, "search_query", side_effect=pages) as search, \
                 patch("bioadk.discovery.collect_candidate_metadata", return_value=metadata) as collect, \
                 patch.object(client, "fetch", side_effect=source), \
                 patch("bioadk.discovery.fetch_validation", side_effect=lambda _, a: validation(a)):
                report = run_discovery(request(), client, root / "run")
            self.assertEqual(search.call_count, 2)
            self.assertEqual(collect.call_args.args[1], ["4AKE", "1AKE"])
            self.assertEqual([x["status"] for x in report["candidates"]],
                             ["meets_configured_checks", "meets_configured_checks"])
            self.assertTrue((root / "run" / "report.json").is_file())
            self.assertTrue((root / "run" / "prepared" / "4AKE-assembly-1.json").is_file())
            self.assertEqual(json.loads((root / "run" / "metadata.json").read_text()), metadata)
            self.assertEqual(report["selection_status"], "review_required")

    def test_missing_validation_never_passes_and_page_limit_is_respected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = scientific_fixture(root)
            client = RCSBClient(root / "cache")
            req = request()
            req["limits"]["max_candidates"] = 1
            with patch.object(client, "search_query", return_value={"candidate_ids": ["4AKE"], "next_offset": 1}) as search, \
                 patch("bioadk.discovery.collect_candidate_metadata", return_value=[metadata[0]]), \
                 patch.object(client, "fetch", return_value=sources["4AKE"]["coordinate"]), \
                 patch("bioadk.discovery.fetch_validation", side_effect=RuntimeError("unavailable")):
                report = run_discovery(req, client, root / "run")
            self.assertEqual(search.call_count, 1)
            self.assertEqual(report["candidates"][0]["status"], "needs_review")
            self.assertEqual(report["candidates"][0]["assemblies"][0]["quality_status"], "unverified")
            self.assertTrue(report["truncated"])

    def test_request_validation_and_no_overwrite(self):
        invalid = request()
        invalid["limits"]["max_candidates"] = 0
        with self.assertRaises(ValueError):
            validate_discovery_request(invalid)
        invalid = request()
        del invalid["requirements"]["validation_limits"]
        with self.assertRaises(ValueError):
            validate_discovery_request(invalid)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(FileExistsError):
                run_discovery(request(), RCSBClient(root / "cache"), root)

    def test_nonidentity_assembly_requires_review(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = scientific_fixture(root)
            path = Path(sources["4AKE"]["coordinate"]["path"])
            cif = path.read_text(encoding="utf-8")
            identity = "1 1 0 0 0 1 0 0 0 1 0 0 0\n"
            self.assertIn(identity, cif)
            path.write_text(cif.replace(identity, "1 1 0 0 0 1 0 0 0 1 5 0 0\n"), encoding="utf-8")
            client = RCSBClient(root / "cache")
            with patch.object(client, "search_query", return_value={"candidate_ids": ["4AKE"], "next_offset": None}), \
                 patch("bioadk.discovery.collect_candidate_metadata", return_value=[metadata[0]]), \
                 patch.object(client, "fetch", return_value=sources["4AKE"]["coordinate"]), \
                 patch("bioadk.discovery.fetch_validation", return_value=validation("4AKE")):
                report = run_discovery(request(), client, root / "run")
            row = report["candidates"][0]["assemblies"][0]
            self.assertEqual(row["status"], "needs_review")
            self.assertIn("symmetry", row["note"])

    def test_selects_only_entity_chains_present_in_each_assembly(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = scientific_fixture(root)
            entity = {**metadata[0]["polymer_entities"][0], "label_asym_ids": ["A", "B"]}
            candidate = seal_candidate_record({**metadata[0], "polymer_entities": [entity]})
            req = request()
            req["requirements"].pop("required_chain_ids")
            req["requirements"].pop("required_residue_ranges")
            client = RCSBClient(root / "cache")
            with patch.object(client, "search_query", return_value={"candidate_ids": ["4AKE"], "next_offset": None}), \
                 patch("bioadk.discovery.collect_candidate_metadata", return_value=[candidate]), \
                 patch.object(client, "fetch", return_value=sources["4AKE"]["coordinate"]), \
                 patch("bioadk.discovery.fetch_validation", return_value=validation("4AKE")):
                report = run_discovery(req, client, root / "run")
            row = report["candidates"][0]["assemblies"][0]
            self.assertEqual(row["status"], "meets_configured_checks")
            self.assertEqual(list(row["assembly_chain_operations"]), ["A"])


if __name__ == "__main__":
    unittest.main()
