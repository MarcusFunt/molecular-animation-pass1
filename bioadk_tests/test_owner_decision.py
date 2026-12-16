from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bioadk.owner_decision import can_accept, check_decision, write_decision
from bioadk.release_status import SHOTS


class OwnerDecisionTests(unittest.TestCase):
    def test_acceptance_requires_current_human_reviews_for_all_shots(self):
        review = {"decision":"approved","reviewer":"Reviewer","sha256":"a"*64}
        subjects = {s:{"production":"passed","master_index_sha256":"b"*64,
                       "master_storage":"Git LFS size checked","scientific_review":dict(review),
                       "visual_review":dict(review)} for s in SHOTS}
        self.assertTrue(can_accept(subjects))
        automated = deepcopy(subjects)
        automated[SHOTS[0]]["visual_review"]["reviewer"] = "Codex preliminary"
        self.assertFalse(can_accept(automated))
        with tempfile.TemporaryDirectory() as temp, patch("bioadk.owner_decision.evidence",return_value=subjects):
            path = Path(temp)/"owner.json"
            write_decision(temp,path,"Owner","accepted",["Reviewed release."])
            self.assertEqual(check_decision(temp,path)["decision"],"accepted")
            with patch("bioadk.owner_decision.evidence",return_value=automated):
                with self.assertRaisesRegex(ValueError,"stale"):
                    check_decision(temp,path)
