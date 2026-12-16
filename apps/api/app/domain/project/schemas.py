"""Pydantic v2 strict domain input schemas for P2-T1 (R2 §3/§6).

Contract: docs/DATABASE_SCHEMA_P2_PROPOSAL_R2.md. Follows the P1 convention
(app/domain/jd/schemas.py): strict=True, extra="forbid" on every model;
length bounds align with the DB columns. These are domain input models,
not HTTP request models (HTTP parsing models live in the API layer).

Server-assigned fields are never creation inputs: ids, timestamps,
path_normalized (server-computed identity, R2 §3.2 — clients never submit
pre-normalized paths) and availability_status.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.jd.schemas import IdempotencyRecordIn

# P2 resource types recorded in the P1 idempotency ledger. T3-T5 append
# snapshot/evidence/audit/contribution; P1 types stay owned by P1.
P2ResourceType = Literal[
    "project", "repository", "snapshot", "evidence", "audit", "contribution"
]


class _StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class ProjectCreate(_StrictModel):
    """New project metadata (R2 Q2): name required; goal/description
    nullable; tech_stack defaults to [] via default_factory. status starts
    as active via the ORM default — archiving is a later lifecycle PATCH,
    never a creation input."""

    name: Annotated[str, Field(min_length=1, max_length=200)]
    goal: str | None = None
    description: str | None = None
    tech_stack: list[str] = Field(default_factory=list)


class RepositoryRegister(_StrictModel):
    """Repository registration input (R2 §3.2/§4): a raw client path plus
    an optional display name (defaults to the resolved directory basename
    in the Service). The server resolves/validates the path; submitting a
    pre-normalized path_normalized is not part of this contract."""

    path: Annotated[str, Field(min_length=1)]
    name: Annotated[str, Field(min_length=1, max_length=200)] | None = None


class ProjectIdempotencyRecordIn(IdempotencyRecordIn):
    """Additive P2 extension of the P1 ledger input (R2 §6, Q9).

    P1 schemas are frozen; this subclass ONLY widens resource_type for P2
    resources (project / repository). P1 operation naming, resource
    scoping, request-hash and storage-key rules are unchanged — the P1
    normalize_operation suffixing is preserved verbatim (R2 §6 clarification
    resolved by the PO authorization: P1 storage-key rules stay as-is).
    """

    # Pydantic v2 supports widening a field's Literal in a subclass; mypy
    # treats the override as an incompatible assignment (disjoint Literals).
    # Runtime validation is fully enforced by Pydantic — the ignore is
    # limited to this known static-checker limitation, nothing else.
    resource_type: P2ResourceType  # type: ignore[assignment]
