"use client";

import { useCallback, useEffect, useState } from "react";
import {
  p3Api,
  type GapAnalysisDetailResponse,
  type GapAnalysisSummary,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Notice, Panel } from "@/components/ui";
import { enumLabel, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";

function asText(value: unknown): string {
  if (typeof value === "string") return value;
  if (typeof value === "number") return String(value);
  return "";
}

export default function GapTab() {
  const [revisionId, setRevisionId] = useState("");
  const [jdAnalysisId, setJdAnalysisId] = useState("");
  const [analyses, setAnalyses] = useState<GapAnalysisSummary[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [detail, setDetail] = useState<GapAnalysisSummary & { freshness?: Record<string, unknown> } | null>(null);
  const [items, setItems] = useState<Array<Record<string, unknown>>>([]);
  const [recommendations, setRecommendations] = useState<Array<Record<string, unknown>>>([]);
  const [snapshot, setSnapshot] = useState<Record<string, unknown> | null>(null);
  const [includeRejected, setIncludeRejected] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadList = useCallback(async () => {
    setError(null);
    try {
      const result = await p3Api.listGapAnalyses();
      setAnalyses(result.items);
      setSelectedId((current) => {
        if (current && result.items.some((item) => item.id === current)) return current;
        return result.items[0]?.id ?? "";
      });
    } catch (err) {
      setError(formatApiError(err));
    }
  }, []);

  const openAnalysis = useCallback(async (gapId: string, rejected: boolean) => {
    if (!gapId) return;
    try {
      const [detailResult, itemsResult, recsResult] = await Promise.all([
        p3Api.getGapAnalysis(gapId, true),
        p3Api.listGapItems(gapId, { includeRejectedHistory: rejected }),
      p3Api.listGapRecommendations(gapId),
    ]);
      const envelope = detailResult as GapAnalysisDetailResponse;
      // Frozen API contract: detail is returned inside the { analysis, ... } envelope.
      setDetail({
        ...envelope.analysis,
        summary: envelope.summary ?? envelope.analysis.summary,
        ...(envelope.freshness ? { freshness: envelope.freshness } : {}),
      });
      setItems(itemsResult.items);
      setRecommendations(recsResult.items);
    } catch (err) {
      setError(formatApiError(err));
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadList();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadList]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSnapshot(null);
      void openAnalysis(selectedId, includeRejected);
    }, 0);
    return () => window.clearTimeout(timer);
  }, [selectedId, includeRejected, openAnalysis]);

  async function generate() {
    setError(null);
    setNotice(null);
    if (!revisionId.trim()) {
      setError(t("gap.revisionIdRequired"));
      return;
    }
    if (!jdAnalysisId.trim()) {
      setError(t("gap.jdAnalysisIdRequired"));
      return;
    }
    setBusy(true);
    try {
      const created = await p3Api.generateGapAnalysis({
        career_profile_revision_id: revisionId.trim(),
        jd_analysis_id: jdAnalysisId.trim(),
      });
      setNotice(t("gap.generated", { version: created.version }));
      await loadList();
      setSelectedId(created.id);
      await openAnalysis(created.id, includeRejected);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  async function confirmGapAnalysis() {
    if (!detail) return;
    setError(null);
    setNotice(null);
    if (detail.status !== "draft") {
      setError(t("gap.confirmRequired"));
      return;
    }
    setBusy(true);
    try {
      const confirmed = await p3Api.confirmGapAnalysis(detail.id);
      setNotice(t("gap.confirmed", { version: confirmed.version }));
      await loadList();
      await openAnalysis(confirmed.id, includeRejected);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  async function loadSnapshot() {
    if (!detail) return;
    setError(null);
    setBusy(true);
    try {
      const result = await p3Api.getGapSnapshot(detail.id);
      setSnapshot(result);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}

      <Panel
        title={t("gap.createTitle")}
        description={t("gap.createDescription")}
        testId="gap-create-panel"
      >
        <div className="inline-form wrap">
          <Field label={t("gap.revisionIdLabel")}>
            <input
              value={revisionId}
              onChange={(event) => setRevisionId(event.target.value)}
              placeholder={t("gap.revisionIdPlaceholder")}
              className="mono"
              data-testid="gap-revision-input"
            />
          </Field>
          <Field label={t("gap.jdAnalysisIdLabel")}>
            <input
              value={jdAnalysisId}
              onChange={(event) => setJdAnalysisId(event.target.value)}
              placeholder={t("gap.jdAnalysisIdPlaceholder")}
              className="mono"
              data-testid="gap-jd-input"
            />
          </Field>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void generate()}
            disabled={busy}
            data-testid="gap-generate-button"
          >
            {busy ? t("gap.generating") : t("gap.generateButton")}
          </button>
        </div>
      </Panel>

      <Panel
        title={t("gap.listTitle", { count: analyses.length })}
        testId="gap-list-panel"
      >
        {analyses.length === 0 ? (
          <EmptyState>{t("gap.empty")}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>{t("audits.colVersion")}</th>
                <th>{t("snapshots.colStatus")}</th>
                <th>{t("gap.ruleVersionColumn")}</th>
                <th>{t("snapshots.colCreatedAt")}</th>
                <th>{t("snapshots.colActions")}</th>
              </tr>
            </thead>
            <tbody>
              {analyses.map((analysis) => (
                <tr
                  key={analysis.id}
                  className={analysis.id === selectedId ? "row-active" : ""}
                >
                  <td>{t("common.versionTag", { n: analysis.version })}</td>
                  <td>
                    <Badge tone={analysis.status === "confirmed" ? "ok" : analysis.status === "draft" ? "warn" : "neutral"}>
                      {enumLabel("gapAnalysisStatus", analysis.status)}
                    </Badge>
                  </td>
                  <td className="mono">{analysis.rule_version}</td>
                  <td>{formatInstant(analysis.created_at)}</td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-small"
                      onClick={() => setSelectedId(analysis.id)}
                      data-testid={"gap-select-" + analysis.id}
                    >
                      {t("gap.selectAnalysis")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>

      {detail ? (
        <Panel
          title={t("gap.detailTitle", { version: detail.version })}
          description={t("gap.requirementCountLabel", { count: detail.requirement_count })}
          actions={
            <div className="row-actions">
              <button
                type="button"
                className="btn"
                onClick={() => void loadSnapshot()}
                disabled={busy}
                data-testid="gap-snapshot-button"
              >
                {t("gap.snapshotButton")}
              </button>
              {detail.status === "draft" ? (
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => void confirmGapAnalysis()}
                  disabled={busy}
                  data-testid="gap-confirm-button"
                >
                  {t("gap.confirmButton")}
                </button>
              ) : null}
            </div>
          }
          testId="gap-detail-panel"
        >
          <div className="meta-row">
            <Badge tone={detail.status === "confirmed" ? "ok" : "warn"}>
              {enumLabel("gapAnalysisStatus", detail.status)}
            </Badge>
            <span>{t("gap.ruleVersionLabel", { value: detail.rule_version })}</span>
            <span>
              {t("common.idLabel", { id: detail.id })}
            </span>
          </div>

          <div className="sub-panel">
            <strong>{t("gap.summaryTitle")}</strong>
            <pre className="code-block">{JSON.stringify(detail.summary, null, 2)}</pre>
          </div>
          {detail.freshness ? (
            <div className="sub-panel">
              <strong>{t("gap.freshnessTitle")}</strong>
              <pre className="code-block">{JSON.stringify(detail.freshness, null, 2)}</pre>
            </div>
          ) : null}

          <div className="meta-row">
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={includeRejected}
                onChange={(event) => setIncludeRejected(event.target.checked)}
              />
              <span>{t("gap.includeRejectedLabel")}</span>
            </label>
          </div>

          <h3>{t("gap.itemsTitle", { count: items.length })}</h3>
          {items.length === 0 ? (
            <EmptyState>{t("gap.itemsEmpty")}</EmptyState>
          ) : (
            <div className="list-stack">
              {items.map((item, index) => {
                const kind = asText(item.item_kind);
                const priority = asText(item.priority);
                const requirementId =
                  typeof item.requirement_id === "string" ? item.requirement_id : "";
                return (
                  <details key={asText(item.id) || String(index)} className="sub-panel">
                    <summary>
                      {kind ? <Badge tone="neutral">{enumLabel("gapItemKind", kind)}</Badge> : null}
                      {priority ? (
                        <Badge tone="warn">{enumLabel("gapPriority", priority)}</Badge>
                      ) : null}
                      {requirementId ? <span className="mono">{requirementId}</span> : null}
                    </summary>
                    <p className="muted">{t("gap.itemDetailLabel")}</p>
                    <pre className="code-block">{JSON.stringify(item, null, 2)}</pre>
                  </details>
                );
              })}
            </div>
          )}

          <h3>{t("gap.recommendationsTitle", { count: recommendations.length })}</h3>
          {recommendations.length === 0 ? (
            <EmptyState>{t("gap.recommendationsEmpty")}</EmptyState>
          ) : (
            <div className="list-stack">
              {recommendations.map((item, index) => {
                const kind = asText(item.recommendation_kind);
                const priority = asText(item.priority);
                return (
                  <details key={asText(item.id) || String(index)} className="sub-panel">
                    <summary>
                      {kind ? (
                        <Badge tone="neutral">{enumLabel("recommendationKind", kind)}</Badge>
                      ) : null}
                      {priority ? (
                        <Badge tone="warn">{enumLabel("gapPriority", priority)}</Badge>
                      ) : null}
                    </summary>
                    <p className="muted">{t("gap.recommendationDetailLabel")}</p>
                    <pre className="code-block">{JSON.stringify(item, null, 2)}</pre>
                  </details>
                );
              })}
            </div>
          )}

          {snapshot ? (
            <div className="sub-panel">
              <strong>{t("gap.snapshotTitle")}</strong>
              <pre className="code-block">{JSON.stringify(snapshot, null, 2)}</pre>
            </div>
          ) : null}
        </Panel>
      ) : null}
    </div>
  );
}
