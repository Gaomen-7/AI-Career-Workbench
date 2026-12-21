"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ApiError,
  careerPackApi,
  exportCareerPackMarkdown,
  jdApi,
  p3Api,
  shortSha,
  type CareerPackBlock,
  type CareerPackDetail,
  type CareerPackSummary,
  type GapAnalysisDetailResponse,
  type JdAnalysisDetail,
  type ProfileRevisionDetail,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Notice, Panel, type BadgeTone } from "@/components/ui";
import InterviewPracticePanel from "@/components/InterviewPracticePanel";
import { enumLabel, enumOptions, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";
import type { WorkbenchTabProps } from "@/lib/workbench";

function blockTone(kind: string): BadgeTone {
  switch (kind) {
    case "existing_claim":
      return "ok";
    case "suggestion":
      return "info";
    case "pending":
      return "warn";
    case "generic_example":
      return "neutral";
    case "user_edited":
      return "user";
    default:
      return "neutral";
  }
}

function packTone(status: string): BadgeTone {
  switch (status) {
    case "confirmed":
      return "ok";
    case "draft":
      return "warn";
    default:
      return "neutral";
  }
}

function BlockCard({
  block,
  editable,
  value,
  dirty,
  onChange,
}: {
  block: CareerPackBlock;
  editable: boolean;
  value: string;
  dirty: boolean;
  onChange: (next: string) => void;
}) {
  return (
    <div
      className="sub-panel"
      data-testid={"career-pack-block-" + block.block_id}
      data-block-kind={block.kind}
      data-block-edited={block.edited ? "true" : "false"}
      data-block-dirty={dirty ? "true" : "false"}
    >
      <div className="meta-row">
        <strong>{block.title}</strong>
        <Badge tone={blockTone(block.kind)}>{enumLabel("careerPackBlockKind", block.kind)}</Badge>
        {dirty ? <Badge tone="warn">{t("careerPack.unsavedBadge")}</Badge> : null}
      </div>
      {editable ? (
        <textarea
          rows={Math.min(10, Math.max(3, value.split("\n").length + 1))}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          aria-label={t("careerPack.editAria", { title: block.title })}
          data-testid={"career-pack-input-" + block.block_id}
        />
      ) : (
        <p style={{ whiteSpace: "pre-wrap" }} data-testid={"career-pack-content-" + block.block_id}>
          {block.content}
        </p>
      )}
      {block.edited ? <Notice tone="warn">{t("careerPack.blockEditedNotice")}</Notice> : null}
      {block.edited ? (
        <details className="sub-panel">
          <summary>{t("careerPack.generatedContentLabel")}</summary>
          <p style={{ whiteSpace: "pre-wrap" }}>{block.generated_content}</p>
        </details>
      ) : null}
      <div className="meta-row">
        <span>{t("careerPack.provenanceTitle")}</span>
        {block.provenance.map((entry, index) => (
          <Badge key={entry.ref_type + ":" + entry.ref_id + ":" + index} tone="neutral">
            {entry.label}
          </Badge>
        ))}
      </div>
      {block.evidence_summary ? (
        <div className="meta-row">
          <span>
            {t("careerPack.evidenceSummaryLabel", {
              supporting: block.evidence_summary.supporting_count,
              total: block.evidence_summary.total_evidence_count,
              sufficient: block.evidence_summary.sufficient ? t("gap.yes") : t("gap.no"),
            })}
          </span>
        </div>
      ) : null}
      {block.provenance.some((entry) => entry.detail) ? (
        <details className="sub-panel">
          <summary>{t("careerPack.provenanceDetailTitle")}</summary>
          {block.provenance
            .filter((entry) => entry.detail)
            .map((entry, index) => (
              <div key={"detail-" + entry.ref_id + ":" + index} className="meta-row">
                <span>
                  {t("careerPack.provenanceDetailLine", {
                    label: entry.label,
                    detail: entry.detail ?? "",
                  })}
                </span>
              </div>
            ))}
        </details>
      ) : null}
    </div>
  );
}

export default function CareerPackTab({ selection, onSelect, onNavigate }: WorkbenchTabProps) {
  const [gapDetail, setGapDetail] = useState<GapAnalysisDetailResponse | null>(null);
  const [revision, setRevision] = useState<ProfileRevisionDetail | null>(null);
  const [analysis, setAnalysis] = useState<JdAnalysisDetail | null>(null);
  const [jobTitle, setJobTitle] = useState<string | null>(null);
  const [contextLoading, setContextLoading] = useState(false);

  const [packs, setPacks] = useState<CareerPackSummary[]>([]);
  const [detail, setDetail] = useState<CareerPackDetail | null>(null);
  const [loadingPackId, setLoadingPackId] = useState("");

  const [busy, setBusy] = useState<"" | "generate" | "save" | "confirm" | "export">("");
  const actionLock = useRef(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [draftEdits, setDraftEdits] = useState<Record<string, string>>({});
  const [exportMode, setExportMode] = useState<"external" | "internal">("external");
  const [includeEvidenceNotes, setIncludeEvidenceNotes] = useState(false);
  const [exported, setExported] = useState<{ filename: string; markdown: string } | null>(null);

  const applyError = useCallback((err: unknown) => {
    setError(formatApiError(err));
    if (!(err instanceof ApiError)) return;
    switch (err.code) {
      case "gap_analysis_not_confirmed":
        setHint(t("careerPack.errorGapNotConfirmed"));
        break;
      case "gap_analysis_stale":
        setHint(t("careerPack.errorGapStale"));
        break;
      case "gap_analysis_superseded":
        setHint(t("careerPack.errorGapSuperseded"));
        break;
      case "gap_analysis_not_found":
        setHint(t("careerPack.errorGapNotFound"));
        break;
      case "career_pack_stale":
        setHint(t("careerPack.errorPackStale"));
        break;
      case "career_pack_superseded":
        setHint(t("careerPack.errorPackSuperseded"));
        break;
      case "career_pack_not_confirmed":
        setHint(t("careerPack.errorPackNotConfirmed"));
        break;
      case "career_pack_integrity_error":
        setHint(t("careerPack.errorIntegrity"));
        break;
      case "version_conflict":
        setHint(t("careerPack.errorVersionConflict"));
        break;
      case "invalid_state_transition":
        setHint(t("careerPack.errorInvalidState"));
        break;
      case "idempotency_conflict":
        setHint(t("careerPack.errorIdempotencyConflict"));
        break;
      case "validation_error":
        setHint(t("careerPack.errorValidation"));
        break;
      default:
        break;
    }
  }, []);

  const loadPackDetail = useCallback(
    async (packId: string) => {
      setLoadingPackId(packId);
      try {
        const result = await careerPackApi.getCareerPack(packId, true);
        setDetail(result);
        setDraftEdits({});
        setExported(null);
      } catch (err) {
        applyError(err);
        setDetail(null);
      } finally {
        setLoadingPackId("");
      }
    },
    [applyError],
  );

  const refreshList = useCallback(async (gapId: string) => {
    const result = await careerPackApi.listCareerPacks({ gapAnalysisId: gapId });
    const sorted = [...result.items].sort((a, b) => b.version - a.version);
    setPacks(sorted);
    return sorted;
  }, []);

  useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(() => {
      async function run() {
        setError(null);
        setHint(null);
        setNotice(null);
        setExported(null);
        const gapId = selection.gapAnalysisId;
        if (!gapId) {
          setGapDetail(null);
          setRevision(null);
          setAnalysis(null);
          setJobTitle(null);
          setDraftEdits({});
          try {
            const result = await careerPackApi.listCareerPacks({});
            if (cancelled) return;
            let items = result.items;
            if (selection.profileRevisionId) {
              items = items.filter(
                (item) => item.career_profile_revision_id === selection.profileRevisionId,
              );
            }
            if (selection.analysisId) {
              items = items.filter((item) => item.jd_analysis_id === selection.analysisId);
            }
            const sorted = [...items].sort(
              (a, b) => Date.parse(b.updated_at) - Date.parse(a.updated_at),
            );
            setPacks(sorted);
            if (sorted.length > 0) {
              await loadPackDetail(sorted[0].id);
            } else {
              setDetail(null);
            }
          } catch (err) {
            if (!cancelled) {
              applyError(err);
              setPacks([]);
              setDetail(null);
            }
          }
          return;
        }
        setContextLoading(true);
        try {
          const gapResult = await p3Api.getGapAnalysis(gapId, true);
          if (cancelled) return;
          setGapDetail(gapResult);
          const revisionId = selection.profileRevisionId ?? gapResult.analysis.career_profile_revision_id;
          const analysisId = selection.analysisId ?? gapResult.analysis.jd_analysis_id;
          if (revisionId) {
            try {
              const rev = await p3Api.getRevision(revisionId);
              if (!cancelled) setRevision(rev);
            } catch {
              if (!cancelled) setRevision(null);
            }
          } else {
            setRevision(null);
          }
          if (analysisId) {
            try {
              const jd = await jdApi.getAnalysis(analysisId);
              if (!cancelled) setAnalysis(jd);
              if (jd.job_id) {
                try {
                  const job = await jdApi.getJob(jd.job_id);
                  if (!cancelled) setJobTitle(job.title);
                } catch {
                  if (!cancelled) setJobTitle(null);
                }
              } else {
                setJobTitle(null);
              }
            } catch {
              if (!cancelled) {
                setAnalysis(null);
                setJobTitle(null);
              }
            }
          } else {
            setAnalysis(null);
            setJobTitle(null);
          }
          const sorted = await refreshList(gapId);
          if (cancelled) return;
          if (sorted.length > 0) {
            await loadPackDetail(sorted[0].id);
          } else {
            setDetail(null);
            setDraftEdits({});
          }
        } catch (err) {
          if (!cancelled) {
            applyError(err);
            setGapDetail(null);
            setPacks([]);
            setDetail(null);
          }
        } finally {
          if (!cancelled) setContextLoading(false);
        }
      }
      void run();
    }, 0);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [
    selection.gapAnalysisId,
    selection.profileRevisionId,
    selection.analysisId,
    refreshList,
    loadPackDetail,
    applyError,
  ]);

  const hasUnsaved = useMemo(() => {
    if (!detail || detail.status !== "draft") return false;
    return detail.sections.some((section) =>
      section.blocks.some(
        (block) =>
          draftEdits[block.block_id] !== undefined && draftEdits[block.block_id] !== block.content,
      ),
    );
  }, [detail, draftEdits]);

  useEffect(() => {
    if (!hasUnsaved) return;
    const handler = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [hasUnsaved]);

  const gapConfirmed = gapDetail?.analysis.status === "confirmed";
  const gapStale = gapDetail?.freshness ? !gapDetail.freshness.matches_current_inputs : false;
  const gapReady = Boolean(gapConfirmed && !gapStale);

  async function generatePack() {
    const gapId = selection.gapAnalysisId;
    if (!gapId || actionLock.current) return;
    actionLock.current = true;
    setBusy("generate");
    setError(null);
    setHint(null);
    setNotice(null);
    try {
      const created = await careerPackApi.generateCareerPack(gapId);
      setDetail(created);
      setDraftEdits({});
      setExported(null);
      setNotice(t("careerPack.generated", { version: created.version }));
      await refreshList(gapId);
    } catch (err) {
      applyError(err);
    } finally {
      setBusy("");
      actionLock.current = false;
    }
  }

  function selectPack(packId: string) {
    if (!detail || detail.id !== packId) {
      if (hasUnsaved && !window.confirm(t("careerPack.unsavedConfirm"))) return;
    }
    setError(null);
    setHint(null);
    setNotice(null);
    void loadPackDetail(packId);
  }

  async function saveEdits() {
    if (!detail || detail.status !== "draft" || actionLock.current) return;
    const edits: Array<{ block_id: string; content: string }> = [];
    for (const section of detail.sections) {
      for (const block of section.blocks) {
        const next = draftEdits[block.block_id];
        if (next !== undefined && next !== block.content) {
          if (!next.trim()) {
            setHint(t("careerPack.errorValidation"));
            return;
          }
          edits.push({ block_id: block.block_id, content: next });
        }
      }
    }
    if (edits.length === 0) {
      setNotice(t("careerPack.saveNoChanges"));
      return;
    }
    actionLock.current = true;
    setBusy("save");
    setError(null);
    setHint(null);
    setNotice(null);
    try {
      const updated = await careerPackApi.updateCareerPack(detail.id, {
        expected_updated_at: detail.updated_at,
        edits,
      });
      setDetail(updated);
      setDraftEdits({});
      setNotice(t("careerPack.saved", { version: updated.version }));
      if (selection.gapAnalysisId) await refreshList(selection.gapAnalysisId);
    } catch (err) {
      applyError(err);
      if (err instanceof ApiError && err.code === "version_conflict") {
        try {
          const latest = await careerPackApi.getCareerPack(detail.id, true);
          setDetail(latest);
          setDraftEdits({});
        } catch {
          // keep the conflict message; the user can refresh manually
        }
      }
    } finally {
      setBusy("");
      actionLock.current = false;
    }
  }

  async function confirmPack() {
    if (!detail || detail.status !== "draft" || actionLock.current) return;
    actionLock.current = true;
    setBusy("confirm");
    setError(null);
    setHint(null);
    setNotice(null);
    try {
      const confirmed = await careerPackApi.confirmCareerPack(detail.id);
      setDetail(confirmed);
      setDraftEdits({});
      setNotice(t("careerPack.confirmSuccess", { version: confirmed.version }));
      if (selection.gapAnalysisId) await refreshList(selection.gapAnalysisId);
    } catch (err) {
      applyError(err);
      if (err instanceof ApiError && err.code === "invalid_state_transition") {
        try {
          const latest = await careerPackApi.getCareerPack(detail.id, true);
          setDetail(latest);
          setDraftEdits({});
          if (selection.gapAnalysisId) await refreshList(selection.gapAnalysisId);
        } catch {
          // keep the error banner
        }
      }
    } finally {
      setBusy("");
      actionLock.current = false;
    }
  }

  async function exportMarkdown() {
    if (!detail || detail.status !== "confirmed" || actionLock.current) return;
    actionLock.current = true;
    setBusy("export");
    setError(null);
    setHint(null);
    setNotice(null);
    try {
      const result = await exportCareerPackMarkdown(detail.id, {
        sourceMode: exportMode,
        includeEvidenceNotes,
      });
      setExported(result);
      setNotice(t("careerPack.exportSuccess", { filename: result.filename }));
      try {
        const blob = new Blob([result.markdown], { type: "text/markdown;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = result.filename;
        document.body.appendChild(anchor);
        anchor.click();
        anchor.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      } catch {
        // Preview stays available even if the browser blocks automatic download.
      }
    } catch (err) {
      applyError(err);
    } finally {
      setBusy("");
      actionLock.current = false;
    }
  }

  function discardEdits() {
    setDraftEdits({});
    setNotice(null);
    setHint(null);
  }

  const gapId = selection.gapAnalysisId;
  const detailFresh = detail?.freshness ? detail.freshness.matches_current_inputs : false;

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {hint ? <Notice tone="warn">{hint}</Notice> : null}
      {notice ? <Notice tone="ok">{notice}</Notice> : null}

      <Panel
        title={t("careerPack.contextTitle")}
        description={t("careerPack.description")}
        testId="career-pack-context-panel"
      >
        <Notice tone="info">{t("careerPack.boundaryNote")}</Notice>
        {contextLoading ? <p className="muted">{t("common.loading")}</p> : null}
        {!gapId ? (
          <div data-testid="career-pack-empty">
            <EmptyState>{t("careerPack.missingGap")}</EmptyState>
            <div className="row-actions">
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => onNavigate("gap")}
                data-testid="career-pack-go-gap-button"
              >
                {t("careerPack.goGap")}
              </button>
            </div>
          </div>
        ) : (
          <>
            <div className="form-grid form-grid-2">
              <div className="sub-panel">
                <h4>{t("careerPack.selectedGapLabel", { value: gapDetail ? "v" + gapDetail.analysis.version : shortSha(gapId) })}</h4>
                {gapDetail ? (
                  <div className="meta-row">
                    <Badge tone={gapConfirmed ? "ok" : "warn"}>
                      {enumLabel("gapAnalysisStatus", gapDetail.analysis.status)}
                    </Badge>
                    <span>
                      {t("careerPack.gapStatusValue", {
                        version: gapDetail.analysis.version,
                        status: enumLabel("gapAnalysisStatus", gapDetail.analysis.status),
                      })}
                    </span>
                  </div>
                ) : (
                  <p className="muted">{t("common.loading")}</p>
                )}
                <div className="meta-row">
                  {revision ? (
                    <span>
                      {t("careerPack.revisionStatusValue", {
                        version: revision.version,
                        status: enumLabel("profileRevisionStatus", revision.status),
                      })}
                    </span>
                  ) : (
                    <span className="muted">{t("careerPack.missingRevision")}</span>
                  )}
                </div>
                <button
                  type="button"
                  className="btn"
                  onClick={() => onNavigate("profile")}
                  data-testid="career-pack-go-profile-button"
                >
                  {t("careerPack.goProfile")}
                </button>
              </div>
              <div className="sub-panel">
                <h4>
                  {analysis
                    ? t("careerPack.selectedAnalysisLabel", { value: "v" + analysis.version })
                    : t("careerPack.missingAnalysis")}
                </h4>
                {jobTitle ? <div className="meta-row">{t("careerPack.jobTitleValue", { title: jobTitle })}</div> : null}
                {analysis ? (
                  <div className="meta-row">
                    <Badge tone={analysis.status === "confirmed" ? "ok" : "warn"}>
                      {enumLabel("jdAnalysisStatus", analysis.status)}
                    </Badge>
                    <span>
                      {t("careerPack.analysisStatusValue", {
                        version: analysis.version,
                        status: enumLabel("jdAnalysisStatus", analysis.status),
                      })}
                    </span>
                  </div>
                ) : null}
                <div className="row-actions">
                  <button
                    type="button"
                    className="btn"
                    onClick={() => onNavigate("job")}
                    data-testid="career-pack-go-job-button"
                  >
                    {t("careerPack.goJob")}
                  </button>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => onNavigate("mapping")}
                    data-testid="career-pack-go-mapping-button"
                  >
                    {t("careerPack.goMapping")}
                  </button>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => onNavigate("gap")}
                    data-testid="career-pack-goto-gap-button"
                  >
                    {t("careerPack.goGap")}
                  </button>
                </div>
              </div>
            </div>

            {gapDetail ? (
              !gapConfirmed ? (
                <Notice tone="warn">
                  {t("careerPack.gapDraftWarning", {
                    status: enumLabel("gapAnalysisStatus", gapDetail.analysis.status),
                  })}
                </Notice>
              ) : gapStale ? (
                <Notice tone="warn">{t("careerPack.gapStaleWarning")}</Notice>
              ) : (
                <Notice tone="ok">{t("careerPack.gapFreshnessOk")}</Notice>
              )
            ) : null}

            <div className="row-actions">
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => void generatePack()}
                disabled={!gapReady || busy !== ""}
                data-testid="career-pack-generate-button"
              >
                {busy === "generate"
                  ? t("careerPack.generating")
                  : packs.length > 0
                    ? t("careerPack.regenerateButton")
                    : t("careerPack.generateButton")}
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => {
                  if (gapId) void refreshList(gapId);
                }}
                disabled={contextLoading}
                data-testid="career-pack-refresh-button"
              >
                {t("careerPack.refreshList")}
              </button>
            </div>
          </>
        )}
      </Panel>

      {packs.length > 0 || gapId ? (
        packs.length > 0 ? (
          <Panel
            title={
              gapId
                ? t("careerPack.listTitle", { count: packs.length })
                : t("careerPack.allPacksTitle", { count: packs.length })
            }
            description={gapId ? t("careerPack.historyHint") : t("careerPack.allPacksHint")}
            testId="career-pack-history-panel"
          >
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("audits.colVersion")}</th>
                  <th>{t("snapshots.colStatus")}</th>
                  <th>{t("snapshots.colCreatedAt")}</th>
                  <th>{t("snapshots.colActions")}</th>
                </tr>
              </thead>
              <tbody>
                {packs.map((item) => (
                  <tr
                    key={item.id}
                    data-testid={"career-pack-row-" + item.version}
                    data-pack-id={item.id}
                    data-gap-id={item.gap_analysis_id}
                  >
                    <td>{t("common.versionTag", { n: item.version })}</td>
                    <td>
                      <Badge tone={packTone(item.status)}>
                        {enumLabel("careerPackStatus", item.status)}
                      </Badge>
                    </td>
                    <td>{formatInstant(item.created_at)}</td>
                    <td>
                      <button
                        type="button"
                        className={
                          "btn btn-small" + (detail?.id === item.id ? " btn-primary" : "")
                        }
                        onClick={() => selectPack(item.id)}
                        disabled={loadingPackId === item.id}
                        data-pack-id={item.id}
                        data-testid={"career-pack-view-" + item.version}
                      >
                        {t("careerPack.viewVersion")}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>
        ) : (
          <Panel title={t("careerPack.listTitle", { count: 0 })} testId="career-pack-history-panel">
            <EmptyState>{t("careerPack.historyEmpty")}</EmptyState>
          </Panel>
        )
      ) : null}
      {!gapId && packs.length > 0 ? (
        <div className="row-actions">
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => onNavigate("gap")}
            data-testid="career-pack-goto-gap-button"
          >
            {t("careerPack.goGap")}
          </button>
        </div>
      ) : null}

      {detail ? (
        <Panel title={t("careerPack.detailTitle", { version: detail.version })} testId="career-pack-detail-panel">
          <div className="meta-row">
            <Badge tone={packTone(detail.status)}>
              {enumLabel("careerPackStatus", detail.status)}
            </Badge>
            <span>{t("careerPack.ruleVersionLabel", { value: detail.rule_version })}</span>
            <span>{t("careerPack.templateVersionLabel", { value: detail.template_version })}</span>
            <span>{t("careerPack.fingerprintLabel", { value: shortSha(detail.input_fingerprint) })}</span>
            <span>{t("careerPack.createdAtLabel", { value: formatInstant(detail.created_at) })}</span>
            {detail.confirmed_at ? (
              <span>
                {t("careerPack.confirmedAtLabel", { value: formatInstant(detail.confirmed_at) })}
              </span>
            ) : null}
          </div>
          <div className="meta-row" data-testid="career-pack-summary">
            <span>
              {t("careerPack.countsLabel", {
                sections: detail.summary.section_count,
                blocks: detail.summary.block_count,
              })}
            </span>
            <span>{t("careerPack.editedCountLabel", { count: detail.summary.edited_block_count })}</span>
            {enumOptions("gapKindUser").map((option) => (
              <Badge key={option.value} tone="info">
                {t("careerPack.itemKindCount", {
                  kind: option.label,
                  count: detail.summary.item_kind_counts?.[option.value] ?? 0,
                })}
              </Badge>
            ))}
          </div>

          {detail.freshness ? (
            detailFresh ? (
              <Notice tone="ok">{t("careerPack.freshnessOk")}</Notice>
            ) : (
              <Notice tone="warn">
                <div>{t("careerPack.staleTitle")}</div>
                <div className="meta-row">
                  <span>{t("careerPack.changedInputsTitle")}</span>
                  {detail.freshness.changed_inputs.map((code) => (
                    <Badge key={code} tone="danger">
                      {enumLabel("freshnessInput", code)}
                    </Badge>
                  ))}
                </div>
                {detail.status === "draft" ? <p>{t("careerPack.staleConfirmHint")}</p> : null}
                {detail.status === "confirmed" ? <p>{t("careerPack.staleExportHint")}</p> : null}
              </Notice>
            )
          ) : null}

          {detail.status === "draft" ? <Notice tone="info">{t("careerPack.draftHint")}</Notice> : null}
          {detail.status === "confirmed" ? (
            <Notice tone="info">{t("careerPack.confirmedHint")}</Notice>
          ) : null}
          {detail.status === "superseded" ? (
            <Notice tone="warn">{t("careerPack.historyReadonly")}</Notice>
          ) : null}

          {detail.status === "draft" ? (
            <div className="row-actions">
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => void saveEdits()}
                disabled={busy !== "" || !hasUnsaved}
                data-testid="career-pack-save-button"
              >
                {busy === "save" ? t("careerPack.saving") : t("careerPack.saveButton")}
              </button>
              <button
                type="button"
                className="btn"
                onClick={discardEdits}
                disabled={busy !== "" || !hasUnsaved}
                data-testid="career-pack-discard-button"
              >
                {t("careerPack.discardEdits")}
              </button>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => void confirmPack()}
                disabled={busy !== "" || hasUnsaved || !detailFresh}
                data-testid="career-pack-confirm-button"
              >
                {busy === "confirm" ? t("careerPack.confirming") : t("careerPack.confirmButton")}
              </button>
              {hasUnsaved ? <span className="muted">{t("careerPack.unsavedBeforeConfirm")}</span> : null}
            </div>
          ) : null}

          {detail.sections.map((section, sectionIndex) => (
            <div
              key={section.code}
              className="sub-panel"
              data-testid={"career-pack-section-" + section.code}
            >
              <h3>
                {t("careerPack.sectionTitle", {
                  index: sectionIndex + 1,
                  title: section.title,
                })}
              </h3>
              <div className="list-stack">
                {section.blocks.map((block) => (
                  <BlockCard
                    key={block.block_id}
                    block={block}
                    editable={detail.status === "draft"}
                    value={draftEdits[block.block_id] ?? block.content}
                    dirty={
                      draftEdits[block.block_id] !== undefined &&
                      draftEdits[block.block_id] !== block.content
                    }
                    onChange={(next) =>
                      setDraftEdits((current) => ({ ...current, [block.block_id]: next }))
                    }
                  />
                ))}
              </div>
            </div>
          ))}

          {detail.status === "confirmed" ? (
            <InterviewPracticePanel
              packId={detail.id}
              packStatus={detail.status}
              packFresh={detailFresh}
              sections={detail.sections}
            />
          ) : null}

          {detail.status === "confirmed" && detailFresh ? (
            <div className="sub-panel" data-testid="career-pack-make-resume-panel">
              <h3>{t("careerPack.makeResumeTitle")}</h3>
              <p className="muted">{t("careerPack.makeResumeDescription")}</p>
              <div className="row-actions">
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => {
                    onSelect({ resumePackId: detail.id });
                    onNavigate("resume");
                  }}
                  data-testid="career-pack-make-resume-button"
                >
                  {t("careerPack.makeResumeButton")}
                </button>
              </div>
            </div>
          ) : null}

          {detail.status === "confirmed" && detailFresh ? (
            <div className="sub-panel" data-testid="career-pack-export-panel">
              <h3>{t("careerPack.exportTitle")}</h3>
              <p className="muted">{t("careerPack.exportDescription")}</p>
              <div className="form-grid form-grid-2">
                <label className="field">
                  <span className="field-label">{t("careerPack.exportModeLabel")}</span>
                  <select
                    value={exportMode}
                    onChange={(event) =>
                      setExportMode(event.target.value === "internal" ? "internal" : "external")
                    }
                    data-testid="career-pack-export-mode"
                  >
                    <option value="external">{t("careerPack.exportModeExternal")}</option>
                    <option value="internal">{t("careerPack.exportModeInternal")}</option>
                  </select>
                </label>
                <label className="field">
                  <span className="field-label">{t("careerPack.includeEvidenceNotes")}</span>
                  <input
                    type="checkbox"
                    checked={includeEvidenceNotes}
                    onChange={(event) => setIncludeEvidenceNotes(event.target.checked)}
                    data-testid="career-pack-export-notes"
                  />
                </label>
              </div>
              <div className="row-actions">
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => void exportMarkdown()}
                  disabled={busy !== ""}
                  data-testid="career-pack-export-button"
                >
                  {busy === "export" ? t("careerPack.exporting") : t("careerPack.exportButton")}
                </button>
              </div>
              {exported ? (
                <div className="sub-panel" data-testid="career-pack-export-result">
                  <p>{t("careerPack.exportSuccess", { filename: exported.filename })}</p>
                  <h4>{t("careerPack.exportPreviewTitle")}</h4>
                  <pre className="code-block" data-testid="career-pack-export-preview">
                    {exported.markdown}
                  </pre>
                </div>
              ) : null}
            </div>
          ) : null}
        </Panel>
      ) : null}
    </div>
  );
}