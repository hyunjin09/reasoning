from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/visual_evidence_sft"))
from records import family_splits, reasoning, target_answer
from train import stack
from evaluate import extract_box, mathbook_exact
from launch import DIAGNOSTIC_JOB, group_job, release, require_archived_reaudit, require_diagnosis
from common import digest, write_json


class ContractTests(unittest.TestCase):
    def test_three_conditions_share_reasoning_and_answer(self):
        row = {"math": "Set 2x + 5 = 3x - 4 because the sides are congruent. This gives x = 9.",
               "visual_premise": "The sides have matching single ticks.",
               "visual_support": "The ticks cross AB and BC."}
        general, premise, support = [reasoning(row, arm) for arm in ("general", "premise", "support")]
        self.assertEqual(general, row["math"])
        self.assertTrue(premise.endswith(general))
        self.assertEqual(support.replace(row["visual_support"] + "\n\n", "", 1), premise)

    def test_different_questions_with_same_image_stay_together(self):
        rows = [
            {"id": "a", "image_sha256": "1", "student_image_sha256": "X", "pixels": "M", "dataset": "d"},
            {"id": "b", "image_sha256": "2", "student_image_sha256": "Y", "pixels": "M", "dataset": "d"},
            {"id": "c", "image_sha256": "3", "student_image_sha256": "Y", "pixels": "N", "dataset": "d"},
            {"id": "d", "image_sha256": "4", "student_image_sha256": "Z", "pixels": "O", "dataset": "d"},
        ]
        splits = family_splits(rows, .5, 42)
        self.assertEqual(splits["a"], splits["b"])
        self.assertEqual(splits["b"], splits["c"])
        self.assertNotEqual(splits["a"], splits["d"])
        self.assertEqual(splits, family_splits(list(reversed(rows)), .5, 42))

    def test_native_box_supports_options_and_open_answers(self):
        self.assertEqual(target_answer({"choices": ["A. 42"], "official_answer": " A "}), r"\boxed{A}")
        self.assertEqual(target_answer({"choices": [], "official_answer": r"$\frac{1}{2}$"}), r"\boxed{\frac{1}{2}}")
        self.assertEqual(target_answer({"choices": [], "official_answer": "$1/2$, $3/4$"}), r"\boxed{1/2, 3/4}")
        with self.assertRaises(ValueError):
            target_answer({"choices": ["A. 42"], "official_answer": "B"})

    def test_mathbook_grade_respects_balanced_multichar_math(self):
        gold = r"$y=\frac{2}{3}$"
        self.assertEqual(extract_box(r"Hence \boxed{y=\frac{2}{3}}."), r"y=\frac{2}{3}")
        self.assertTrue(mathbook_exact(gold, r"\boxed{y = \dfrac{2}{3}}"))
        self.assertFalse(mathbook_exact(gold, r"\boxed{y=\frac{3}{2}}"))

    def test_separate_jobs_are_held_with_afterok_dependency(self):
        commands = [group_job(Path("/run"), arm, 60) for arm in ("general", "premise", "support")]
        self.assertEqual(len({cmd[-1] for cmd in commands}), 3)
        for cmd in commands:
            self.assertIn("--hold", cmd)
            self.assertIn(f"--dependency=afterok:{DIAGNOSTIC_JOB}", cmd)
            self.assertIn("--gres=gpu:h100:8", cmd)

    def test_archived_fit_uses_holds_without_foreign_scheduler_ids(self):
        for arm in ("general", "premise", "support"):
            cmd = group_job(Path("/run"), arm, 4320, archived_diagnostic=True)
            self.assertIn("--hold", cmd)
            self.assertIn("--time=4320", cmd)
            self.assertFalse(any(arg.startswith("--dependency=") for arg in cmd))

    def test_archived_reaudit_requires_the_matching_original_results(self):
        with TemporaryDirectory() as folder:
            base = Path(folder) / "original"
            archive = Path(folder) / "reaudit"
            comparisons = base / "pair_outcomes.jsonl"
            audit = archive / "item_audit.jsonl"
            write_json(comparisons, {"state": "paired"})
            write_json(audit, {"state": "reviewed"})
            paired_sha = digest(comparisons)
            write_json(archive / "summary.json", {"n": 5625, "answer": {"right": 5625},
                       "literal_full_output": True, "parent_ab_unchanged": True, "parent_comparison_sha256": paired_sha})
            write_json(archive / "audit_verification.json", {"coverage": 5625, "audit_sha256": digest(audit),
                       "unchanged_base_ab_sha256": paired_sha})
            self.assertEqual(require_archived_reaudit(base, archive)["diagnostic_comparisons_sha256"], paired_sha)
            write_json(comparisons, {"state": "wrong version"})
            with self.assertRaises(ValueError):
                require_archived_reaudit(base, archive)

    def test_diagnostic_needs_both_matched_inference_and_full_audit(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            write_json(path / "full_receipt.json", {"items": 5625, "arms": {"free": 5625, "with_image": 5629, "text_only": 5629}})
            with self.assertRaises(FileNotFoundError):
                require_diagnosis(path)
            write_json(path / "summary.json", {"n": 5625, "free": {"correct": 5625}, "comparison": {"pairs": 5628}})
            with self.assertRaises(ValueError):
                require_diagnosis(path)
            write_json(path / "summary.json", {"n": 5625, "free": {"correct": 5624, "wrong": 1},
                                                "comparison": {"pairs": 5629}})
            self.assertEqual(require_diagnosis(path)["comparisons"], 5629)

    def test_release_waits_for_loader_and_only_releases_user_held_jobs(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            diag = path / "diagnostics"
            jobs = {"general": "1", "premise": "2", "support": "3"}
            write_json(path / "launch.json", {"code": {}})
            write_json(path / "jobs-fit.json", jobs)
            write_json(diag / "full_receipt.json", {})
            write_json(diag / "summary.json", {})
            with patch("launch.DIAGNOSTIC", path), patch("launch.subprocess.run") as execute:
                with self.assertRaises(FileNotFoundError):
                    release(path, watch=False)
                execute.assert_not_called()
                write_json(path / "answers/verified_loader.json", {})
                with patch("launch.require_fit_data", return_value={"training_rows": 22}), patch(
                    "launch.live_jobs", return_value={
                        "1": ("PENDING", "JobHeldUser", 0),
                        "2": ("PENDING", "Dependency", 0),
                        "3": ("PENDING", "JobHeldAdmin", 0),
                    },
                ):
                    release(path, watch=False)
                self.assertEqual([call.args[0] for call in execute.call_args_list],
                                 [["scontrol", "release", job] for job in ("1", "2")])

    def test_right_padding_does_not_supervise_pad_or_prompt(self):
        def sample(tokens, labels, grid):
            return {"input_ids": torch.tensor(tokens), "labels": torch.tensor(labels),
                    "pixel_values": torch.ones(grid, 4), "image_grid_thw": torch.tensor([[1, 1, grid]])}
        batch = stack([sample([1, 2, 3], [-100, 2, 3], 2), sample([4, 5], [-100, 5], 3)], 5)
        self.assertEqual(batch["labels"].tolist(), [[-100, 2, 3], [-100, 5, -100]])
        self.assertEqual(batch["attention_mask"].tolist(), [[True, True, True], [True, True, False]])
        self.assertEqual(batch["pixel_values"].shape, (5, 4))


if __name__ == "__main__":
    unittest.main()
