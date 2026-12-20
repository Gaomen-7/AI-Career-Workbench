"use client";

import { useCallback, useEffect, useState } from "react";
import {
  api,
  shortSha,
  type Audit,
  type AuditOutput,
  type AuditSection,
  type Evidence,
} from "@/lib/api";
import {
  Badge,
  EmptyState,
  ErrorBanner,
  Notice,
  Panel,
  sourceTone,
} from "@/components/ui";
import { enumLabel, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";

interface Props {
  projectId: string;
}

const CONTENT_SECTIONS = [
  { key: "project_overview", label: t("audits.sectionProjectOverview") },
  { key: "goals", label: t("audits.sectionGoals") },
  { key: "architecture_summary", label: t("audits.sectionArchitectureSummary") },
  { key: "implementation_summary", label: t("audits.sectionImplementationSummary") },
  { key: "engineering_decisions", label: t("audits.sectionEngineeringDecisions") },
  { key: "testing_summary", label: t("audits.sectionTestingSummary") },
  { key: "issues_and_resolutions", label: t("audits.sectionIssuesAndResolutions") },
  { key: "contribution_summary", label: t("audits.sectionContributionSummary") },
  { key: "limitations", label: t("audits.sectionLimitations") },
  { key: "risks", label: t("audits.sectionRisks") },
] as const satisfies ReadonlyArray<{ key: string; label: string }>;

function statusTone(status: string): "ok" | "warn" | "danger" | "neutral" {
  if (status === "confirmed") return "ok";
  if (status === "review_required") return "warn";
  if (status === "failed") return "danger";
  return "neutral";
}

function markerTone(marker: string): "ok" | "user" | "warn" {
  if (marker === "evidence_linked") return "ok";
  if (marker === "user_declared") return "user";
  return "warn";
}

function isAuditSection(value: unknown): value is AuditSection {
  return (
    typeof value === "object" &&
    value !== null &&
    Array.isArray((value as { items?: unknown }).items)
  );
}

export function AuditOutputView({ audit }: { audit: Audit }) {
  const output: AuditOutput | null = audit.output_json;
  if (!output) {
    return (
      <EmptyState>
        {t("audits.noOutput", { status: enumLabel("auditStatus", audit.status) })}
      </EmptyState>
    );
  }
  const links = output.evidence_links;
  const unverified = output.unverified_claims;
  return (
    <div className="audit-output">
      {CONTENT_SECTIONS.map((section) => {
        const value = output[section.key];
        if (!isAuditSection(value)) return null;
        return (
          <article key={section.key} className="claim-section">
            <h4>{section.label}</h4>
            {value.items.length === 0 ? (
              <p className="muted">{t("audits.noClaimItems")}</p>
            ) : (
              value.items.map((item) => (
                <div key={item.claim_key} className="claim-item">
                  <div className="meta-row">
                    <span className="mono">{item.claim_key}</span>
                    <Badge tone={markerTone(item.verification_marker)}>
                      {enumLabel("verificationMarker", item.verification_marker)}
                    </Badge>
                  </div>
                  <p>{item.claim}</p>
                  <div className="meta-row">
                    <span>
                      {t("audits.linkEvidenceLabel", {
                        value:
                          item.evidence_ids.length > 0
                            ? item.evidence_ids.join(", ")
                            : t("common.none"),
                      })}
                    </span>
                  </div>
                </div>
              ))
            )}
            {value.missing_information.length > 0 ? (
              <div className="meta-row">
                <span>
                  {t("audits.missingInfoLabel", {
                    value: value.missing_information.join(t("common.listSeparator")),
                  })}
                </span>
              </div>
            ) : null}
          </article>
        );
      })}
      {links && Array.isArray(links.items) ? (
        <details className="sub-panel">
          <summary>{t("audits.linksSummary", { count: links.items.length })}</summary>
          <table className="data-table">
            <thead>
              <tr>
                <th>{t("audits.colClaimKey")}</th>
                <th>{t("audits.colEvidenceId")}</th>
                <th>{t("audits.colLinkRole")}</th>
              </tr>
            </thead>
            <tbody>
              {links.items.map((link) => (
                <tr key={`${link.claim_key}-${link.evidence_id}`}>
                  <td className="mono">{link.claim_key}</td>
                  <td className="mono">{shortSha(link.evidence_id)}</td>
                  <td>
                    <Badge
                      tone={
                        link.link_role === "supports"
                          ? "ok"
                          : link.link_role === "contradicts"
                            ? "danger"
                            : "neutral"
                      }
                    >
                      {enumLabel("auditLinkRole", link.link_role)}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      ) : null}
      {unverified && Array.isArray(unverified.items) ? (
        <div className="sub-panel">
          <strong>{t("audits.unverifiedTitle", { count: unverified.items.length })}</strong>
          {unverified.items.length === 0 ? (
            <p className="muted">{t("common.none")}</p>
          ) : (
            <ul>
              {unverified.items.map((item) => (
                <li key={item.claim_key}>
                  {t("audits.claimReason", { key: item.claim_key, reason: item.reason })}
                </li>
              ))}
            </ul>
          )}
        </div>
      ) : null}
    </div>
  );
}

export default function AuditsTab({ projectId }: Props) {
  const [audits, setAudits] = useState<Audit[]>([]);
  const [evidence, setEvidence] = useState<Evidence[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [parentId, setParentId] = useState("");
  const [selectedAuditId, setSelectedAuditId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [auditResult, evidenceResult] = await Promise.all([
        api.listAudits(projectId),
        api.listEvidence(projectId),
      ]);
      setAudits(auditResult.items);
      setEvidence(evidenceResult.items);
      setSelectedAuditId((current) => {
        if (current && auditResult.items.some((item) => item.id === current)) return current;
        return auditResult.items[0]?.id ?? "";
      });
    } catch (err) {
      setError(formatApiError(err));
    }
  }, [projectId]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  function toggleEvidence(id: string) {
    setSelectedIds((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  }

  async function createAudit() {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const audit = await api.createAudit(
        projectId,
        selectedIds,
        parentId || null,
      );
      setParentId("");
      setNotice(
        audit.status === "failed"
          ? t("audits.generatedFailedNotice")
          : t("audits.createdNotice", { version: audit.version_number }),
      );
      await load();
      setSelectedAuditId(audit.id);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  async function confirmAudit(audit: Audit) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const confirmed = await api.confirmAudit(audit.id);
      setNotice(t("audits.confirmedNoticeToast", { version: confirmed.version_number }));
      await load();
      setSelectedAuditId(confirmed.id);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  const selectedAudit = audits.find((item) => item.id === selectedAuditId) ?? null;

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}
      <Panel
        title={t("audits.createTitle")}
        description={t("audits.createDescription")}
        testId="audit-create-panel"
      >
        <div className="field">
          <span className="field-label">
            {t("audits.selectEvidenceLabel", { count: selectedIds.length })}
          </span>
          {evidence.length === 0 ? (
            <EmptyState>{t("audits.noEvidence")}</EmptyState>
          ) : (
            <div className="checkbox-grid">
              {evidence.map((item) => (
                <label key={item.id} className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={selectedIds.includes(item.id)}
                    onChange={() => toggleEvidence(item.id)}
                    data-testid={`audit-evidence-checkbox-${item.id}`}
                  />
                  <Badge tone={sourceTone(item.source_type)}>
                    {enumLabel("evidenceSourceType", item.source_type)}
                  </Badge>
                  <span>
                    {t("audits.evidenceOption", {
                      type: enumLabel("evidenceType", item.evidence_type),
                      title: item.title,
                    })}
                  </span>
                </label>
              ))}
            </div>
          )}
        </div>
        <div className="inline-form wrap">
          <label className="field inline-field">
            <span className="field-label">{t("audits.parentLabel")}</span>
            <select
              value={parentId}
              onChange={(event) => setParentId(event.target.value)}
              data-testid="audit-parent-select"
            >
              <option value="">{t("audits.parentNone")}</option>
              {audits.map((audit) => (
                <option key={audit.id} value={audit.id}>
                  {t("audits.parentOption", {
                    version: audit.version_number,
                    status: enumLabel("auditStatus", audit.status),
                  })}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void createAudit()}
            disabled={busy}
            data-testid="audit-create-button"
          >
            {busy ? t("audits.generating") : t("audits.createButton")}
          </button>
        </div>
      </Panel>

      <Panel
        title={t("audits.historyTitle", { count: audits.length })}
        description={t("audits.historyDescription")}
        testId="audit-list-panel"
      >
        {audits.length === 0 ? (
          <EmptyState>{t("audits.empty")}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>{t("audits.colVersion")}</th>
                <th>{t("audits.colStatus")}</th>
                <th>{t("audits.colProvider")}</th>
                <th>{t("audits.colFingerprint")}</th>
                <th>{t("audits.colCreatedAt")}</th>
                <th>{t("audits.colConfirmedAt")}</th>
                <th>{t("audits.colActions")}</th>
              </tr>
            </thead>
            <tbody>
              {audits.map((audit) => (
                <tr
                  key={audit.id}
                  className={audit.id === selectedAuditId ? "row-active" : ""}
                >
                  <td>{t("common.versionTag", { n: audit.version_number })}</td>
                  <td>
                    <Badge tone={statusTone(audit.status)}>
                      {enumLabel("auditStatus", audit.status)}
                    </Badge>
                  </td>
                  <td>{t("audits.providerName")}</td>
                  <td className="mono">{shortSha(audit.input_fingerprint)}</td>
                  <td>{formatInstant(audit.created_at)}</td>
                  <td>{formatInstant(audit.confirmed_at)}</td>
                  <td>
                    <div className="row-actions">
                      <button
                        type="button"
                        className="btn btn-small"
                        onClick={() => setSelectedAuditId(audit.id)}
                        data-testid={`audit-select-${audit.id}`}
                      >
                        {t("common.view")}
                      </button>
                      {audit.status === "review_required" ? (
                        <button
                          type="button"
                          className="btn btn-small btn-primary"
                          disabled={busy}
                          onClick={() => void confirmAudit(audit)}
                          data-testid={`audit-confirm-${audit.id}`}
                        >
                          {t("common.confirm")}
                        </button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>

      {selectedAudit ? (
        <Panel
          title={t("audits.detailTitle", { version: selectedAudit.version_number })}
          description={t("audits.detailDescription", {
            name: selectedAudit.provider_name,
            version: selectedAudit.provider_version,
            template: selectedAudit.template_version,
          })}
          testId="audit-detail-panel"
        >
          {selectedAudit.status !== "confirmed" ? (
            <Notice tone="warn">
              {t("audits.unconfirmedNotice", {
                status: enumLabel("auditStatus", selectedAudit.status),
              })}
            </Notice>
          ) : (
            <Notice tone="ok">{t("audits.confirmedNotice")}</Notice>
          )}
          <div className="meta-row">
            <span>
              {t("audits.fingerprintLabel")}
              <span className="mono break-all">{selectedAudit.input_fingerprint}</span>
            </span>
            <span>
              {t("audits.generatedAtLabel", { time: formatInstant(selectedAudit.generated_at) })}
            </span>
            <span>
              {t("audits.confirmedAtLabel", { time: formatInstant(selectedAudit.confirmed_at) })}
            </span>
          </div>
          <details className="sub-panel">
            <summary>{t("common.techDetailsLabel")}</summary>
            <pre className="code-block">
              {JSON.stringify(selectedAudit.input_manifest_json, null, 2)}
            </pre>
          </details>
          <AuditOutputView audit={selectedAudit} />
        </Panel>
      ) : null}
    </div>
  );
}
