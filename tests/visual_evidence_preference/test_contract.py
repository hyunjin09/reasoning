from collections import Counter
import unittest

from scripts.visual_evidence_preference.common import (
    deduplicate_pairs, eligible_change, freeze_diagnostics, priority_types, verdict_passes,
)

class ContractTest(unittest.TestCase):
    def test_single_nontrivial_text_edit(self):
        fact = "The 65-degree sector is unshaded."
        self.assertTrue(eligible_change(fact, "The 65-degree sector is shaded."))
        self.assertFalse(eligible_change(fact, fact))
        self.assertFalse(eligible_change(fact, "Final answer: D."))

    def test_coordinate_edits_cannot_invent_two_independent_new_values(self):
        fact = "S is at (0, 0), and V is at (1, 3)."
        self.assertTrue(eligible_change(fact, "S is at (0, 1), and V is at (1, 3)."))
        self.assertTrue(eligible_change(fact, "S is at (0, 0), and V is at (3, 1)."))
        self.assertFalse(eligible_change(fact, "S is at (0, 0), and V is at (2, 3.5)."))

    def test_audits_cannot_pass_with_a_textual_shortcut_or_equal_answers(self):
        review = dict(choice="B", grounded=True, isolated=True, sufficient=True, leak_free=True,
                      gold_match=True, wrong_changes_answer=True, right_answer="4", wrong_answer="3",
                      witness="The label is within the upper wedge.")
        blind = {"decision":"needs_image","consequence":"distinct","answer_a":"3","answer_b":"4"}
        self.assertTrue(verdict_passes(review, blind, "B"))
        self.assertFalse(verdict_passes(review, blind | {"decision":"deducible"}, "B"))
        self.assertFalse(verdict_passes(review, blind | {"consequence":"same"}, "B"))
        self.assertFalse(verdict_passes(review, blind | {"consequence":"unresolved"}, "B"))
        self.assertFalse(verdict_passes(review, blind | {"answer_a":"4."}, "B"))
        self.assertFalse(verdict_passes(review | {"wrong_answer":"4."}, blind, "B"))
        self.assertFalse(verdict_passes(review, blind, "A"))

    def test_diagnosis_keeps_unpaired_items_and_all_pairs(self):
        items = [
            {"id":"a", "dataset":"geometry3k","decision":"accepted","student_image":"a.png","image_sha256":"xy",
             "question":"Q?", "choices":[], "official_answer":"4"},
            {"id":"b", "dataset":"mathbook","decision":"accepted","student_image":"a.png","image_sha256":"xy",
             "question":"R?", "choices":[], "official_answer":"5"},
            {"id":"c", "dataset":"mathbook","decision":"source_issue"}
        ]
        pairs = [dict(id="a",pair_id=pid,chosen="this label",rejected="that label",relation_type="region") for pid in ("p1","p2")]
        frozen = freeze_diagnostics(items, pairs)
        self.assertEqual({r["id"] for r in frozen}, {"a","b"})
        arms = Counter(arm["arm"] for r in frozen for arm in r["requests"])
        self.assertEqual(arms, {"free":2,"with_image":2,"text_only":2})
        self.assertTrue(all("official_answer" not in request for r in frozen for request in r["requests"]))
        for row in frozen:
            order = {}
            for request in row["requests"]:
                if request["arm"] != "free":
                    self.assertEqual(order.setdefault(request["pair_id"], request["text"]), request["text"])

    def test_combination_cap_across_duplicate_source_ids(self):
        a = {"id":"a","image_sha256":"xy","question":"Find x.","choices":["1","2"]}
        b = a | {"id":"b","question":"Find    x."}
        c = a | {"id":"c","question":"Find y."}
        data = [(a,{"pair_id":"1","rejected":"one"}),(b,{"pair_id":"2","rejected":"one."}),
                (a,{"pair_id":"3","rejected":"two"}),(b,{"pair_id":"4","rejected":"three"}),
                (b,{"pair_id":"5","rejected":"four"}),(c,{"pair_id":"6","rejected":"one"})]
        self.assertEqual([p["pair_id"] for _,p in deduplicate_pairs(data)],["1","3","4","6"])

    def test_priority_uses_one_decisive_visual_error_per_question(self):
        audits = [dict(relation_type="binding",first_error="misbinding",answer="wrong",grounded=True)] * 10
        audits += [dict(relation_type="binding",first_error="math",answer="wrong",grounded=True)] * 20
        audits += [dict(relation_type="region",first_error="math",answer="wrong",grounded=True)] * 40
        self.assertEqual(priority_types(audits), ["binding"])

if __name__=="__main__":
    unittest.main()
