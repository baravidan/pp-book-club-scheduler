"""Unit tests: persona reply behavior per spec."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from bookclub.personas import Persona, PersonaDriver


def trace(persona, rounds=4):
    driver = PersonaDriver(persona, seed=42)
    return [driver.next_action(r) for r in range(1, rounds + 1)]


class PersonasTest(unittest.TestCase):
    def test_prompt_replies_round_one(self):
        self.assertEqual(trace(Persona.PROMPT)[0], "reply")

    def test_slow_waits_then_replies(self):
        self.assertEqual(trace(Persona.SLOW)[:2], ["wait", "reply"])

    def test_silent_never_replies(self):
        self.assertEqual(trace(Persona.SILENT), [None, None, None, None])

    def test_flaky_replies_then_changes_once(self):
        self.assertEqual(trace(Persona.FLAKY)[:3], ["reply", "change", None])

    def test_strict_private_uses_minimal_shape(self):
        driver = PersonaDriver(Persona.STRICT_PRIVATE, seed=42)
        self.assertTrue(driver.minimal_shape())
        self.assertEqual(driver.next_action(1), "reply")

    def test_deterministic_under_seed(self):
        self.assertEqual(trace(Persona.FLAKY), trace(Persona.FLAKY))


if __name__ == "__main__":
    unittest.main()
