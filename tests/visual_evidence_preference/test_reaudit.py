from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/visual_evidence_preference"))
from reaudit import audit_observation, blocks, make_packet
from annotate import batches, verify_semantic_novelty
from common import read_json, write_json


class ReauditTests(unittest.TestCase):
    def setUp(self):
        self.row = {"id": "geometry3k-1", "dataset": "geometry3k", "question": "Find the shaded area.",
                    "choices": ["A. 20", "B. 80"], "official_answer": "A", "review_view": "img.png",
                    "visual_premise": "The five-inch segment is the shaded triangle's base."}

    def test_uses_complete_final_and_reasoning(self):
        thought = "Compare the triangles. " * 1700
        final = "Detailed derivation. " * 120 + r"\boxed{A}"
        packet = make_packet(self.row, {"raw": thought + "</think>" + final, "finish_reason": "stop"})
        self.assertEqual(packet["complete_final"], final)
        self.assertEqual(packet["complete_thinking"], thought)
        self.assertIn(r"\boxed{A}", packet["complete_final"])

    def test_no_closed_thought_does_not_fabricate_final(self):
        packet = make_packet(self.row, {"raw": r"Considering candidates \boxed{A}", "finish_reason": "length"})
        self.assertEqual(packet["complete_final"], "")
        self.assertIn(r"\boxed{A}", packet["complete_thinking"])

    def test_quote_and_persistence_needed_for_target_selection(self):
        output = "The shaded base is 20 inches."
        good = {"first_error": "misbinding", "finding_support": "confirmed", "effect": "affects_final",
                "trace_quote": output, "visual_witness": "The 5-inch arrow lies on the shaded base.",
                "student_visual_claim": "The shaded base is 20 inches.",
                "supported_visual_claim": "The shaded base is 5 inches."}
        self.assertTrue(audit_observation(good, output)["targetable"])
        self.assertFalse(audit_observation(good | {"effect": "self_corrected"}, output)["targetable"])
        self.assertEqual(audit_observation(good | {"trace_quote": "Changed quote"}, output)["first_error"], "unclear")

    def test_oversize_reply_is_kept_as_single_request(self):
        short = {"id": "a", "complete_final": "A"}
        long = {"id": "b", "complete_final": "Z"*1200}
        self.assertEqual(list(blocks([short, long, short], 5, 1000)), [[short], [long], [short]])

    def test_novelty_review_rejects_duplicate_even_when_other_checks_pass(self):
        src = {"a": {"qwen_observed_error": {"student_visual_claim": "The base is twenty inches."},
                     "already_paired": [{"rejected": "The base measures 20 in."}]}}
        candidate = {"id": "a", "accepted": True, "chosen": "The base is five inches.",
                     "rejected": "The base is twenty inches."}
        sol = Mock()
        sol.call.return_value = {"r00": {"id": "r00", "decision": "duplicate",
                                         "matches_observed_error": True, "reason": "Same base binding."}}
        [result] = verify_semantic_novelty(sol, Path("run"), [candidate], src)
        self.assertFalse(result["accepted"])
        self.assertTrue(result["matches_observed_qwen_error"])

    def test_expansion_uses_its_own_deadline_without_initial_stage_budget(self):
        with TemporaryDirectory() as folder:
            run = Path(folder)
            write_json(run / "config.json", {"parent": "/saved/run"})
            write_json(run / "expand/deadline.json", {"deadline_unix": 0})
            batches(run, "expand", [], {}, 1)
            self.assertEqual(read_json(run / "expand/summary.json")["status"], "complete")


if __name__ == "__main__":
    unittest.main()
