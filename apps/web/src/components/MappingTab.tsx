"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiError,
  p3Api,
  jdApi,
  type JdAnalysisDetail,
  type MappingRow,
  type MappingSet,
  type SkillSummary,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Notice, Panel } from "@/components/ui";
import { enumLabel, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";
import type { WorkbenchTabProps } from "@/lib/workbench";

function reviewErrorHint(code: string): string | null {
  if (code === "mapping_review_incomplete") return "mapping.incompleteHint";
  if (code === "catalog_snapshot_stale" || code === "catalog_integrity_anomaly") {
    return "mapping.staleHint";
  }
  if (code === "invalid_state_transition") return "mapping.readonlyHint";
  return null;
}

export default function MappingTab({ selection, onSelect, onNavigate }: WorkbenchTabProps) {
  const [analysis, setAnalysis] = useState<JdAnalysisDetail | null>(null);
  const [jobTitle, setJobTitle] = useState<string | null>(null);
  const [contextLoading, setContextLoading] = useState(false);

  const [sets, setSets] = useState<MappingSet[]>([]);
  const [activeSet, setActiveSet] = useState<MappingSet | null>(null);
  const [loadingSetId, setLoadingSetId] = useState("");

  const [catalogSkills, setCatalogSkills] = useState<SkillSummary[]>([]);
  const [skillQuery, setSkillQuery] = useState("");
  const [catalogBusy, setCatalogBusy] = useState(false);
  const [rowPick, setRowPick] = useState<Record<string, string>>({});
  const [rowNote, setRowNote] = useState<Record<string, string>>({});

  const [generating, setGenerating] = useState(false);
  const [reviewingRowId, setReviewingRowId] = useState("");
  const [confirming, setConfirming] = useState(false);
  // Synchronous in-flight guard against rapid double clicks firing duplicate writes.
  const actionLock = useRef(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadSetDetail = useCallback(async (setId: string) => {
    setLoadingSetId(setId);
    try {
      const detail = await p3Api.getMappingSet(setId);
      setActiveSet(detail);
      setRowPick({});
      setRowNote({});
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setLoadingSetId("");
    }
  }, []);

  const loadCatalog = useCallback(async (query: string) => {
    setCatalogBusy(true);
    try {
      const result = await p3Api.listSkills({
        query: query.trim() || undefined,
        status: "active",
      });
      setCatalogSkills(result.items);
    } catch (err) {
      setError(formatApiError(err));
      setHint(t("mapping.skillsLoadFailed"));
    } finally {
      setCatalogBusy(false);
    }
  }, []);

  const loadSets = useCallback(
    async (analysisId: string, preferredSetId: string | null) => {
      try {
        const result = await p3Api.listMappingSets(analysisId);
        setSets(result.items);
        if (result.items.length === 0) {
          setActiveSet(null);
          return;
        }
        const preferred = preferredSetId
          ? result.items.find((item) => item.id === preferredSetId)
          : undefined;
        const target =
          preferred ??
          result.items.reduce((best, item) => (item.version > best.version ? item : best));
        await loadSetDetail(target.id);
      } catch (err) {
        setError(formatApiError(err));
      }
    },
    [loadSetDetail],
  );

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadCatalog("");
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadCatalog]);

  useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(() => {
      async function run() {
        setError(null);
        setHint(null);
        const analysisId = selection.analysisId;
        if (!analysisId) {
          setAnalysis(null);
          setJobTitle(null);
          setSets([]);
          setActiveSet(null);
          return;
        }
        setContextLoading(true);
        try {
          const detail = await jdApi.getAnalysis(analysisId);
          if (cancelled) return;
          setAnalysis(detail);
          if (detail.job_id) {
            try {
              const job = await jdApi.getJob(detail.job_id);
              if (!cancelled) setJobTitle(job.title);
            } catch {
              if (!cancelled) setJobTitle(null);
            }
          } else {
            setJobTitle(null);
          }
          await loadSets(analysisId, selection.mappingSetId);
        } catch (err) {
          if (!cancelled) setError(formatApiError(err));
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
  }, [selection.analysisId, selection.mappingSetId, loadSets]);

  async function generateMapping() {
    if (!analysis || actionLock.current) return;
    actionLock.current = true;
    setError(null);
    setHint(null);
    setNotice(null);
    setGenerating(true);
    try {
      const created = await p3Api.generateMapping(analysis.id, {});
      setNotice(t("mapping.generated", { version: created.version }));
      onSelect({ mappingSetId: created.id, gapAnalysisId: null });
      await loadSets(analysis.id, created.id);
    } catch (err) {
      if (err instanceof ApiError) {
        const key = reviewErrorHint(err.code);
        if (key) {
          if (key === "mapping.incompleteHint") setHint(t("mapping.incompleteHint"));
          else if (key === "mapping.staleHint") setHint(t("mapping.staleHint"));
          else setHint(t("mapping.readonlyHint"));
        }
      }
      setError(formatApiError(err));
    } finally {
      setGenerating(false);
      actionLock.current = false;
    }
  }

  function selectSet(setId: string) {
    setError(null);
    setHint(null);
    onSelect({ mappingSetId: setId, gapAnalysisId: null });
    void loadSetDetail(setId);
  }

  async function reviewRow(row: MappingRow, body: Record<string, unknown>) {
    if (!activeSet || actionLock.current) return;
    actionLock.current = true;
    setError(null);
    setHint(null);
    setNotice(null);
    setReviewingRowId(row.id);
    try {
      const payload: Record<string, unknown> = {
        ...body,
        expected_updated_at: activeSet.updated_at,
      };
      const note = (rowNote[row.id] ?? "").trim();
      if (note) payload.note = note;
      await p3Api.reviewMappingRow(activeSet.id, row.id, payload);
      setNotice(t("mapping.reviewed"));
      const detail = await p3Api.getMappingSet(activeSet.id);
      setActiveSet(detail);
      setRowPick((current) => {
        const next = { ...current };
        delete next[row.id];
        return next;
      });
      if (analysis) {
        const result = await p3Api.listMappingSets(analysis.id);
        setSets(result.items);
      }
    } catch (err) {
      if (err instanceof ApiError) {
        const key = reviewErrorHint(err.code);
        if (key === "mapping.incompleteHint") setHint(t("mapping.incompleteHint"));
        else if (key === "mapping.staleHint") setHint(t("mapping.staleHint"));
        else if (key === "mapping.readonlyHint") setHint(t("mapping.readonlyHint"));
      }
      setError(formatApiError(err));
    } finally {
      setReviewingRowId("");
      actionLock.current = false;
    }
  }

  async function confirmSet() {
    if (!activeSet || actionLock.current) return;
    actionLock.current = true;
    setError(null);
    setHint(null);
    setNotice(null);
    setConfirming(true);
    try {
      const confirmed = await p3Api.confirmMappingSet(activeSet.id);
      setNotice(t("mapping.confirmed", { version: confirmed.version }));
      onSelect({ mappingSetId: confirmed.id, gapAnalysisId: null });
      const detail = await p3Api.getMappingSet(confirmed.id);
      setActiveSet(detail);
      if (analysis) {
        const result = await p3Api.listMappingSets(analysis.id);
        setSets(result.items);
      }
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.code === "mapping_review_incomplete") setHint(t("mapping.incompleteHint"));
        else if (err.code === "catalog_snapshot_stale" || err.code === "catalog_integrity_anomaly") {
          setHint(t("mapping.staleHint"));
        } else if (err.code === "invalid_state_transition") {
          setHint(t("mapping.readonlyHint"));
        }
      }
      setError(formatApiError(err));
    } finally {
      setConfirming(false);
      actionLock.current = false;
    }
  }

  function goGap() {
    if (!activeSet || activeSet.status !== "active") {
      setError(t("mapping.needActiveMapping"));
      return;
    }
    onSelect({ mappingSetId: activeSet.id, gapAnalysisId: null });
    onNavigate("gap");
  }

  const confirmed = analysis?.status === "confirmed";
  const draftSet = activeSet ? activeSet.status === "draft" : false;

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {hint ? <Notice tone="warn">{hint}</Notice> : null}
      {notice ? <Notice tone="ok">{notice}</Notice> : null}

      <Panel
        title={t("mapping.contextTitle")}
        description={t("mapping.description")}
        testId="mapping-context-panel"
      >
        {contextLoading ? (
          <p className="muted">{t("common.loading")}</p>
        ) : !analysis ? (
          <>
            <EmptyState>{t("mapping.noAnalysis")}</EmptyState>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => onNavigate("job")}
              data-testid="mapping-go-job-button"
            >
              {t("mapping.goJob")}
            </button>
          </>
        ) : (
          <>
            <div className="meta-row">
              <Badge tone={confirmed ? "ok" : "warn"}>
                {enumLabel("jdAnalysisStatus", analysis.status)}
              </Badge>
              <span>{t("mapping.analysisVersion", { version: analysis.version })}</span>
              <span>
                {t("mapping.analysisStatus", {
                  status: enumLabel("jdAnalysisStatus", analysis.status),
                })}
              </span>
              {jobTitle ? <span>{t("mapping.jobTitleLabel", { title: jobTitle })}</span> : null}
            </div>
            {!confirmed ? (
              <>
                <Notice tone="warn">
                  {t("mapping.analysisNotConfirmed", {
                    status: enumLabel("jdAnalysisStatus", analysis.status),
                  })}
                </Notice>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => onNavigate("job")}
                  data-testid="mapping-go-job-button"
                >
                  {t("mapping.goJob")}
                </button>
              </>
            ) : (
              <>
                <h3>{t("mapping.generateTitle")}</h3>
                <p className="muted">{t("mapping.generateHint")}</p>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => void generateMapping()}
                  disabled={generating}
                  data-testid="mapping-generate-button"
                >
                  {generating ? t("mapping.generating") : t("mapping.generateButton")}
                </button>
              </>
            )}
          </>
        )}
      </Panel>

      {analysis && confirmed ? (
        <>
          <Panel title={t("mapping.setsTitle", { count: sets.length })} testId="mapping-sets-panel">
            {sets.length === 0 ? (
              <EmptyState>{t("mapping.setsEmpty")}</EmptyState>
            ) : (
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
                  {sets.map((item) => (
                    <tr key={item.id} data-testid={"mapping-set-row-" + item.version}>
                      <td>{t("common.versionTag", { n: item.version })}</td>
                      <td>
                        <Badge
                          tone={
                            item.status === "active"
                              ? "ok"
                              : item.status === "draft"
                                ? "warn"
                                : "neutral"
                          }
                        >
                          {enumLabel("mappingSetStatus", item.status)}
                        </Badge>
                      </td>
                      <td>{formatInstant(item.updated_at)}</td>
                      <td>
                        <button
                          type="button"
                          className={"btn btn-small" + (activeSet?.id === item.id ? " btn-primary" : "")}
                          onClick={() => selectSet(item.id)}
                          disabled={loadingSetId === item.id}
                          data-testid={"mapping-set-view-" + item.version}
                        >
                          {t("mapping.viewSet")}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Panel>

          {activeSet ? (
            <Panel
              title={t("mapping.selectedSetTitle", { version: activeSet.version })}
              testId="mapping-set-detail-panel"
            >
              <div className="meta-row">
                <Badge
                  tone={
                    activeSet.status === "active"
                      ? "ok"
                      : activeSet.status === "draft"
                        ? "warn"
                        : "neutral"
                  }
                >
                  {enumLabel("mappingSetStatus", activeSet.status)}
                </Badge>
                <span>{formatInstant(activeSet.updated_at)}</span>
              </div>
              {activeSet.status === "active" ? (
                <Notice tone="info">{t("mapping.readonlyActive")}</Notice>
              ) : null}
              {activeSet.status === "superseded" ? (
                <Notice tone="info">{t("mapping.readonlySuperseded")}</Notice>
              ) : null}
              {activeSet.status === "draft" ? (
                <Notice tone="info">{t("mapping.draftHint")}</Notice>
              ) : null}

              <h3>{t("mapping.summaryTitle")}</h3>
              <div className="sub-panel">
                <h4>
                  {t("mapping.requirementStatsTitle", {
                    count:
                      (activeSet.summary?.matched_count ?? 0) +
                      (activeSet.summary?.unresolved_count ?? 0),
                  })}
                </h4>
                <div className="meta-row">
                  <Badge tone="ok">
                    {t("mapping.statMatched", { count: activeSet.summary?.matched_count ?? 0 })}
                  </Badge>
                  <Badge tone="warn">
                    {t("mapping.statUnresolved", {
                      count: activeSet.summary?.unresolved_count ?? 0,
                    })}
                  </Badge>
                  <span>
                    {t("mapping.statAmbiguous", { count: activeSet.summary?.ambiguous_count ?? 0 })}
                  </span>
                  <span>{t("mapping.statUnmapped", { count: activeSet.summary?.unmapped_count ?? 0 })}</span>
                  <span>
                    {t("mapping.statNeedsReviewReqs", {
                      count: activeSet.summary?.needs_review_requirement_count ?? 0,
                    })}
                  </span>
                </div>
              </div>
              <div className="sub-panel">
                <h4>{t("mapping.rowStatsTitle", { count: activeSet.rows?.length ?? 0 })}</h4>
                <div className="meta-row">
                  <span>
                    {t("mapping.statMappedEffective", {
                      count: activeSet.summary?.row_counts?.mapped_effective ?? 0,
                    })}
                  </span>
                  <span>
                    {t("mapping.statMappedRejected", {
                      count: activeSet.summary?.row_counts?.mapped_rejected ?? 0,
                    })}
                  </span>
                  <span>
                    {t("mapping.statAmbiguousRows", {
                      count: activeSet.summary?.row_counts?.ambiguous_rows ?? 0,
                    })}
                  </span>
                  <span>
                    {t("mapping.statRejectedRows", {
                      count: activeSet.summary?.row_counts?.rejected_rows ?? 0,
                    })}
                  </span>
                  <span>
                    {t("mapping.statUnmappedRows", {
                      count: activeSet.summary?.row_counts?.unmapped_rows ?? 0,
                    })}
                  </span>
                  <Badge tone="warn">
                    {t("mapping.statNeedsReview", {
                      count: activeSet.summary?.row_counts?.needs_review_rows ?? 0,
                    })}
                  </Badge>
                </div>
              </div>

              <h3>{t("mapping.rowsTitle", { count: activeSet.rows?.length ?? 0 })}</h3>
              {!activeSet.rows || activeSet.rows.length === 0 ? (
                <EmptyState>{t("mapping.rowsEmpty")}</EmptyState>
              ) : (
                <div className="list-stack">
                  {activeSet.rows.map((row) => (
                    <div
                      key={row.id}
                      className="sub-panel"
                      data-testid={"mapping-row-" + row.requirement_id}
                      data-review-status={row.review_status}
                    >
                      <div className="meta-row">
                        <strong>{row.requirement_name}</strong>
                        <Badge
                          tone={
                            row.mapping_status === "mapped"
                              ? "ok"
                              : row.mapping_status === "ambiguous"
                                ? "warn"
                                : "neutral"
                          }
                        >
                          {enumLabel("mappingStatus", row.mapping_status)}
                        </Badge>
                        <Badge tone={row.review_status === "needs_review" ? "warn" : "neutral"}>
                          {enumLabel("mappingReviewStatus", row.review_status)}
                        </Badge>
                      </div>
                      <div className="meta-row">
                        <span>{t("mapping.colSkill")}</span>
                        <strong>
                          {row.skill_id
                            ? (catalogSkills.find((skill) => skill.id === row.skill_id)?.name ??
                              row.skill_key ??
                              t("mapping.skillNone"))
                            : t("mapping.skillNone")}
                        </strong>
                        <span>
                          {t("mapping.confidenceValue", {
                            value: enumLabel("mappingConfidence", row.confidence),
                          })}
                        </span>
                        <span>
                          {t("mapping.basisValue", {
                            value: enumLabel("mappingMatchMethod", row.match_method),
                          })}
                        </span>
                      </div>
                      <div className="meta-row">
                        <span>{t("mapping.candidateCount", { count: row.candidates?.length ?? 0 })}</span>
                      </div>
                      {row.candidates && row.candidates.length > 0 ? (
                        <div className="meta-row">
                          <span>{t("mapping.candidatesTitle")}</span>
                          {row.candidates.map((candidate) => (
                            <button
                              key={candidate.skill_id}
                              type="button"
                              className={"btn btn-small" + (row.skill_id === candidate.skill_id ? " btn-primary" : "")}
                              onClick={() =>
                                void reviewRow(row, {
                                  action: "select",
                                  skill_ids: [candidate.skill_id],
                                })
                              }
                              disabled={!draftSet || reviewingRowId === row.id}
                              data-testid={"mapping-candidate-" + candidate.skill_id}
                            >
                              {candidate.name}
                            </button>
                          ))}
                        </div>
                      ) : (
                        <p className="muted">{t("mapping.candidatesEmpty")}</p>
                      )}
                      {draftSet ? (
                        <div className="sub-panel">
                          <div className="form-grid form-grid-2">
                            <Field label={t("mapping.reviewNoteLabel")}>
                              <input
                                value={rowNote[row.id] ?? ""}
                                onChange={(event) =>
                                  setRowNote((current) => ({
                                    ...current,
                                    [row.id]: event.target.value,
                                  }))
                                }
                                placeholder={t("mapping.reviewNotePlaceholder")}
                                data-testid={"mapping-row-note-" + row.requirement_name}
                              />
                            </Field>
                            <Field label={t("mapping.selectSkillTitle")}>
                              <select
                                value={rowPick[row.id] ?? ""}
                                onChange={(event) =>
                                  setRowPick((current) => ({
                                    ...current,
                                    [row.id]: event.target.value,
                                  }))
                                }
                                data-testid={"mapping-row-skill-select-" + row.requirement_name}
                              >
                                <option value="">{t("mapping.skillSelectPlaceholder")}</option>
                                {catalogSkills
                                  .filter((skill) =>
                                    skillQuery.trim()
                                      ? skill.name.includes(skillQuery.trim()) ||
                                        skill.skill_key.includes(skillQuery.trim())
                                      : true,
                                  )
                                  .map((skill) => (
                                    <option key={skill.id} value={skill.id}>
                                      {skill.name}
                                    </option>
                                  ))}
                              </select>
                            </Field>
                          </div>
                          <div className="row-actions">
                            {row.review_status === "needs_review" ? (
                              <>
                                <button
                                  type="button"
                                  className="btn btn-small btn-primary"
                                  onClick={() => void reviewRow(row, { action: "approve" })}
                                  disabled={reviewingRowId === row.id}
                                  data-testid={"mapping-approve-" + row.id}
                                >
                                  {t("mapping.approve")}
                                </button>
                                <button
                                  type="button"
                                  className="btn btn-small"
                                  onClick={() => void reviewRow(row, { action: "reject" })}
                                  disabled={reviewingRowId === row.id}
                                  data-testid={"mapping-reject-" + row.id}
                                >
                                  {t("mapping.reject")}
                                </button>
                              </>
                            ) : null}
                            <button
                              type="button"
                              className="btn btn-small"
                              onClick={() => {
                                const chosen = rowPick[row.id];
                                if (!chosen) {
                                  setError(t("mapping.skillRequired"));
                                  return;
                                }
                                void reviewRow(row, { action: "select", skill_ids: [chosen] });
                              }}
                              disabled={reviewingRowId === row.id}
                              data-testid={"mapping-select-submit-" + row.requirement_name}
                            >
                              {t("mapping.selectButton")}
                            </button>
                          </div>
                        </div>
                      ) : null}
                    </div>
                  ))}
                </div>
              )}

              <div className="row-actions">
                <Field label={t("mapping.skillSearchLabel")}>
                  <input
                    value={skillQuery}
                    onChange={(event) => setSkillQuery(event.target.value)}
                    placeholder={t("mapping.skillSearchPlaceholder")}
                    data-testid="mapping-skill-search-input"
                  />
                </Field>
                <button
                  type="button"
                  className="btn"
                  onClick={() => void loadCatalog(skillQuery)}
                  disabled={catalogBusy}
                  data-testid="mapping-skill-search-button"
                >
                  {catalogBusy ? t("common.loading") : t("mapping.skillSearchButton")}
                </button>
              </div>

              {activeSet.status === "draft" ? (
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => void confirmSet()}
                  disabled={confirming}
                  data-testid="mapping-confirm-button"
                >
                  {confirming ? t("mapping.confirming") : t("mapping.confirmButton")}
                </button>
              ) : null}
              {activeSet.status === "active" ? (
                <>
                  <p className="muted">{t("mapping.goGapHint")}</p>
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={goGap}
                    data-testid="mapping-go-gap-button"
                  >
                    {t("mapping.goGap")}
                  </button>
                </>
              ) : null}
            </Panel>
          ) : null}
        </>
      ) : null}
    </div>
  );
}