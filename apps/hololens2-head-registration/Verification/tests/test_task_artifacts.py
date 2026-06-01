from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
TASK_DIR = ROOT / "doc" / "tasks" / "task-hololens2-markerless-head-registration-20260531"


class TaskArtifactContractTests(unittest.TestCase):
    def test_required_supervised_delivery_artifacts_exist(self) -> None:
        required = [
            "request-analysis.md",
            "prd.md",
            "dev-plan.md",
            "test-plan.md",
            "task-state.json",
            "execution-log.md",
            "test-report.md",
        ]

        for name in required:
            with self.subTest(name=name):
                self.assertTrue((TASK_DIR / name).exists(), name)

    def test_request_analysis_sections_exist(self) -> None:
        text = (TASK_DIR / "request-analysis.md").read_text(encoding="utf-8")

        for heading in (
            "## User Goal",
            "## Current System",
            "## Constraints",
            "## Unknowns",
            "## Risks",
            "## Validation Surface",
            "## Blocking Prerequisites",
        ):
            with self.subTest(heading=heading):
                self.assertIn(heading, text)

    def test_prd_acceptance_criteria_cover_fail_fast_and_no_fallback(self) -> None:
        text = (TASK_DIR / "prd.md").read_text(encoding="utf-8")

        for acceptance_id in (f"AC-{number:02d}" for number in range(1, 17)):
            with self.subTest(acceptance_id=acceptance_id):
                self.assertIn(acceptance_id, text)
        self.assertIn("no fallback success", text)

    def test_task_state_is_blocked_not_completed(self) -> None:
        state = json.loads((TASK_DIR / "task-state.json").read_text(encoding="utf-8"))

        self.assertEqual("blocked", state["status"])
        self.assertGreaterEqual(len(state["blocking_prereqs"]), 1)
        self.assertEqual("completed", state["tasks"][0]["status"])
        self.assertNotEqual("completed", state["tasks"][-1]["status"])


if __name__ == "__main__":
    unittest.main()
