"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiError,
  p3Api,
  jdApi,
  shortSha,
  type GapAnalysisDetailResponse,
  type GapAnalysisSummary,
  type GapItem,
  type GapSnapshotRequirement,
  type GapSnapshotResponse,
  type GapSnapshotSkill,
  type JdAnalysisDetail,
  type ProfileRevisionDetail,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Notice, Panel } from "@/components/ui";
import { enumLabel, enumOptions, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";
import type { WorkbenchTabProps } from "@/lib/workbench";


function GapItemCard({
  item,
  requirement,
  skillName,
}: {
  item: GapItem;
  requirement: GapSnapshotRequirement | undefined;
  skillName: string | undefined;
}) {
  const theory = item.level_evaluation?.theory;
  const practice = item.level_evaluation?.practice;
  const evidence = item.evidence_summary;

  return (
    <div className="sub-panel" data-testid={"gap-item-" + item.item_kind} data-item-kind={item.item_kind}>
      <div className="meta-row">
        <strong>{requirement ? requirement.name : shortSha(item.requirement_id)}</strong>
        <Badge tone="neutral">{enumLabel("gapKindUser", item.item_kind)}</Badge>
        <Badge tone="info">{enumLabel("requirementType", item.requirement_type)}</Badge>
        <Badge tone="neutral">{enumLabel("requirementImportance", item.importance)}</Badge>
      </div>
      <div className="meta-row">
        <span>
          {t("gap.itemTargetSkill", {
            skill: item.target_skill_id && skillName ? skillName : t("gap.unmappedSkill"),
          })}
        </span>
      </div>
      {theory ? (
        <div className="meta-row">
          <span>
            {t("gap.itemTheory", {
              current:
                theory.known_level === null ? t("gap.levelUnknown") : theory.known_level,
              required: theory.required_level,
              status: enumLabel("levelStatus", theory.status),
            })}
          </span>
          {theory.level_source ? (
            <span>{enumLabel("levelSource", theory.level_source)}</span>
          ) : null}
        </div>
      ) : null}
      {practice ? (
        <div className="meta-row">
          <span>
            {t("gap.itemPractice", {
              current:
                practice.known_level === null ? t("gap.levelUnknown") : practice.known_level,
              required: practice.required_level,
              status: enumLabel("levelStatus", practice.status),
            })}
          </span>
          {practice.level_source ? (
            <span>{enumLabel("levelSource", practice.level_source)}</span>
          ) : null}
        </div>
      ) : null}
      {evidence ? (
        <div className="sub-panel">
          <div className="meta-row">
            <strong>{t("gap.evidenceTitle")}</strong>
            <span>
              {t("gap.evidenceSupporting", {
                supporting: evidence.supporting_count,
                total: evidence.total_evidence_count,
              })}
            </span>
            <span>
              {t("gap.evidenceSufficient", {
                value: evidence.sufficient ? t("gap.yes") : t("gap.no"),
              })}
            </span>
          </div>
          {!evidence.evidence_items || evidence.evidence_items.length === 0 ? (
            <p className="muted">{t("gap.evidenceEmpty")}</p>
          ) : (
            evidence.evidence_items.map((ev) => (
              <div key={ev.career_skill_evidence_id} className="meta-row">
                <span>
                  {t("gap.evidenceLine", {
                    kind: enumLabel("evidenceKind", ev.evidence_kind),
                    role: enumLabel("supportRole", ev.support_role),
                    support: ev.counts_as_capability_support ? t("gap.yes") : t("gap.no"),
                  })}
                </span>
                {ev.referenced_fact_validity ? (
                  <span>
                    {t("gap.evidenceAxisValidity", {
                      value: enumLabel("referencedFactValidity", ev.referenced_fact_validity),
                    })}
                  </span>
                ) : null}
                <span>
                  {t("gap.evidenceAxisAttribution", {
                    value: ev.user_attribution_qualified
                      ? t("gap.attributionQualified")
                      : t("gap.attributionNotQualified"),
                  })}
                </span>
                <span>
                  {ev.support_limit_reason
                    ? t("gap.evidenceLimitReason", {
                        reason: enumLabel("supportLimitReason", ev.support_limit_reason),
                      })
                    : t("gap.evidenceNoLimit")}
                </span>
              </div>
            ))
          )}
        </div>
      ) : null}
      {item.detail ? (
        <details className="sub-panel">
          <summary>{t("gap.itemJson")}</summary>
          <pre className="code-block">{JSON.stringify(item.detail, null, 2)}</pre>
        </details>
      ) : null}
    </div>
  );
}

export default function GapTab({ selection, onSelect, onNavigate }: WorkbenchTabProps) {
  const [profileRevision, setProfileRevision] = useState<ProfileRevisionDetail | null>(null);
  const [analysis, setAnalysis] = useState<JdAnalysisDetail | null>(null);
  const [jobTitle, setJobTitle] = useState<string | null>(null);
  const [contextLoading, setContextLoading] = useState(false);

  const [gaps, setGaps] = useState<GapAnalysisSummary[]>([]);
  const [detail, setDetail] = useState<GapAnalysisDetailResponse | null>(null);
  const [snapshot, setSnapshot] = useState<GapSnapshotResponse | null>(null);
  const [loadingGapId, setLoadingGapId] = useState("");

  const [generating, setGenerating] = useState(false);
  const [confirming, setConfirming] = useState(false);
  // Synchronous in-flight guard against rapid double clicks firing duplicate writes.
  const actionLock = useRef(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const applyGapErrorHint = useCallback((err: unknown) => {
    if (!(err instanceof ApiError)) return;
    if (err.code === "mapping_not_ready") setHint(t("gap.mappingNotReadyHint"));
    else if (err.code === "analysis_input_stale") setHint(t("gap.freshnessStale"));
    else if (err.code === "analysis_input_not_confirmed") setHint(t("gap.freshnessStale"));
  }, []);

  const loadDetail = useCallback(async (gapId: string) => {
    setLoadingGapId(gapId);
    try {
      const [detailResult, snapshotResult] = await Promise.all([
        p3Api.getGapAnalysis(gapId, true),
        p3Api.getGapSnapshot(gapId),
      ]);
      setDetail(detailResult);
      setSnapshot(snapshotResult);
    } catch (err) {
      applyGapErrorHint(err);
      setError(formatApiError(err));
    } finally {
      setLoadingGapId("");
    }
  }, [applyGapErrorHint]);

  const loadGapList = useCallback(
    async (revisionId: string, analysisId: string, preferredGapId: string | null) => {
      try {
        const result = await p3Api.listGapAnalyses({
          revisionId,
          jdAnalysisId: analysisId,
        });
        setGaps(result.items);
        if (result.items.length === 0) {
          setDetail(null);
          setSnapshot(null);
          return;
        }
        const preferred = preferredGapId
          ? result.items.find((item) => item.id === preferredGapId)
          : undefined;
        const target =
          preferred ??
          result.items.reduce((best, item) => (item.version > best.version ? item : best));
        await loadDetail(target.id);
      } catch (err) {
        applyGapErrorHint(err);
        setError(formatApiError(err));
      }
    },
    [applyGapErrorHint, loadDetail],
  );

  useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(() => {
      async function run() {
        setError(null);
        setHint(null);
        const revisionId = selection.profileRevisionId;
        const analysisId = selection.analysisId;
        if (!revisionId && !analysisId) {
          setProfileRevision(null);
          setAnalysis(null);
          setJobTitle(null);
          setGaps([]);
          setDetail(null);
          setSnapshot(null);
          return;
        }
        setContextLoading(true);
        try {
          if (revisionId) {
            const rev = await p3Api.getRevision(revisionId);
            if (!cancelled) setProfileRevision(rev);
          } else {
            setProfileRevision(null);
          }
          if (analysisId) {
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
          } else {
            setAnalysis(null);
            setJobTitle(null);
          }
          if (revisionId && analysisId) {
            await loadGapList(revisionId, analysisId, selection.gapAnalysisId);
          } else {
            setGaps([]);
            setDetail(null);
            setSnapshot(null);
          }
        } catch (err) {
          if (!cancelled) {
            applyGapErrorHint(err);
            setError(formatApiError(err));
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
    selection.profileRevisionId,
    selection.analysisId,
    selection.gapAnalysisId,
    loadGapList,
    applyGapErrorHint,
  ]);

  const revisionConfirmed = profileRevision?.status === "confirmed";
  const analysisConfirmed = analysis?.status === "confirmed";
  const bothReady = Boolean(
    selection.profileRevisionId &&
      selection.analysisId &&
      revisionConfirmed &&
      analysisConfirmed,
  );

  async function generateGap() {
    const revisionId = selection.profileRevisionId;
    const analysisId = selection.analysisId;
    if (!revisionId || !analysisId || actionLock.current) return;
    actionLock.current = true;
    setError(null);
    setHint(null);
    setNotice(null);
    setGenerating(true);
    try {
      const created = await p3Api.generateGapAnalysis({
        career_profile_revision_id: revisionId,
        jd_analysis_id: analysisId,
      });
      setNotice(t("gap.generated", { version: created.version }));
      onSelect({ gapAnalysisId: created.id });
      await loadGapList(revisionId, analysisId, created.id);
    } catch (err) {
      applyGapErrorHint(err);
      setError(formatApiError(err));
    } finally {
      setGenerating(false);
      actionLock.current = false;
    }
  }

  function selectGap(gapId: string) {
    setError(null);
    setHint(null);
    onSelect({ gapAnalysisId: gapId });
    void loadDetail(gapId);
  }

  async function confirmGap() {
    if (!detail || actionLock.current) return;
    actionLock.current = true;
    setError(null);
    setHint(null);
    setNotice(null);
    setConfirming(true);
    try {
      const confirmed = await p3Api.confirmGapAnalysis(detail.analysis.id);
      setNotice(t("gap.confirmSuccess", { version: confirmed.version }));
      const revisionId = selection.profileRevisionId;
      const analysisId = selection.analysisId;
      if (revisionId && analysisId) {
        const result = await p3Api.listGapAnalyses({
          revisionId,
          jdAnalysisId: analysisId,
        });
        setGaps(result.items);
      }
      const [detailResult, snapshotResult] = await Promise.all([
        p3Api.getGapAnalysis(confirmed.id, true),
        p3Api.getGapSnapshot(confirmed.id),
      ]);
      setDetail(detailResult);
      setSnapshot(snapshotResult);
    } catch (err) {
      applyGapErrorHint(err);
      setError(formatApiError(err));
    } finally {
      setConfirming(false);
      actionLock.current = false;
    }
  }

  const requirements = snapshot?.input_snapshot_json?.jd?.requirements ?? [];
  const reqById = new Map<string, GapSnapshotRequirement>(
    requirements.map((req): [string, GapSnapshotRequirement] => [req.id, req]),
  );
  const consumedSkills = snapshot?.input_snapshot_json?.mapping?.catalog_skills_consumed ?? [];
  const skillNameById = new Map<string, GapSnapshotSkill>(
    consumedSkills.map((skill): [string, GapSnapshotSkill] => [skill.id, skill]),
  );
  const stale = detail?.freshness ? !detail.freshness.matches_current_inputs : false;

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {hint ? <Notice tone="warn">{hint}</Notice> : null}
      {notice ? <Notice tone="ok">{notice}</Notice> : null}

      <Panel
        title={t("gap.contextTitle")}
        description={t("gap.viewDescription")}
        testId="gap-context-panel"
      >
        {contextLoading ? <p className="muted">{t("common.loading")}</p> : null}
        <div className="form-grid form-grid-2">
          <div className="sub-panel">
            <h4>{t("gap.selectedRevisionLabel", { value: selection.profileRevisionId ? shortSha(selection.profileRevisionId) : t("common.dash") })}</h4>
            {profileRevision ? (
              <div className="meta-row">
                <Badge tone={revisionConfirmed ? "ok" : "warn"}>
                  {enumLabel("profileRevisionStatus", profileRevision.status)}
                </Badge>
                <span>
                  {t("gap.profileRevisionValue", {
                    version: profileRevision.version,
                    status: enumLabel("profileRevisionStatus", profileRevision.status),
                  })}
                </span>
              </div>
            ) : (
              <p className="muted">{t("gap.missingRevision")}</p>
            )}
            {profileRevision && !revisionConfirmed ? (
              <Notice tone="warn">
                {t("gap.revisionNotConfirmed", {
                  status: enumLabel("profileRevisionStatus", profileRevision.status),
                })}
              </Notice>
            ) : null}
            <button
              type="button"
              className="btn"
              onClick={() => onNavigate("profile")}
              data-testid="gap-go-profile-button"
            >
              {t("gap.goProfile")}
            </button>
          </div>
          <div className="sub-panel">
            <div className="meta-row">
              {jobTitle ? <span>{t("gap.jobTitleValue", { title: jobTitle })}</span> : null}
            </div>
            {analysis ? (
              <div className="meta-row">
                <Badge tone={analysisConfirmed ? "ok" : "warn"}>
                  {enumLabel("jdAnalysisStatus", analysis.status)}
                </Badge>
                <span>
                  {t("gap.analysisValue", {
                    version: analysis.version,
                    status: enumLabel("jdAnalysisStatus", analysis.status),
                  })}
                </span>
              </div>
            ) : (
              <p className="muted">{t("gap.missingAnalysis")}</p>
            )}
            {analysis && !analysisConfirmed ? (
              <Notice tone="warn">
                {t("gap.analysisNotConfirmed", {
                  status: enumLabel("jdAnalysisStatus", analysis.status),
                })}
              </Notice>
            ) : null}
            <div className="row-actions">
              <button
                type="button"
                className="btn"
                onClick={() => onNavigate("job")}
                data-testid="gap-go-job-button"
              >
                {t("gap.goJob")}
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => onNavigate("mapping")}
                data-testid="gap-go-mapping-button"
              >
                {t("gap.goMapping")}
              </button>
            </div>
          </div>
        </div>
        <div className="row-actions">
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void generateGap()}
            disabled={generating || !bothReady}
            data-testid="gap-generate-button"
          >
            {generating ? t("gap.generating") : t("gap.generateButton")}
          </button>
          <button
            type="button"
            className="btn"
            onClick={() => {
              const revisionId = selection.profileRevisionId;
              const analysisId = selection.analysisId;
              if (revisionId && analysisId) {
                void loadGapList(revisionId, analysisId, selection.gapAnalysisId);
              }
            }}
            data-testid="gap-refresh-button"
          >
            {t("gap.refreshList")}
          </button>
        </div>
      </Panel>

      {gaps.length > 0 ? (
        <Panel title={t("gap.historyTitle", { count: gaps.length })} testId="gap-history-panel">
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
              {gaps.map((item) => (
                <tr key={item.id} data-testid={"gap-row-" + item.version}>
                  <td>{t("common.versionTag", { n: item.version })}</td>
                  <td>
                    <Badge
                      tone={
                        item.status === "confirmed"
                          ? "ok"
                          : item.status === "draft"
                            ? "warn"
                            : "neutral"
                      }
                    >
                      {enumLabel("gapAnalysisStatus", item.status)}
                    </Badge>
                  </td>
                  <td>{formatInstant(item.created_at)}</td>
                  <td>
                    <button
                      type="button"
                      className={"btn btn-small" + (detail?.analysis.id === item.id ? " btn-primary" : "")}
                      onClick={() => selectGap(item.id)}
                      disabled={loadingGapId === item.id}
                      data-testid={"gap-view-" + item.version}
                    >
                      {t("gap.viewAnalysis")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      ) : null}

      {detail ? (
        <Panel
          title={t("gap.detailTitle", { version: detail.analysis.version })}
          testId="gap-detail-panel"
        >
          <div className="meta-row">
            <Badge
              tone={
                detail.analysis.status === "confirmed"
                  ? "ok"
                  : detail.analysis.status === "draft"
                    ? "warn"
                    : "neutral"
              }
            >
              {enumLabel("gapAnalysisStatus", detail.analysis.status)}
            </Badge>
            <span>{t("gap.ruleVersionLabel", { value: detail.analysis.rule_version })}</span>
            <span>{t("gap.requirementCountLabel", { count: detail.analysis.requirement_count })}</span>
            <span>{formatInstant(detail.analysis.created_at)}</span>
            {detail.analysis.confirmed_at ? (
              <span>{formatInstant(detail.analysis.confirmed_at)}</span>
            ) : null}
          </div>

          {detail.freshness ? (
            stale ? (
              <Notice tone="warn">
                <div>{t("gap.freshnessStale")}</div>
                <div className="meta-row">
                  <span>{t("gap.freshnessChangedTitle")}</span>
                  {detail.freshness.changed_inputs.map((code) => (
                    <Badge key={code} tone="danger">
                      {enumLabel("freshnessInput", code)}
                    </Badge>
                  ))}
                </div>
                <p>{t("gap.freshnessStaleConfirmHint")}</p>
                <div className="row-actions">
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => void generateGap()}
                    disabled={generating || !bothReady}
                    data-testid="gap-regenerate-button"
                  >
                    {t("gap.freshnessRegenerate")}
                  </button>
                  <button type="button" className="btn" onClick={() => onNavigate("profile")}>
                    {t("gap.goProfile")}
                  </button>
                  <button type="button" className="btn" onClick={() => onNavigate("job")}>
                    {t("gap.goJob")}
                  </button>
                  <button type="button" className="btn" onClick={() => onNavigate("mapping")}>
                    {t("gap.goMapping")}
                  </button>
                </div>
              </Notice>
            ) : (
              <Notice tone="ok">{t("gap.freshnessOk")}</Notice>
            )
          ) : null}

          <h3>{t("gap.overviewTitle")}</h3>
          <div className="sub-panel" data-testid="gap-summary">
            <div className="meta-row">
              <span>{t("gap.statRequirementTotal", { count: detail.summary.requirement_count })}</span>
              <span>{t("gap.statMatched", { count: detail.summary.matched_requirement_count ?? 0 })}</span>
              <span>
                {t("gap.statUnresolved", { count: detail.summary.unresolved_requirement_count ?? 0 })}
              </span>
              <span>{t("gap.statItemTotal", { count: detail.summary.item_total ?? 0 })}</span>
              <span>{t("gap.statRecTotal", { count: detail.summary.recommendation_total ?? 0 })}</span>
            </div>
            <div className="meta-row">
              {enumOptions("gapKindUser").map((option) => (
                <Badge key={option.value} tone="info">
                  {t("gap.statKindCount", {
                    kind: option.label,
                    count: detail.summary.item_counts?.[option.value] ?? 0,
                  })}
                </Badge>
              ))}
            </div>
          </div>

          <h3>{t("gap.kindsTitle")}</h3>
          <div className="list-stack" data-testid="gap-groups">
            {enumOptions("gapKindUser").map((option) => {
              const groupItems = detail.items.filter((item) => item.item_kind === option.value);
              return (
                <div key={option.value} className="sub-panel" data-testid={"gap-group-" + option.value}>
                  <div className="meta-row">
                    <h4>{option.label}</h4>
                    <Badge tone="neutral">{t("gap.groupCount", { count: groupItems.length })}</Badge>
                  </div>
                  <p className="muted">{enumLabel("gapKindAction", option.value)}</p>
                  {groupItems.length === 0 ? (
                    <EmptyState>{t("gap.groupEmpty")}</EmptyState>
                  ) : (
                    groupItems.map((item) => (
                      <GapItemCard
                        key={item.id}
                        item={item}
                        requirement={reqById.get(item.requirement_id)}
                        skillName={item.target_skill_id ? skillNameById.get(item.target_skill_id)?.name : undefined}
                      />
                    ))
                  )}
                </div>
              );
            })}
          </div>

          <h3>{t("gap.actionTitle", { count: detail.recommendations.length })}</h3>
          {detail.recommendations.length === 0 ? (
            <EmptyState>{t("gap.recommendationsEmpty")}</EmptyState>
          ) : (
            <div className="list-stack">
              {detail.recommendations.map((rec) => (
                <div key={rec.id} className="sub-panel" data-testid={"gap-rec-" + rec.recommendation_kind}>
                  <div className="meta-row">
                    <strong>
                      {t("gap.actionRequirement", {
                        name: reqById.get(rec.requirement_id)?.name ?? shortSha(rec.requirement_id),
                      })}
                    </strong>
                    <Badge tone={rec.priority === "high" ? "danger" : "warn"}>
                      {t("gap.actionPriority", { priority: enumLabel("gapPriority", rec.priority) })}
                    </Badge>
                    <Badge tone="info">
                      {t("gap.actionKind", {
                        kind: enumLabel("recommendationKind", rec.recommendation_kind),
                      })}
                    </Badge>
                  </div>
                  <div className="meta-row">
                    <span>
                      {rec.target_skill_id && skillNameById.get(rec.target_skill_id)
                        ? skillNameById.get(rec.target_skill_id)?.name
                        : t("gap.unmappedSkill")}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}

          {detail.analysis.status === "draft" ? (
            <div className="row-actions">
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => void confirmGap()}
                disabled={confirming || stale}
                data-testid="gap-confirm-button"
              >
                {confirming ? t("gap.confirming") : t("gap.confirmButton")}
              </button>
              {stale ? <span className="muted">{t("gap.freshnessStaleConfirmHint")}</span> : null}
            </div>
          ) : null}
          {detail.analysis.status !== "draft" ? (
            <p className="muted">{t("gap.confirmRequired")}</p>
          ) : null}

          <div className="row-actions">
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => onNavigate("careerPack")}
              disabled={detail.analysis.status !== "confirmed" || stale}
              data-testid="gap-go-career-pack-button"
            >
              {t("gap.goCareerPack")}
            </button>
            {detail.analysis.status !== "confirmed" || stale ? (
              <span className="muted">{t("gap.goCareerPackHint")}</span>
            ) : null}
          </div>

          <details className="sub-panel">
            <summary>{t("gap.snapshotTitle")}</summary>
            {snapshot?.input_snapshot_json ? (
              <pre className="code-block">{JSON.stringify(snapshot.input_snapshot_json, null, 2)}</pre>
            ) : (
              <p className="muted">{t("gap.snapshotEmpty")}</p>
            )}
          </details>
        </Panel>
      ) : null}
    </div>
  );
}