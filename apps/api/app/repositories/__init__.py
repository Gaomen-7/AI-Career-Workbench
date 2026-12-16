"""Repository layer (P1-T1.5): persistence primitives only.

Five independent modules (jobs, revisions, analyses, runs, idempotency).
All functions take an explicit Session; transaction boundaries belong to
the caller (Services, T2+). No HTTP, no error-code mapping, no idempotent
replay orchestration, no Worker, no SKIP LOCKED claim here.

This package also defines the shared domain exceptions that Services will
map to HTTP 409/422, and the UNSET sentinel distinguishing "not provided"
from explicit null on nullable-field update primitives.
"""

from collections.abc import Sequence
from typing import Final, cast

from sqlalchemy.exc import IntegrityError


class VersionConflictError(Exception):
    """expected_updated_at (or expected version token) is stale — maps to 409
    version_conflict in T2+ Services."""


class DuplicateVersionError(Exception):
    """Unique (parent, version) violation under row lock — maps to 409."""


class ActiveRunExistsError(Exception):
    """Partial unique active-run violation — maps to 409 analysis_in_progress."""


class DomainValidationError(ValueError):
    """Deterministic domain validation failed before write (BR-05 / evidence
    / capability-key rules). Carries stable violation codes for T2+ mapping."""

    def __init__(self, codes: Sequence[str]) -> None:
        super().__init__("; ".join(codes))
        self.codes: tuple[str, ...] = tuple(codes)


class _UnsetType:
    """Sentinel type: a field was not provided (distinct from explicit None)."""

    __slots__ = ()


UNSET: Final[_UnsetType] = _UnsetType()


def constraint_name(exc: IntegrityError) -> str | None:
    """Constraint name from the underlying DBAPI error (psycopg diag), if any."""
    diag = getattr(exc.orig, "diag", None)
    name = getattr(diag, "constraint_name", None)
    return cast(str | None, name)
