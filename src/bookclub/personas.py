"""Scripted persona reply behavior (R1).

Personas decide when and how a seat replies, never the reply content:
content comes from private availability in R2. Deterministic under seed.
"""

from __future__ import annotations

import random
from enum import Enum


class Persona(str, Enum):
    PROMPT = "prompt"
    SLOW = "slow"
    SILENT = "silent"
    FLAKY = "flaky"
    STRICT_PRIVATE = "strict-private"


class PersonaDriver:
    """Yields one action per round: reply, wait, change, or nothing."""

    def __init__(self, persona: Persona, seed: int = 42):
        self.persona = persona
        self.rng = random.Random(f"{seed}-{persona.value}")
        self._replied = False
        self._changed = False

    def next_action(self, round_no: int) -> str | None:
        p = self.persona
        if p is Persona.SILENT:
            return None
        if p is Persona.PROMPT or p is Persona.STRICT_PRIVATE:
            if round_no >= 1 and not self._replied:
                self._replied = True
                return "reply"
            return None
        if p is Persona.SLOW:
            if round_no >= 2 and not self._replied:
                self._replied = True
                return "reply"
            return "wait" if round_no < 2 else None
        if p is Persona.FLAKY:
            if round_no == 1 and not self._replied:
                self._replied = True
                return "reply"
            if round_no == 2 and self._replied and not self._changed:
                self._changed = True
                return "change"
            return None
        raise ValueError(f"unknown persona {p}")

    def minimal_shape(self) -> bool:
        """Strict-private seats post outcomes with no optional fields."""
        return self.persona is Persona.STRICT_PRIVATE
