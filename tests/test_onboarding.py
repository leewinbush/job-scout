"""Tests for the interactive, locally persisted onboarding profile."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from job_engine.onboarding import onboarding


class OnboardingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "nested" / "profile.json"
        self.messages: list[str] = []

    def run_answers(self, answers: list[str]) -> dict:
        supplied = iter(answers)
        return onboarding(self.path, input_fn=lambda _: next(supplied), output_fn=self.messages.append)

    def test_defaults_and_sections_are_saved(self) -> None:
        result = self.run_answers([
            "", "", "Director of IT, VP Technology", "full-time, contract", "Chicago",
            "remote, hybrid", "No travel", "Technology executive", "M&A, cloud",
            "Financial services", "/tmp/resume.docx", "https://example.com/profile",
            "Company sites, Greenhouse", "Spam board", "Prefer mid-market",
        ])
        self.assertEqual(result["fresh_days"], 3)
        self.assertEqual(result["cutoff_days"], 7)
        self.assertEqual(result["desired_roles"], ["Director of IT", "VP Technology"])
        self.assertEqual(result["employment_types"], ["full_time", "contract"])
        self.assertEqual(result["constraints"]["work_modes"], ["remote", "hybrid"])
        self.assertEqual(result["evidence"]["resume_paths"], ["/tmp/resume.docx"])
        self.assertEqual(result["sources"]["preferred"], ["Company sites", "Greenhouse"])
        self.assertTrue(result["onboarding_complete"])
        self.assertEqual(json.loads(self.path.read_text()), result)

    def test_age_validation_and_adjustment(self) -> None:
        result = self.run_answers([
            "0", "14", "20", "5", "CIO", "contract",
            *([""] * 11),
        ])
        self.assertEqual((result["fresh_days"], result["cutoff_days"]), (5, 14))
        self.assertTrue(any("1 to" in message for message in self.messages))

    def test_interruption_saves_progress_and_resume_keeps_answers(self) -> None:
        def interrupted_input(prompt: str) -> str:
            if "Desired roles" in prompt:
                raise KeyboardInterrupt
            return "11" if "Maximum age" in prompt else "4"

        with self.assertRaises(KeyboardInterrupt):
            onboarding(self.path, input_fn=interrupted_input, output_fn=self.messages.append)
        partial = json.loads(self.path.read_text())
        self.assertEqual((partial["fresh_days"], partial["cutoff_days"]), (4, 11))
        self.assertNotIn("onboarding_complete", partial)
        result = self.run_answers(["", "", "IT Director", "full-time", *([""] * 11)])
        self.assertEqual((result["fresh_days"], result["cutoff_days"]), (4, 11))
        self.assertEqual(result["desired_roles"], ["IT Director"])

    def test_reducing_cutoff_clamps_saved_fresh_window(self) -> None:
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps({
            "cutoff_days": 11, "fresh_days": 8, "desired_roles": ["CIO"],
            "employment_types": ["contract"], "onboarding_complete": True,
        }))

        def interrupted_input(prompt: str) -> str:
            if "Maximum age" in prompt:
                return "5"
            if "Desired roles" in prompt:
                raise KeyboardInterrupt
            return ""

        with self.assertRaises(KeyboardInterrupt):
            onboarding(self.path, input_fn=interrupted_input, output_fn=self.messages.append)
        partial = json.loads(self.path.read_text())
        self.assertEqual((partial["fresh_days"], partial["cutoff_days"]), (5, 5))
        self.assertFalse(partial["onboarding_complete"])
        resumed = self.run_answers(["", "", "", "", *([""] * 11)])
        self.assertEqual(resumed["desired_roles"], ["CIO"])
        self.assertTrue(resumed["onboarding_complete"])

    def test_credential_like_input_is_rejected_without_persistence(self) -> None:
        result = self.run_answers([
            "", "", "api_key=abc123", "IT Director", "full-time",
            *([""] * 11),
        ])
        self.assertEqual(result["desired_roles"], ["IT Director"])
        self.assertNotIn("abc123", self.path.read_text())
        self.assertTrue(any("Credential-like" in message for message in self.messages))

    def test_invalid_existing_json_is_not_overwritten(self) -> None:
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{broken")
        with self.assertRaises(ValueError):
            self.run_answers([])
        self.assertEqual(self.path.read_text(), "{broken")


if __name__ == "__main__":
    unittest.main()
