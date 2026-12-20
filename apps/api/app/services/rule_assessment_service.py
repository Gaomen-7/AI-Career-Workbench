"""Internal RuleAssessmentService (D05 §8.4 / D05-A02).

In-process deterministic pure function only: no FastAPI router, no OpenAPI
path, no external input/file/env/network/P2 access. Only M1 revision creation
calls it. Rule m1-assessments-1.0 mirrors the user's explicit self assessment
without deriving or upgrading levels.
"""

from __future__ import annotations

from typing import Final


class InvalidRuleAssessmentInput(ValueError):
    """Internal contract violation; never silently corrected."""


class RuleAssessmentService:
    RULE_VERSION: Final = "m1-assessments-1.0"

    def evaluate(
        self,
        *,
        self_assessed_theory_level: int | None,
        self_assessed_practice_level: int | None,
    ) -> tuple[int | None, int | None]:
        for value in (self_assessed_theory_level, self_assessed_practice_level):
            if value is None:
                continue
            if type(value) is not int or not 0 <= value <= 4:
                raise InvalidRuleAssessmentInput("self assessed level must be null or int 0..4")
        # m1-assessments-1.0: conservative rule mirror, dimension-wise identity;
        # NULL stays NULL (not 0); evidence/P2/manual_review/time/catalog ignored.
        return self_assessed_theory_level, self_assessed_practice_level
