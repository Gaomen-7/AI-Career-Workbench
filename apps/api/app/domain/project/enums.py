"""P2 Project Foundation domain enums (P2-T1).

Contract: docs/DATABASE_SCHEMA_P2_PROPOSAL_R2.md §3.1 (Q10) / §3.2 (Q3).
Database storage uses VARCHAR + named CHECK (never PostgreSQL native ENUM);
these StrEnum members are the Python-side single source of truth for the
allowed values, mirroring the P1 convention (app/domain/jd/enums.py).
"""

from enum import StrEnum


class ProjectStatus(StrEnum):
    """projects.status (R2 Q10): active / archived only.

    Archived projects are read-only (R2 §5); reactivation is an explicit
    metadata PATCH. No physical deletion exists for projects.
    """

    ACTIVE = "active"
    ARCHIVED = "archived"


class AvailabilityStatus(StrEnum):
    """git_repositories.availability_status (R2 Q3, special semantics).

    available ONLY means the local path exists and is accessible; it never
    asserts a valid Git repository (boundary principle: path existence !=
    Git validity). T2 returns an explicit Git verification error for non-Git
    directories instead of marking them unavailable. unavailable is set by
    later checks when a registered path disappears (internal primitive, no
    public PATCH in T1 per Q8).
    """

    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
