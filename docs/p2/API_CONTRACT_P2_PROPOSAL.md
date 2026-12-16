# P2 API Contract Proposal V1.0

-   状态：Proposed
-   Base path：`/api/v1`
-   统一错误结构：`{code, message, request_id}`
-   有状态 POST/PATCH：必须带 `Idempotency-Key`
-   GET：不需要幂等键

## 1. Project APIs

  -------------------------------------------------------------------------------------------------------
  Method                  Endpoint                                                Purpose
  ----------------------- ------------------------------------------------------- -----------------------
  POST                    `/projects`                                             Create project

  GET                     `/projects`                                             List projects

  GET                     `/projects/{project_id}`                                Project detail

  PATCH                   `/projects/{project_id}`                                Update project metadata

  POST                    `/projects/{project_id}/repositories`                   Link registered
                                                                                  repository

  GET                     `/projects/{project_id}/repositories`                   List linked
                                                                                  repositories

  DELETE                  `/projects/{project_id}/repositories/{repository_id}`   Unlink only; preserve
                                                                                  repository/snapshots
  -------------------------------------------------------------------------------------------------------

## 2. Repository APIs

  -------------------------------------------------------------------------------------------
  Method                  Endpoint                                    Purpose
  ----------------------- ------------------------------------------- -----------------------
  POST                    `/repositories/discover`                    Discover repositories
                                                                      under fixed root

  POST                    `/repositories`                             Register discovered
                                                                      repository

  GET                     `/repositories`                             List registered
                                                                      repositories

  GET                     `/repositories/{repository_id}`             Repository detail

  POST                    `/repositories/{repository_id}/snapshots`   Import full commit SHA

  GET                     `/repositories/{repository_id}/snapshots`   Snapshot history

  GET                     `/snapshots/{snapshot_id}`                  Snapshot detail

  GET                     `/snapshots/{snapshot_id}/files`            Paginated metadata
                                                                      entries
  -------------------------------------------------------------------------------------------

### Snapshot request proposal

``` json
{
  "commit_sha": "<full object id>"
}
```

Do not accept arbitrary repository paths in snapshot creation. The
repository must already be registered through the fixed-root discovery
flow.

## 3. Evidence APIs

  Method   Endpoint                            Purpose
  -------- ----------------------------------- -------------------
  POST     `/projects/{project_id}/evidence`   Register evidence
  GET      `/projects/{project_id}/evidence`   List evidence
  GET      `/evidence/{evidence_id}`           Evidence detail

Evidence source type and evidence type are independent fields. Server
must reject invalid cross-project Snapshot/Evidence references.

## 4. Audit APIs

  ---------------------------------------------------------------------------------
  Method                  Endpoint                          Purpose
  ----------------------- --------------------------------- -----------------------
  POST                    `/projects/{project_id}/audits`   Create new audit
                                                            version

  GET                     `/projects/{project_id}/audits`   Audit history

  GET                     `/audits/{audit_id}`              Audit detail

  POST                    `/audits/{audit_id}/confirm`      Confirm immutable audit
                                                            version
  ---------------------------------------------------------------------------------

Audit creation request must explicitly identify the Evidence set or a
server-resolved immutable evidence manifest. Fixture Provider version
and template version are persisted.

## 5. Contribution APIs

  ----------------------------------------------------------------------------------------
  Method                  Endpoint                                 Purpose
  ----------------------- ---------------------------------------- -----------------------
  POST                    `/projects/{project_id}/contributions`   Create declaration
                                                                   version

  GET                     `/projects/{project_id}/contributions`   Contribution history

  GET                     `/projects/{project_id}/dossier`         Dossier aggregate
  ----------------------------------------------------------------------------------------

## 6. API invariants

-   All IDs are UUID.
-   All timestamps are UTC ISO-8601.
-   Repository discovery cannot escape the fixed workspace root.
-   Snapshot requires full Commit SHA.
-   Snapshot is idempotent by repository_id + commit_sha.
-   No endpoint executes code or invokes Git write operations.
-   Confirmed Audit is immutable.
-   Contribution Declaration is not system verification.
-   Evidence/Audit links must belong to the same Project.
-   Error responses do not expose local absolute paths, secrets or stack
    traces.

## 7. To be frozen in P2-T0

Request/response schemas, pagination parameters, concurrency tokens,
exact status codes, idempotency operation names, audit transition
errors, discovery limits and file metadata response encoding.
