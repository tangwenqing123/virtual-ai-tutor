"""
BKT (Bayesian Knowledge Tracing) Engine.

Tracks per-concept mastery probability.
"""
from __future__ import annotations

class BKTTracker:
    """Bayesian Knowledge Tracing for per-concept mastery tracking."""

    DEFAULT_PARAMS = {
        "P_init": 0.30,
        "P_learn": 0.20,
        "P_guess": 0.10,
        "P_slip": 0.10,
    }

    MASTERY_THRESHOLD = 0.80

    def __init__(self):
        self._mastery: dict[str, float] = {}

    def init_concept(self, concept_id: str, params: dict | None = None) -> float:
        p = params or self.DEFAULT_PARAMS
        self._mastery[concept_id] = p["P_init"]
        return self._mastery[concept_id]

    def update(self, concept_id: str, correct: bool, params: dict | None = None) -> float:
        p = params or self.DEFAULT_PARAMS
        P_prev = self._mastery.get(concept_id, p["P_init"])

        if correct:
            P_obs = P_prev * (1 - p["P_slip"]) + (1 - P_prev) * p["P_guess"]
            P_post = P_prev * (1 - p["P_slip"]) / P_obs if P_obs > 0 else P_prev
        else:
            P_obs = P_prev * p["P_slip"] + (1 - P_prev) * (1 - p["P_guess"])
            P_post = P_prev * p["P_slip"] / P_obs if P_obs > 0 else P_prev

        P_new = P_post + (1 - P_post) * p["P_learn"]
        self._mastery[concept_id] = P_new
        return P_new

    def get_mastery(self, concept_id: str) -> float:
        return self._mastery.get(concept_id, 0.0)

    def is_mastered(self, concept_id: str) -> bool:
        return self.get_mastery(concept_id) >= self.MASTERY_THRESHOLD

    def get_all_mastery(self) -> dict[str, float]:
        return dict(self._mastery)

    def reset(self):
        self._mastery = {}
