"use client";

import { useCallback, useEffect, useState } from "react";
import {
  api,
  shortSha,
  type Audit,
  type Dossier,
} from "@/lib/api";
import {
  Badge,
  EmptyState,
  ErrorBanner,
  Notice,
  Panel,
  sourceTone,
  verificationTone,
} from "@/components/ui";
import { AuditOutputView } from "@/components/AuditsTab";
import { enumLabel, formatApiError, formatBytes, formatInstant, t, type ApiErrorDisplay } from "@/i18n";

interface Props {
  projectId: string;
}

export default function DossierTab({ projectId }: Props) {
  const [dossier, setDossier] = useState<Dossier | null>(null);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.getDossier(projectId);
      setDossier(result);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  if (loading && !dossier) {
    return <EmptyState>{t("dossier.loading")}</EmptyState>;
  }
  if (!dossier) {
    return (
      <div className="tab-stack">
        <ErrorBanner message={error} />
        <button type="button" className="btn" onClick={() => void load()}>
          {t("common.retry")}
        </button>
      </div>
    );
  }

  const truncation = dossier.truncation;
  const anyTruncated =
    truncation.snapshots ||
    truncation.evidence ||
    truncation.audit ||
    truncation.contributions ||
    truncation.repositories;
  const truncatedPartitions: string[] = [];
  if (truncation.snapshots) truncatedPartitions.push(t("dossier.partitions.snapshots"));
  if (truncation.contributions) truncatedPartitions.push(t("dossier.partitions.contributions"));
  if (truncation.audit) truncatedPartitions.push(t("dossier.partitions.audit"));
  if (truncation.evidence) truncatedPartitions.push(t("dossier.partitions.evidence"));
  if (truncation.repositories) truncatedPartitions.push(t("dossier.partitions.repositories"));
  const repoById = new Map(dossier.repositories.map((repo) => [repo.id, repo]));
  const latestConfirmed: Audit | null = dossier.audit.latest_confirmed;
  const separator = t("common.listSeparator");

  return (
    <div className="tab-stack" data-testid="dossier-panel">
      <ErrorBanner message={error} />
      <Notice tone="info">{t("dossier.note")}</Notice>
      {anyTruncated ? (
        <div data-testid="dossier-truncation-summary">
          <Notice tone="warn">
            {t("dossier.truncationSummary", {
              policy: truncation.policy,
              parts: truncatedPartitions.join(t("common.pathSeparator")),
            })}
          </Notice>
        </div>
      ) : null}

      <Panel
        title={t("dossier.projectPanelTitle")}
        description={t("dossier.projectPanelDescription", {
          name: dossier.project.name,
          status: enumLabel("projectStatus", dossier.project.status),
        })}
        actions={
          <button
            type="button"
            className="btn"
            onClick={() => void load()}
            data-testid="dossier-refresh-button"
          >
            {t("common.refresh")}
          </button>
        }
        testId="dossier-project-panel"
      >
        <dl className="kv-grid">
          <div>
            <dt>{t("dossier.projectId")}</dt>
            <dd className="mono">{dossier.project.id}</dd>
          </div>
          <div>
            <dt>{t("dossier.goal")}</dt>
            <dd>{dossier.project.goal ?? t("common.dash")}</dd>
          </div>
          <div>
            <dt>{t("dossier.description")}</dt>
            <dd>{dossier.project.description ?? t("common.dash")}</dd>
          </div>
          <div>
            <dt>{t("dossier.techStack")}</dt>
            <dd>
              {dossier.project.tech_stack.join(t("common.pathSeparator")) || t("common.dash")}
            </dd>
          </div>
          <div>
            <dt>{t("dossier.createdAt")}</dt>
            <dd>{formatInstant(dossier.project.created_at)}</dd>
          </div>
          <div>
            <dt>{t("dossier.updatedAt")}</dt>
            <dd>{formatInstant(dossier.project.updated_at)}</dd>
          </div>
        </dl>
      </Panel>

      <Panel
        title={
          truncation.repositories
            ? t("dossier.repositoriesTitleTruncated", { count: dossier.repositories.length })
            : t("dossier.repositoriesTitle", { count: dossier.repositories.length })
        }
        description={
          truncation.repositories
            ? t("dossier.repositoriesDescriptionTruncated")
            : t("dossier.repositoriesDescription")
        }
        testId="dossier-repositories-panel"
      >
        {truncation.repositories ? (
          <div data-testid="dossier-repositories-truncated-notice">
            <Notice tone="warn">
              {t("dossier.repositoriesTruncatedNotice", {
                count: dossier.repositories.length,
              })}
            </Notice>
          </div>
        ) : null}
        {dossier.repositories.length === 0 ? (
          <EmptyState>
            {truncation.repositories
              ? t("dossier.repositoriesEmptyTruncated")
              : t("dossier.repositoriesEmpty")}
          </EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>{t("dossier.colRepo")}</th>
                <th>{t("dossier.colNormalizedPath")}</th>
                <th>{t("dossier.colAvailability")}</th>
                <th>{t("dossier.colLinkedAt")}</th>
              </tr>
            </thead>
            <tbody>
              {dossier.repositories.map((repo) => (
                <tr key={repo.id}>
                  <td>{repo.name}</td>
                  <td className="mono path-text">{repo.path_normalized}</td>
                  <td>{enumLabel("availabilityStatus", repo.availability_status)}</td>
                  <td>{formatInstant(repo.link.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>

      <Panel
        title={t("dossier.snapshotsTitle")}
        description={t("dossier.snapshotsDescription")}
        testId="dossier-snapshots-panel"
      >
        {truncation.snapshots ? (
          <div data-testid="dossier-snapshots-truncated-notice">
            <Notice tone="warn">{t("dossier.snapshotsTruncatedNotice")}</Notice>
          </div>
        ) : null}
        {dossier.snapshots.every((group) => group.items.length === 0) ? (
          <EmptyState>{t("dossier.snapshotsEmpty")}</EmptyState>
        ) : (
          <div className="list-stack">
            {dossier.snapshots.map((group) => (
              <div key={group.repository_id} className="sub-panel">
                <div className="meta-row">
                  <strong>{repoById.get(group.repository_id)?.name ?? group.repository_id}</strong>
                  <span>{t("dossier.totalCount", { count: group.total_count })}</span>
                  <span>{t("dossier.pageShown", { count: group.items.length })}</span>
                </div>
                {group.items.length === 0 ? (
                  <p className="muted">
                    {truncation.snapshots
                      ? t("dossier.groupSnapshotsTruncated")
                      : t("dossier.groupNoSnapshots")}
                  </p>
                ) : (
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>{t("dossier.colCommitSha")}</th>
                        <th>{t("dossier.colStatus")}</th>
                        <th>{t("dossier.colIntegrity")}</th>
                        <th>{t("dossier.colEntries")}</th>
                        <th>{t("dossier.colMetadataSize")}</th>
                        <th>{t("dossier.colImportedAt")}</th>
                        <th>{t("dossier.colSnapshotCreatedAt")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {group.items.map((rawItem) => {
                        const item = rawItem as Record<string, unknown>;
                        const id = String(item.id ?? "");
                        const snapshotStatus = String(item.snapshot_status ?? "");
                        const integrityStatus = String(item.integrity_status ?? "");
                        return (
                          <tr key={id}>
                            <td className="mono">
                              {shortSha(typeof item.commit_sha === "string" ? item.commit_sha : "")}
                            </td>
                            <td>
                              <Badge tone={snapshotStatus === "available" ? "ok" : "warn"}>
                                {enumLabel("snapshotStatus", snapshotStatus)}
                              </Badge>
                            </td>
                            <td>
                              <Badge tone={integrityStatus === "verified" ? "ok" : "warn"}>
                                {enumLabel("integrityStatus", integrityStatus)}
                              </Badge>
                            </td>
                            <td>{String(item.file_count ?? "")}</td>
                            <td>
                              {formatBytes(
                                typeof item.metadata_bytes === "number"
                                  ? item.metadata_bytes
                                  : null,
                              )}
                            </td>
                            <td>
                              {formatInstant(
                                typeof item.imported_at === "string" ? item.imported_at : null,
                              )}
                            </td>
                            <td>
                              {formatInstant(
                                typeof item.created_at === "string" ? item.created_at : null,
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                )}
              </div>
            ))}
          </div>
        )}
      </Panel>

      <Panel
        title={t("dossier.evidenceTitle", { count: dossier.evidence.total_count })}
        description={t("dossier.evidenceDescription")}
        testId="dossier-evidence-panel"
      >
        {truncation.evidence ? (
          <div data-testid="dossier-evidence-truncated-notice">
            <Notice tone="warn">{t("dossier.evidenceTruncatedNotice")}</Notice>
          </div>
        ) : null}
        <div className="chip-row">
          {Object.entries(dossier.evidence.source_type_counts).map(([source, count]) => (
            <Badge key={source} tone={sourceTone(source)}>
              {t("dossier.sourceCount", {
                source: enumLabel("evidenceSourceType", source),
                count,
              })}
            </Badge>
          ))}
        </div>
        <div className="meta-row">
          <span>
            {t("dossier.paginationRef", {
              endpoint: dossier.evidence.pagination.endpoint,
              limit: dossier.evidence.pagination.limit,
              offset: dossier.evidence.pagination.offset,
            })}
          </span>
          <span>
            {t("dossier.pageShownOfTotal", {
              shown: dossier.evidence.items.length,
              total: dossier.evidence.total_count,
            })}
          </span>
        </div>
        {dossier.evidence.items.length === 0 ? (
          <EmptyState>{t("dossier.evidenceEmpty")}</EmptyState>
        ) : (
          <div className="list-stack">
            {dossier.evidence.items.map((item) => (
              <article key={item.id} className="list-card column">
                <div className="list-card-title">
                  <strong>{item.title}</strong>
                  <Badge tone={sourceTone(item.source_type)}>
                    {enumLabel("evidenceSourceType", item.source_type)}
                  </Badge>
                  <Badge tone={verificationTone(item.verification_status)}>
                    {enumLabel("verificationStatus", item.verification_status)}
                  </Badge>
                  <Badge tone="neutral">
                    {enumLabel("evidenceType", item.evidence_type)}
                  </Badge>
                </div>
                <div className="meta-row">
                  <span>{t("dossier.sourceRef", { value: item.source_reference })}</span>
                  <span>{t("dossier.created", { time: formatInstant(item.created_at) })}</span>
                  <span>
                    {t("dossier.createdBy", { value: item.created_by ?? t("common.dash") })}
                  </span>
                </div>
                {item.content_hash ? (
                  <div className="meta-row">
                    <span>
                      {t("dossier.contentHash")}
                      <span className="mono break-all">{item.content_hash}</span>
                    </span>
                  </div>
                ) : null}
              </article>
            ))}
          </div>
        )}
      </Panel>

      <Panel
        title={t("dossier.auditTitle")}
        description={t("dossier.auditDescription")}
        testId="dossier-audit-panel"
      >
        {latestConfirmed ? (
          <div className="sub-panel">
            <div className="meta-row">
              <strong>
                {t("dossier.latestConfirmedTitle", { version: latestConfirmed.version_number })}
              </strong>
              <Badge tone="ok">{t("dossier.confirmed")}</Badge>
              <Badge tone="fixture">
                {t("dossier.fixtureBadge", { name: latestConfirmed.provider_name })}
              </Badge>
              <span>
                {t("dossier.confirmedAt", {
                  time: formatInstant(latestConfirmed.confirmed_at),
                })}
              </span>
            </div>
            <p className="muted">
              {t("dossier.providerLine", {
                name: latestConfirmed.provider_name,
                version: latestConfirmed.provider_version,
                template: latestConfirmed.template_version,
                fingerprint: shortSha(latestConfirmed.input_fingerprint),
              })}
            </p>
            <Notice tone="info">{t("dossier.userConfirmNote")}</Notice>
            <AuditOutputView audit={latestConfirmed} />
          </div>
        ) : truncation.audit ? (
          <div data-testid="dossier-audit-truncated-notice">
            <Notice tone="warn">{t("dossier.auditTruncatedNotice")}</Notice>
          </div>
        ) : (
          <EmptyState>{t("dossier.noConfirmedAudit")}</EmptyState>
        )}
        <div className="sub-panel">
          <strong>
            {truncation.audit
              ? t("dossier.auditHistoryTitleTruncated", {
                  count: dossier.audit.history.length,
                })
              : t("dossier.auditHistoryTitle", { count: dossier.audit.history.length })}
          </strong>
          {truncation.audit ? (
            <p className="muted" data-testid="dossier-audit-history-truncated-note">
              {t("dossier.auditHistoryTruncatedNote")}
            </p>
          ) : null}
          {dossier.audit.history.length === 0 ? (
            <p className="muted">
              {truncation.audit ? t("dossier.historyAllTruncated") : t("dossier.historyEmpty")}
            </p>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("dossier.colVersion")}</th>
                  <th>{t("dossier.colStatus")}</th>
                  <th>{t("dossier.colCreatedAt")}</th>
                </tr>
              </thead>
              <tbody>
                {dossier.audit.history.map((item) => (
                  <tr key={item.id}>
                    <td>{t("common.versionTag", { n: item.version_number })}</td>
                    <td>
                      <Badge tone={item.status === "confirmed" ? "ok" : "warn"}>
                        {enumLabel("auditStatus", item.status)}
                      </Badge>
                    </td>
                    <td>{formatInstant(item.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </Panel>

      <Panel
        title={t("dossier.contributionsTitle")}
        description={t("dossier.contributionsDescription")}
        testId="dossier-contributions-panel"
      >
        {dossier.contributions.latest ? (
          <div className="sub-panel">
            <div className="list-card-title">
              <strong>
                {t("common.versionWithLabel", {
                  version: dossier.contributions.latest.version_number,
                  label: dossier.contributions.latest.responsibility_area,
                })}
              </strong>
              <Badge tone="user">{t("dossier.userDeclared")}</Badge>
              <Badge tone="neutral">
                {t("dossier.aiAssistanceBadge", {
                  value: enumLabel(
                    "aiAssistanceLevel",
                    dossier.contributions.latest.ai_assistance_level,
                  ),
                })}
              </Badge>
            </div>
            <div className="meta-row">
              <span>
                {t("dossier.created", {
                  time: formatInstant(dossier.contributions.latest.created_at),
                })}
              </span>
              {dossier.contributions.latest.self_assessed_proficiency ? (
                <span>
                  {t("dossier.proficiencyBadge", {
                    value: enumLabel(
                      "proficiencyLevel",
                      dossier.contributions.latest.self_assessed_proficiency,
                    ),
                  })}
                </span>
              ) : null}
            </div>
            {dossier.contributions.latest.notes ? (
              <p>{dossier.contributions.latest.notes}</p>
            ) : null}
            <div className="claim-columns">
              <div>
                <span className="field-label">{t("dossier.tasks")}</span>
                <p>
                  {dossier.contributions.latest.claimed_tasks.join(separator) ||
                    t("common.dash")}
                </p>
              </div>
              <div>
                <span className="field-label">{t("dossier.designDecisions")}</span>
                <p>
                  {dossier.contributions.latest.claimed_design_decisions.join(separator) ||
                    t("common.dash")}
                </p>
              </div>
              <div>
                <span className="field-label">{t("dossier.implementation")}</span>
                <p>
                  {dossier.contributions.latest.claimed_implementation.join(separator) ||
                    t("common.dash")}
                </p>
              </div>
              <div>
                <span className="field-label">{t("dossier.testing")}</span>
                <p>
                  {dossier.contributions.latest.claimed_testing.join(separator) ||
                    t("common.dash")}
                </p>
              </div>
              <div>
                <span className="field-label">{t("dossier.reviews")}</span>
                <p>
                  {dossier.contributions.latest.claimed_reviews.join(separator) ||
                    t("common.dash")}
                </p>
              </div>
            </div>
          </div>
        ) : truncation.contributions ? (
          <div data-testid="dossier-contributions-truncated-notice">
            <Notice tone="warn">{t("dossier.contributionsTruncatedNotice")}</Notice>
          </div>
        ) : (
          <EmptyState>{t("dossier.contributionsEmpty")}</EmptyState>
        )}
        <div className="sub-panel">
          <strong>
            {truncation.contributions
              ? t("dossier.contributionsHistoryTitleTruncated", {
                  count: dossier.contributions.history.length,
                })
              : t("dossier.contributionsHistoryTitle", {
                  count: dossier.contributions.history.length,
                })}
          </strong>
          {dossier.contributions.history.length === 0 ? (
            <p className="muted">
              {truncation.contributions
                ? t("dossier.historyAllTruncated")
                : t("dossier.historyEmpty")}
            </p>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("dossier.colVersion")}</th>
                  <th>{t("dossier.colResponsibilityArea")}</th>
                  <th>{t("dossier.colCreatedAt")}</th>
                </tr>
              </thead>
              <tbody>
                {dossier.contributions.history.map((item) => (
                  <tr key={item.id}>
                    <td>{t("common.versionTag", { n: item.version_number })}</td>
                    <td>{item.responsibility_area}</td>
                    <td>{formatInstant(item.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </Panel>
    </div>
  );
}
