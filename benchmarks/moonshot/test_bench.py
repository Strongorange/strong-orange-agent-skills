from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from bench import BRIEFS, PROBLEMS, SEEDS, brief, prepare
from cases import count_visitors, evaluate, make_cases
from check import atlas_area
from sandbox import score
from starters.visitors import solve as count_by_scan


class BriefTests(unittest.TestCase):
    def test_isolation(self):
        stop = BRIEFS.read_text(encoding="utf-8").strip().split("\n\n")[-1]
        self.assertTrue(stop.startswith("Once you judge"))
        for problem, task in PROBLEMS.items():
            radical = brief(problem, "moonshot", "처음 수치")
            self.assertNotIn("처음 수치", radical)
            self.assertNotIn(task["target"], radical)
            self.assertIn(task["extreme"], radical)
            self.assertIn(stop, radical)
            for role in ("standard-1", "standard-2"):
                normal = brief(problem, role, "처음 수치")
                self.assertIn("처음 수치", normal)
                self.assertIn(task["target"], normal)
                self.assertNotIn(task["extreme"], normal)
                self.assertNotIn(stop, normal)
            self.assertNotEqual(brief(problem, "standard-1", "시작"), brief(problem, "standard-2", "시작"))

    def test_only_worker_files(self):
        with TemporaryDirectory() as folder:
            directory = Path(folder) / "trial"
            options = Namespace(problem="atlas", role="moonshot", directory=directory,
                                start=None, feedback=None, baseline=None)
            prepare(options)
            self.assertEqual({item.name for item in directory.iterdir()}, {"TASK.md", "check.py", "solution.py"})
            with self.assertRaises(FileExistsError):
                prepare(options)


class GradingTests(unittest.TestCase):
    def test_different_inputs(self):
        for problem in ("messages", "atlas"):
            selection = make_cases(problem, SEEDS["selection"])
            self.assertEqual(selection, make_cases(problem, SEEDS["selection"]))
            self.assertNotEqual(selection, make_cases(problem, SEEDS["final"]))

    def test_message_order_and_missing_answer(self):
        cases = [("git commit -m a -m b", ["a", "b"]), ("git log", [])]
        self.assertTrue(evaluate("messages", cases, [["a", "b"], []], [1, 1])["accepted"])
        self.assertEqual(evaluate("messages", cases, [["b", "a"], []], [1, 1])["score"], 1)
        with self.assertRaises(ValueError):
            evaluate("messages", cases, [[]], [1])

    def test_duplicate_visitors_and_half_open_ranges(self):
        payload = {"events": [[9, "a"], [4, "a"], [4, "a"], [-1, "b"]],
                   "queries": [[4, 9, 3], [4, 10, 3], [4, 5, 2], [-1, 4, 1], [4, 4, 1]]}
        self.assertEqual(count_visitors(payload), [0, 1, 1, 1, 0])
        self.assertEqual(count_visitors(payload), count_by_scan(payload))

    def test_wrong_but_fast(self):
        cases = [({"events": [[0, "a"]] * 6000}, [1])]
        for output in ([], [0], [True], [1.0]):
            self.assertIsNone(evaluate("visitors", cases, [output], [0.01])["score"])
        self.assertTrue(evaluate("visitors", cases, [[1]], [50])["accepted"])
        self.assertFalse(evaluate("visitors", cases, [[1]], [51])["accepted"])

    def test_sheet_limits(self):
        payload = {"width": 4, "sizes": [[2, 1], [2, 1]]}
        valid = [[0, 0], [2, 0]]
        self.assertEqual(atlas_area(payload, valid), 4)
        for positions in ([], [[0, 0], [1, 0]], [[0, 0], [3, 0]], [[-1, 0], [2, 0]],
                          [[0, False], [2, 0]], [[0, 1.0], [2, 0]]):
            with self.assertRaises(ValueError):
                atlas_area(payload, positions)
        self.assertTrue(evaluate("atlas", [(payload, None)], [valid], [500])["accepted"])
        self.assertIsNone(evaluate("atlas", [(payload, None)], [valid], [501])["score"])

    def test_weighted_area(self):
        cases = [({"width": 10, "sizes": [[10, 1]]}, None), ({"width": 4, "sizes": [[2, 1]]}, None)]
        result = evaluate("atlas", cases, [[[0, 0]], [[0, 0]]], [1, 1])
        self.assertAlmostEqual(result["score"], 100 * 12 / 14)

    def test_isolated_execution(self):
        cases = [("git log", [])]
        self.assertTrue(score("messages", cases, "def solve(command): return []")["accepted"])
        self.assertFalse(score("messages", cases, "raise ValueError()")["accepted"])
        modified = score("atlas", [({"width": 2, "sizes": [[2, 2]]}, None)],
                         "def solve(payload):\n    payload.clear()\n    return [[0, 0]]")
        self.assertIn("원본 입력이 바뀜", modified["error"])


if __name__ == "__main__":
    unittest.main()
