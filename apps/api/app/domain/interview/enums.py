"""MVP private interview practice enums and limits."""

from __future__ import annotations

PRACTICE_STATUS_PRACTICED = "practiced"
PRACTICE_STATUS_NEEDS_IMPROVEMENT = "needs_improvement"

PRACTICE_STATUSES: tuple[str, ...] = (
    PRACTICE_STATUS_PRACTICED,
    PRACTICE_STATUS_NEEDS_IMPROVEMENT,
)

# Structured STAR fields plus free text count as a substantive response.
# Private notes never count on their own: a blank answer must not look done.
ANSWER_BODY_FIELDS: tuple[str, ...] = (
    "situation",
    "task",
    "action",
    "result",
    "free_text",
)
ANSWER_NOTE_FIELDS: tuple[str, ...] = ("notes",)
ANSWER_FIELDS: tuple[str, ...] = ANSWER_BODY_FIELDS + ANSWER_NOTE_FIELDS

MAX_ANSWER_FIELD_LENGTH = 2000
QUESTION_KEY_PATTERN = r"^ip-[0-9]{3}$"
