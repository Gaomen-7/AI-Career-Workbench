"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiError,
  jdApi,
  shortSha,
  type JdAnalysisDetail,
  type JdAnalysisSummary,
  type JdAnalysisCreateInput,
  type JobRevisionDetail,
  type JobRevisionSummary,
  type JobSummary,
  type RequirementInput,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Notice, Panel } from "@/components/ui";
import { enumLabel, enumOptions, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";
import type { WorkbenchTabProps } from "@/lib/workbench";

interface EvidenceDraft {
  id: string;
  quote: string;
}

interface RequirementDraft {
  id: string;
  name: string;
  capabilityKey: string;
  category: string;
  reqType: string;
  typeSource: string;
  importance: string;
  sourceType: string;
  technologies: string;
  description: string;
  reasoningSummary: string;
  evidence: EvidenceDraft[];
}

function blankRequirement(id: string): RequirementDraft {
  return {
    id,
    name: "",
    capabilityKey: "",
    category: "other",
    reqType: "unspecified",
    typeSource: "explicit",
    importance: "unknown",
    sourceType: "explicit",
    technologies: "",
    description: "",
    reasoningSummary: "",
    evidence: [],
  };
}

function jdSegments(rawJd: string): string[] {
  return rawJd
    .split(/[\n。；;!?！？]/)
    .map((part) => part.trim())
    .filter((part) => part.length >= 2 && part.length <= 200);
}

function extractViolations(err: unknown): string[] {
  if (!(err instanceof ApiError)) return [];
  const raw = err.details.violations;
  if (!Array.isArray(raw)) return [];
  return raw.filter((item): item is string => typeof item === "string");
}

export default function JobTab({ selection, onSelect, onNavigate }: WorkbenchTabProps) {
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [selectedJobId, setSelectedJobId] = useState("");
  const [revisions, setRevisions] = useState<JobRevisionSummary[]>([]);
  const [latestRevision, setLatestRevision] = useState<JobRevisionDetail | null>(null);
  const [viewedRevision, setViewedRevision] = useState<JobRevisionDetail | null>(null);
  const [analyses, setAnalyses] = useState<JdAnalysisSummary[]>([]);
  const [selectedAnalysis, setSelectedAnalysis] = useState<JdAnalysisDetail | null>(null);
  const [segments, setSegments] = useState<string[]>([]);

  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [rawJd, setRawJd] = useState("");

  const [revTitle, setRevTitle] = useState("");
  const [revCompany, setRevCompany] = useState("");
  const [revRawJd, setRevRawJd] = useState("");

  const [rows, setRows] = useState<RequirementDraft[]>([]);
  const idCounter = useRef(1);
  const nextId = useCallback((prefix: string) => `${prefix}-${idCounter.current++}`, []);

  const [busy, setBusy] = useState(false);
  // Synchronous in-flight guard against rapid double clicks firing duplicate writes.
  const actionLock = useRef(false);
  const [revBusy, setRevBusy] = useState(false);
  const [analysisBusy, setAnalysisBusy] = useState(false);
  const [confirmingId, setConfirmingId] = useState("");
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [violations, setViolations] = useState<string[]>([]);

  const loadJobs = useCallback(async () => {
    setError(null);
    try {
      const result = await jdApi.listJobs();
      setJobs(result.items);
      setSelectedJobId((current) => {
        if (current && result.items.some((item) => item.id === current)) return current;
        if (selection.jobId && result.items.some((item) => item.id === selection.jobId)) {
          return selection.jobId;
        }
        return result.items[0]?.id ?? "";
      });
    } catch (err) {
      setError(formatApiError(err));
    }
  }, [selection.jobId]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadJobs();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadJobs]);

  const loadScope = useCallback(
    async (jobId: string) => {
      if (!jobId) {
        setRevisions([]);
        setLatestRevision(null);
        setViewedRevision(null);
        setAnalyses([]);
        setSegments([]);
        return;
      }
      setError(null);
      try {
        const revResult = await jdApi.listRevisions(jobId);
        setRevisions(revResult.items);
        if (revResult.items.length === 0) {
          setLatestRevision(null);
          setViewedRevision(null);
          setAnalyses([]);
          setSegments([]);
          return;
        }
        const latestSummary = revResult.items.reduce((best, item) =>
          item.version > best.version ? item : best,
        );
        const detail = await jdApi.getRevision(latestSummary.id);
        setLatestRevision(detail);
        setViewedRevision(detail);
        setSegments(jdSegments(detail.raw_jd));
        setRevRawJd(detail.raw_jd);
        setRevTitle("");
        setRevCompany("");
        const analysisResult = await jdApi.listAnalyses(latestSummary.id);
        setAnalyses(analysisResult.items);
      } catch (err) {
        setError(formatApiError(err));
      }
    },
    [],
  );

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSelectedAnalysis(null);
      setRows([blankRequirement(nextId("row"))]);
      setViolations([]);
      void loadScope(selectedJobId);
    }, 0);
    return () => window.clearTimeout(timer);
  }, [selectedJobId, loadScope, nextId]);

  const selectedJob = jobs.find((item) => item.id === selectedJobId) ?? null;

  function selectJob(jobId: string) {
    setSelectedJobId(jobId);
    setNotice(null);
    onSelect({ jobId, revisionId: null, analysisId: null, mappingSetId: null, gapAnalysisId: null });
  }

  async function createJob() {
    if (actionLock.current) return;
    setError(null);
    setNotice(null);
    if (!title.trim()) {
      setError(t("job.titleRequired"));
      return;
    }
    actionLock.current = true;
    setBusy(true);
    try {
      const body: { title: string; company?: string; source_url?: string; raw_jd?: string } = {
        title: title.trim(),
      };
      if (company.trim()) body.company = company.trim();
      if (sourceUrl.trim()) body.source_url = sourceUrl.trim();
      if (rawJd.trim()) body.raw_jd = rawJd;
      const created = await jdApi.createJob(body);
      setTitle("");
      setCompany("");
      setSourceUrl("");
      setRawJd("");
      setNotice(t("job.created", { title: created.title }));
      await loadJobs();
      setSelectedJobId(created.id);
      onSelect({
        jobId: created.id,
        revisionId: created.latest_revision?.id ?? null,
        analysisId: null,
        mappingSetId: null,
        gapAnalysisId: null,
      });
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
      actionLock.current = false;
    }
  }

  async function saveRevision() {
    if (actionLock.current) return;
    setError(null);
    setNotice(null);
    if (!selectedJobId) return;
    if (!revRawJd.trim()) {
      setError(t("job.rawJdRequired"));
      return;
    }
    actionLock.current = true;
    setRevBusy(true);
    try {
      const body: {
        raw_jd: string;
        metadata?: { title?: string; company?: string; source_url?: string };
      } = { raw_jd: revRawJd };
      const metadata: { title?: string; company?: string; source_url?: string } = {};
      if (revTitle.trim()) metadata.title = revTitle.trim();
      if (revCompany.trim()) metadata.company = revCompany.trim();
      if (Object.keys(metadata).length > 0) body.metadata = metadata;
      const created = await jdApi.createRevision(selectedJobId, body);
      setNotice(
        created.reused
          ? t("job.revisionReused", { version: created.version })
          : t("job.revisionSaved", { version: created.version }),
      );
      await loadScope(selectedJobId);
      await loadJobs();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setRevBusy(false);
      actionLock.current = false;
    }
  }

  async function viewRevision(revisionId: string) {
    setError(null);
    try {
      const detail = await jdApi.getRevision(revisionId);
      setViewedRevision(detail);
    } catch (err) {
      setError(formatApiError(err));
    }
  }

  function addRow() {
    setRows((current) => [...current, blankRequirement(nextId("row"))]);
  }

  function removeRow(rowId: string) {
    setRows((current) => current.filter((row) => row.id !== rowId));
  }

  function moveRow(rowId: string, direction: -1 | 1) {
    setRows((current) => {
      const index = current.findIndex((row) => row.id === rowId);
      const target = index + direction;
      if (index < 0 || target < 0 || target >= current.length) return current;
      const next = [...current];
      const [item] = next.splice(index, 1);
      next.splice(target, 0, item);
      return next;
    });
  }

  function updateRow(rowId: string, patch: Partial<RequirementDraft>) {
    setRows((current) =>
      current.map((row) => {
        if (row.id !== rowId) return row;
        const merged = { ...row, ...patch };
        if (patch.typeSource === "inferred") merged.reqType = "unspecified";
        return merged;
      }),
    );
  }

  function addEvidence(rowId: string) {
    setRows((current) =>
      current.map((row) =>
        row.id === rowId
          ? { ...row, evidence: [...row.evidence, { id: nextId("ev"), quote: "" }] }
          : row,
      ),
    );
  }

  function updateEvidence(rowId: string, evidenceId: string, quote: string) {
    setRows((current) =>
      current.map((row) =>
        row.id === rowId
          ? {
              ...row,
              evidence: row.evidence.map((ev) =>
                ev.id === evidenceId ? { ...ev, quote } : ev,
              ),
            }
          : row,
      ),
    );
  }

  function removeEvidence(rowId: string, evidenceId: string) {
    setRows((current) =>
      current.map((row) =>
        row.id === rowId
          ? { ...row, evidence: row.evidence.filter((ev) => ev.id !== evidenceId) }
          : row,
      ),
    );
  }

  async function submitAnalysis() {
    if (actionLock.current) return;
    setError(null);
    setNotice(null);
    setViolations([]);
    if (!latestRevision) {
      setError(t("job.analysisNeedRevision"));
      return;
    }
    if (rows.length === 0) {
      setError(t("job.requirementsRequired"));
      return;
    }
    if (rows.some((row) => !row.name.trim())) {
      setError(t("job.reqNameRequired"));
      return;
    }
    const requirements: RequirementInput[] = rows.map((row) => {
      const technologies = row.technologies
        .split(",")
        .map((item) => item.trim())
        .filter((item) => item.length > 0);
      const evidence = row.evidence
        .filter((ev) => ev.quote.trim().length > 0)
        .map((ev) => ({ segment_id: "manual", source_quote: ev.quote }));
      const item: RequirementInput = {
        name: row.name.trim(),
        category: row.category,
        description: row.description.trim(),
        technologies,
        requirement_type: row.reqType,
        requirement_type_source: row.typeSource,
        importance: row.importance,
        source_type: row.sourceType,
        evidence,
      };
      if (row.capabilityKey.trim()) item.capability_key = row.capabilityKey.trim();
      if (row.reasoningSummary.trim()) item.reasoning_summary = row.reasoningSummary.trim();
      return item;
    });
    const payload: JdAnalysisCreateInput = { requirements };
    actionLock.current = true;
    setAnalysisBusy(true);
    try {
      const created = await jdApi.createAnalysis(latestRevision.id, payload);
      setNotice(t("job.analysisSaved", { version: created.version }));
      setSelectedAnalysis(created);
      const result = await jdApi.listAnalyses(latestRevision.id);
      setAnalyses(result.items);
    } catch (err) {
      setViolations(extractViolations(err));
      setError(formatApiError(err));
    } finally {
      setAnalysisBusy(false);
      actionLock.current = false;
    }
  }

  async function viewAnalysis(analysisId: string) {
    setError(null);
    try {
      const detail = await jdApi.getAnalysis(analysisId);
      setSelectedAnalysis(detail);
    } catch (err) {
      setError(formatApiError(err));
    }
  }

  async function confirmAnalysis(analysisId: string) {
    if (actionLock.current) return;
    actionLock.current = true;
    setError(null);
    setNotice(null);
    setConfirmingId(analysisId);
    try {
      const confirmed = await jdApi.confirmAnalysis(analysisId);
      setNotice(t("job.analysisConfirmed", { version: confirmed.version }));
      setSelectedAnalysis(confirmed);
      if (latestRevision) {
        const result = await jdApi.listAnalyses(latestRevision.id);
        setAnalyses(result.items);
      }
      onSelect({
        analysisId: confirmed.id,
        mappingSetId: null,
        gapAnalysisId: null,
      });
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setConfirmingId("");
      actionLock.current = false;
    }
  }

  function goMapping(analysisId: string) {
    onSelect({ analysisId, mappingSetId: null, gapAnalysisId: null });
    onNavigate("mapping");
  }

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}
      {violations.length > 0 ? (
        <Notice tone="warn">
          <div>{t("job.violationsTitle", { count: violations.length })}</div>
          <div className="meta-row">
            {violations.map((code) => (
              <Badge key={code} tone="danger">
                {enumLabel("violationCode", code)}
              </Badge>
            ))}
          </div>
        </Notice>
      ) : null}

      <div className="tab-grid">
        <Panel title={t("job.createTitle")} description={t("job.createDescription")} testId="job-create-panel">
          <div className="form-grid">
            <Field label={t("job.titleLabel")}>
              <input
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder={t("job.titlePlaceholder")}
                maxLength={200}
                data-testid="job-title-input"
              />
            </Field>
            <Field label={t("job.companyLabel")}>
              <input
                value={company}
                onChange={(event) => setCompany(event.target.value)}
                placeholder={t("job.companyPlaceholder")}
                maxLength={200}
                data-testid="job-company-input"
              />
            </Field>
            <Field label={t("job.sourceUrlLabel")}>
              <input
                value={sourceUrl}
                onChange={(event) => setSourceUrl(event.target.value)}
                placeholder={t("job.sourceUrlPlaceholder")}
                data-testid="job-source-input"
              />
            </Field>
            <Field label={t("job.rawJdLabel")}>
              <textarea
                value={rawJd}
                onChange={(event) => setRawJd(event.target.value)}
                placeholder={t("job.rawJdPlaceholder")}
                rows={4}
                data-testid="job-raw-jd-input"
              />
            </Field>
          </div>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void createJob()}
            disabled={busy}
            data-testid="job-create-button"
          >
            {busy ? t("job.creating") : t("job.createButton")}
          </button>
        </Panel>

        <Panel title={t("job.listTitle", { count: jobs.length })} testId="job-list-panel">
          {jobs.length === 0 ? (
            <EmptyState>{t("job.listEmpty")}</EmptyState>
          ) : (
            <div className="list-stack">
              {jobs.map((job) => (
                <article
                  key={job.id}
                  className={"list-card" + (job.id === selectedJobId ? " list-card-active" : "")}
                  data-testid={"job-card-" + job.id}
                >
                  <div className="list-card-main">
                    <div className="list-card-title">
                      <strong>{job.title}</strong>
                      <Badge tone={job.status === "active" ? "ok" : "neutral"}>
                        {enumLabel("jobStatus", job.status)}
                      </Badge>
                    </div>
                    <div className="meta-row">
                      <span>{job.company ?? t("common.dash")}</span>
                      <span>
                        {job.latest_revision
                          ? t("job.revisionVersionTag", { version: job.latest_revision.version })
                          : t("job.noRevision")}
                      </span>
                      <span>{formatInstant(job.updated_at)}</span>
                    </div>
                  </div>
                  <div className="list-card-actions">
                    <button
                      type="button"
                      className={"btn" + (job.id === selectedJobId ? " btn-primary" : "")}
                      onClick={() => selectJob(job.id)}
                      data-testid={"job-select-" + job.id}
                    >
                      {job.id === selectedJobId ? t("job.selected") : t("job.select")}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </Panel>
      </div>

      {!selectedJob ? (
        <Notice tone="info">{t("job.noJobSelected")}</Notice>
      ) : (
        <>
          <Panel title={t("job.currentJob", { title: selectedJob.title })} testId="job-current-panel">
            {selectedJob.company ? (
              <p className="muted">
                <span>{t("job.companyLabel")}</span> <span>{selectedJob.company}</span>
              </p>
            ) : null}
            <h3>{t("job.revisionTitle")}</h3>
            <p className="muted">{t("job.revisionDescription")}</p>
            <div className="form-grid form-grid-2">
              <Field label={t("job.revisionMetaTitleLabel")}>
                <input
                  value={revTitle}
                  onChange={(event) => setRevTitle(event.target.value)}
                  maxLength={200}
                  data-testid="job-revision-title-input"
                />
              </Field>
              <Field label={t("job.revisionMetaCompanyLabel")}>
                <input
                  value={revCompany}
                  onChange={(event) => setRevCompany(event.target.value)}
                  maxLength={200}
                  data-testid="job-revision-company-input"
                />
              </Field>
            </div>
            <Field label={t("job.revisionRawJdLabel")}>
              <textarea
                value={revRawJd}
                onChange={(event) => setRevRawJd(event.target.value)}
                placeholder={t("job.revisionRawJdPlaceholder")}
                rows={5}
                data-testid="job-revision-raw-jd-input"
              />
            </Field>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => void saveRevision()}
              disabled={revBusy}
              data-testid="job-revision-save-button"
            >
              {revBusy ? t("job.savingRevision") : t("job.saveRevision")}
            </button>
            <p className="muted">{t("job.revisionChangedHint")}</p>

            <h3>{t("job.revisionListTitle", { count: revisions.length })}</h3>
            {revisions.length === 0 ? (
              <EmptyState>{t("job.revisionListEmpty")}</EmptyState>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>{t("audits.colVersion")}</th>
                    <th>{t("snapshots.colCreatedAt")}</th>
                    <th>{t("job.colHash")}</th>
                    <th>{t("snapshots.colActions")}</th>
                  </tr>
                </thead>
                <tbody>
                  {revisions.map((revision) => (
                    <tr key={revision.id}>
                      <td>{t("job.revisionVersionTag", { version: revision.version })}</td>
                      <td>{formatInstant(revision.created_at)}</td>
                      <td className="mono">{shortSha(revision.content_hash)}</td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-small"
                          onClick={() => void viewRevision(revision.id)}
                          data-testid={"job-revision-view-" + revision.id}
                        >
                          {t("job.viewRevision")}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            {viewedRevision ? (
              <div className="sub-panel" data-testid="job-revision-detail">
                <h4>{t("job.revisionDetailTitle", { version: viewedRevision.version })}</h4>
                <p className="mono">{t("job.contentHash", { value: shortSha(viewedRevision.content_hash) })}</p>
                <pre className="code-block">{viewedRevision.raw_jd}</pre>
              </div>
            ) : (
              <EmptyState>{t("job.revisionDetailEmpty")}</EmptyState>
            )}
          </Panel>

          <Panel
            title={t("job.analysisTitle")}
            description={t("job.analysisDescription")}
            testId="job-analysis-panel"
          >
            {!latestRevision ? (
              <Notice tone="info">{t("job.analysisNeedRevision")}</Notice>
            ) : (
              <>
                <p className="muted">{t("job.analysisHint", { count: rows.length })}</p>
                <div className="list-stack">
                  {rows.map((row, index) => (
                    <div key={row.id} className="sub-panel" data-testid={"job-req-row-" + index}>
                      <div className="meta-row">
                        <strong>{t("job.reqTitle", { index: index + 1 })}</strong>
                        <button
                          type="button"
                          className="btn btn-small"
                          onClick={() => moveRow(row.id, -1)}
                          disabled={index === 0}
                        >
                          {t("job.moveUp")}
                        </button>
                        <button
                          type="button"
                          className="btn btn-small"
                          onClick={() => moveRow(row.id, 1)}
                          disabled={index === rows.length - 1}
                        >
                          {t("job.moveDown")}
                        </button>
                        <button
                          type="button"
                          className="btn btn-small"
                          onClick={() => removeRow(row.id)}
                          data-testid={"job-req-remove-" + index}
                        >
                          {t("job.removeRequirement")}
                        </button>
                      </div>
                      <div className="form-grid form-grid-2">
                        <Field label={t("job.reqNameLabel")}>
                          <input
                            value={row.name}
                            onChange={(event) => updateRow(row.id, { name: event.target.value })}
                            placeholder={t("job.reqNamePlaceholder")}
                            maxLength={200}
                            data-testid={"job-req-name-" + index}
                          />
                        </Field>
                        <Field label={t("job.reqKeyLabel")}>
                          <input
                            value={row.capabilityKey}
                            onChange={(event) =>
                              updateRow(row.id, { capabilityKey: event.target.value })
                            }
                            placeholder={t("job.reqKeyPlaceholder")}
                            maxLength={150}
                            data-testid={"job-req-key-" + index}
                          />
                        </Field>
                        <Field label={t("job.reqCategoryLabel")}>
                          <select
                            value={row.category}
                            onChange={(event) => updateRow(row.id, { category: event.target.value })}
                            data-testid={"job-req-category-" + index}
                          >
                            {enumOptions("skillCategory").map((option) => (
                              <option key={option.value} value={option.value}>
                                {option.label}
                              </option>
                            ))}
                          </select>
                        </Field>
                        <Field label={t("job.reqTypeLabel")}>
                          <select
                            value={row.reqType}
                            onChange={(event) => updateRow(row.id, { reqType: event.target.value })}
                            disabled={row.typeSource === "inferred"}
                            data-testid={"job-req-type-" + index}
                          >
                            {enumOptions("requirementType").map((option) => (
                              <option key={option.value} value={option.value}>
                                {option.label}
                              </option>
                            ))}
                          </select>
                        </Field>
                        <Field label={t("job.reqTypeSourceLabel")}>
                          <select
                            value={row.typeSource}
                            onChange={(event) =>
                              updateRow(row.id, { typeSource: event.target.value })
                            }
                            data-testid={"job-req-type-source-" + index}
                          >
                            {enumOptions("requirementTypeSource").map((option) => (
                              <option key={option.value} value={option.value}>
                                {option.label}
                              </option>
                            ))}
                          </select>
                        </Field>
                        <Field label={t("job.reqImportanceLabel")}>
                          <select
                            value={row.importance}
                            onChange={(event) =>
                              updateRow(row.id, { importance: event.target.value })
                            }
                            data-testid={"job-req-importance-" + index}
                          >
                            {enumOptions("requirementImportance").map((option) => (
                              <option key={option.value} value={option.value}>
                                {option.label}
                              </option>
                            ))}
                          </select>
                        </Field>
                        <Field label={t("job.reqSourceTypeLabel")}>
                          <select
                            value={row.sourceType}
                            onChange={(event) => updateRow(row.id, { sourceType: event.target.value })}
                            data-testid={"job-req-source-type-" + index}
                          >
                            {enumOptions("requirementTypeSource").map((option) => (
                              <option key={option.value} value={option.value}>
                                {option.label}
                              </option>
                            ))}
                          </select>
                        </Field>
                        <Field label={t("job.reqTechLabel")}>
                          <input
                            value={row.technologies}
                            onChange={(event) =>
                              updateRow(row.id, { technologies: event.target.value })
                            }
                            placeholder={t("job.reqTechPlaceholder")}
                            data-testid={"job-req-tech-" + index}
                          />
                        </Field>
                      </div>
                      {row.typeSource === "inferred" ? (
                        <p className="muted">{t("job.inferredTypeHint")}</p>
                      ) : null}
                      <Field label={t("job.reqDescLabel")}>
                        <textarea
                          value={row.description}
                          onChange={(event) =>
                            updateRow(row.id, { description: event.target.value })
                          }
                          rows={2}
                          data-testid={"job-req-desc-" + index}
                        />
                      </Field>
                      <Field label={t("job.reqReasoningLabel")}>
                        <textarea
                          value={row.reasoningSummary}
                          onChange={(event) =>
                            updateRow(row.id, { reasoningSummary: event.target.value })
                          }
                          placeholder={t("job.reqReasoningPlaceholder")}
                          rows={2}
                          data-testid={"job-req-reasoning-" + index}
                        />
                      </Field>
                      <div className="sub-panel">
                        <div className="meta-row">
                          <strong>{t("job.reqEvidenceLabel")}</strong>
                          <button
                            type="button"
                            className="btn btn-small"
                            onClick={() => addEvidence(row.id)}
                            data-testid={"job-req-evidence-add-" + index}
                          >
                            {t("job.reqEvidenceAdd")}
                          </button>
                        </div>
                        {row.evidence.length === 0 ? (
                          <p className="muted">{t("job.reqEvidenceEmpty")}</p>
                        ) : (
                          row.evidence.map((ev, evIndex) => (
                            <div key={ev.id} className="form-grid form-grid-2">
                              <Field label={t("job.reqEvidenceTag", { index: evIndex + 1 })}>
                                <input
                                  value={ev.quote}
                                  onChange={(event) =>
                                    updateEvidence(row.id, ev.id, event.target.value)
                                  }
                                  placeholder={t("job.reqEvidencePlaceholder")}
                                  maxLength={4000}
                                  data-testid={"job-req-evidence-quote-" + index + "-" + evIndex}
                                />
                              </Field>
                              <Field label={t("job.reqEvidencePickLabel")}>
                                <select
                                  value=""
                                  onChange={(event) => {
                                    if (event.target.value) {
                                      updateEvidence(row.id, ev.id, event.target.value);
                                    }
                                  }}
                                  data-testid={"job-req-evidence-pick-" + index + "-" + evIndex}
                                >
                                  <option value="">{t("job.reqEvidencePickPlaceholder")}</option>
                                  {segments.map((segment) => (
                                    <option key={segment} value={segment}>
                                      {segment}
                                    </option>
                                  ))}
                                </select>
                              </Field>
                              <button
                                type="button"
                                className="btn btn-small"
                                onClick={() => removeEvidence(row.id, ev.id)}
                              >
                                {t("job.reqEvidenceRemove")}
                              </button>
                            </div>
                          ))
                        )}
                      </div>
                    </div>
                  ))}
                </div>
                {rows.length === 0 ? <EmptyState>{t("job.reqEmpty")}</EmptyState> : null}
                <div className="row-actions">
                  <button
                    type="button"
                    className="btn"
                    onClick={addRow}
                    data-testid="job-req-add-button"
                  >
                    {t("job.addRequirement")}
                  </button>
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => void submitAnalysis()}
                    disabled={analysisBusy}
                    data-testid="job-analysis-submit-button"
                  >
                    {analysisBusy ? t("job.submittingAnalysis") : t("job.submitAnalysis")}
                  </button>
                </div>

                <h3>{t("job.analysisListTitle", { count: analyses.length })}</h3>
                {analyses.length === 0 ? (
                  <EmptyState>{t("job.analysisListEmpty")}</EmptyState>
                ) : (
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>{t("audits.colVersion")}</th>
                        <th>{t("snapshots.colStatus")}</th>
                        <th>{t("job.colRequirementCount")}</th>
                        <th>{t("snapshots.colCreatedAt")}</th>
                        <th>{t("snapshots.colActions")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {analyses.map((analysis) => (
                        <tr key={analysis.id} data-testid={"job-analysis-row-" + analysis.version}>
                          <td>{t("job.analysisTag", { version: analysis.version })}</td>
                          <td>
                            <Badge
                              tone={
                                analysis.status === "confirmed"
                                  ? "ok"
                                  : analysis.status === "draft"
                                    ? "warn"
                                    : "neutral"
                              }
                            >
                              {enumLabel("jdAnalysisStatus", analysis.status)}
                            </Badge>
                          </td>
                          <td>{analysis.requirement_count}</td>
                          <td>{formatInstant(analysis.created_at)}</td>
                          <td>
                            <div className="row-actions">
                              <button
                                type="button"
                                className="btn btn-small"
                                onClick={() => void viewAnalysis(analysis.id)}
                                data-testid={"job-analysis-view-" + analysis.version}
                              >
                                {t("job.viewAnalysis")}
                              </button>
                              {analysis.status === "draft" ? (
                                <button
                                  type="button"
                                  className="btn btn-small btn-primary"
                                  onClick={() => void confirmAnalysis(analysis.id)}
                                  disabled={confirmingId === analysis.id}
                                  data-testid={"job-analysis-confirm-" + analysis.version}
                                >
                                  {confirmingId === analysis.id
                                    ? t("job.confirming")
                                    : t("job.confirmAnalysis")}
                                </button>
                              ) : null}
                              {analysis.status === "confirmed" ? (
                                <button
                                  type="button"
                                  className="btn btn-small"
                                  onClick={() => goMapping(analysis.id)}
                                  data-testid={"job-analysis-mapping-" + analysis.version}
                                >
                                  {t("job.goMapping")}
                                </button>
                              ) : null}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
                <p className="muted">{t("job.goMappingHint")}</p>

                {selectedAnalysis ? (
                  <div className="sub-panel" data-testid="job-analysis-detail">
                    <h4>{t("job.analysisDetailTitle", { version: selectedAnalysis.version })}</h4>
                    <div className="meta-row">
                      <Badge
                        tone={
                          selectedAnalysis.status === "confirmed"
                            ? "ok"
                            : selectedAnalysis.status === "draft"
                              ? "warn"
                              : "neutral"
                        }
                      >
                        {enumLabel("jdAnalysisStatus", selectedAnalysis.status)}
                      </Badge>
                      <span>{enumLabel("jdAnalysisOrigin", selectedAnalysis.origin)}</span>
                      <span>
                        {t("job.requirementCount", { count: selectedAnalysis.requirement_count })}
                      </span>
                    </div>
                    <h5>
                      {t("job.savedRequirementsTitle", {
                        count: selectedAnalysis.requirements.length,
                      })}
                    </h5>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>{t("job.reqNameLabel")}</th>
                          <th>{t("job.reqTypeLabel")}</th>
                          <th>{t("job.reqTypeSourceLabel")}</th>
                          <th>{t("job.reqImportanceLabel")}</th>
                          <th>{t("job.reqCategoryLabel")}</th>
                          <th>{t("job.reqEvidenceLabel")}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {selectedAnalysis.requirements.map((req) => (
                          <tr key={req.id}>
                            <td>
                              <strong>{req.name}</strong>
                            </td>
                            <td>{enumLabel("requirementType", req.requirement_type)}</td>
                            <td>{enumLabel("requirementTypeSource", req.requirement_type_source)}</td>
                            <td>{enumLabel("requirementImportance", req.importance)}</td>
                            <td>{enumLabel("skillCategory", req.category)}</td>
                            <td>
                              {req.evidence.length === 0
                                ? t("common.dash")
                                : req.evidence.map((ev) => (
                                    <div key={ev.id}>
                                      {t("job.savedEvidenceQuote", { quote: ev.source_quote })}
                                    </div>
                                  ))}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    {selectedAnalysis.status === "draft" ? (
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => void confirmAnalysis(selectedAnalysis.id)}
                        disabled={confirmingId === selectedAnalysis.id}
                        data-testid="job-analysis-detail-confirm"
                      >
                        {confirmingId === selectedAnalysis.id
                          ? t("job.confirming")
                          : t("job.confirmAnalysis")}
                      </button>
                    ) : null}
                    {selectedAnalysis.status === "confirmed" ? (
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => goMapping(selectedAnalysis.id)}
                        data-testid="job-analysis-detail-mapping"
                      >
                        {t("job.goMapping")}
                      </button>
                    ) : null}
                  </div>
                ) : (
                  <EmptyState>{t("job.analysisDetailEmpty")}</EmptyState>
                )}
              </>
            )}
          </Panel>
        </>
      )}
    </div>
  );
}