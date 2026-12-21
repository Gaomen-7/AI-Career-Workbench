"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  p3Api,
  shortSha,
  type CareerProfileSummary,
  type ProfileRevisionDetail,
  type ProfileRevisionEducationRow,
  type ProfileRevisionGoalRow,
  type ProfileRevisionSkillRow,
  type ProfileRevisionSummary,
  type ProfileRevisionWorkRow,
  type SkillSummary,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Notice, Panel } from "@/components/ui";
import { enumLabel, enumOptions, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";
import type { WorkbenchTabProps } from "@/lib/workbench";


interface DeclarationDraft {
  id: string;
  supportRole: string;
  note: string;
}

interface KeptEvidenceDraft {
  id: string;
  evidence_kind: string;
  support_role: string;
  education_record_ref: string | null;
  work_experience_record_ref: string | null;
  engineering_evidence_id: string | null;
  project_contribution_id: string | null;
  source_reference: string | null;
  note: string | null;
}

interface ManualReviewDraft {
  assessed_theory_level: number | null;
  assessed_practice_level: number | null;
  summary: string | null;
}

interface SkillEditorRow {
  skill_id: string;
  name: string;
  skill_key: string;
  theory: string;
  practice: string;
  declarationNote: string;
  manualReview: ManualReviewDraft | null;
  declarations: DeclarationDraft[];
  keptEvidence: KeptEvidenceDraft[];
}

const REF_EDU_PREFIX = "edu-";
const REF_WORK_PREFIX = "work-";

function educationInput(row: ProfileRevisionEducationRow): Record<string, unknown> {
  return {
    client_ref: REF_EDU_PREFIX + row.id,
    institution: row.institution,
    degree: row.degree,
    field_of_study: row.field_of_study,
    start_date: row.start_date,
    start_date_precision: row.start_date_precision,
    end_date: row.end_date,
    end_date_precision: row.end_date_precision,
    is_current: row.is_current,
    description: row.description,
    highlights: row.highlights_json ?? [],
    sort_order: row.sort_order,
  };
}

function workInput(row: ProfileRevisionWorkRow): Record<string, unknown> {
  return {
    client_ref: REF_WORK_PREFIX + row.id,
    organization: row.organization,
    role_title: row.role_title,
    employment_type: row.employment_type,
    start_date: row.start_date,
    start_date_precision: row.start_date_precision,
    end_date: row.end_date,
    end_date_precision: row.end_date_precision,
    is_current: row.is_current,
    description: row.description,
    highlights: row.highlights_json ?? [],
    sort_order: row.sort_order,
  };
}

function goalInput(row: ProfileRevisionGoalRow): Record<string, unknown> {
  return {
    client_ref: "goal-" + row.id,
    title: row.title,
    target_role: row.target_role,
    target_industry: row.target_industry,
    description: row.description,
    target_date: row.target_date,
    target_date_precision: row.target_date_precision,
    target_job_id: row.target_job_id,
    sort_order: row.sort_order,
  };
}

function skillRowFromBase(row: ProfileRevisionSkillRow): SkillEditorRow {
  const manual = row.assessments.find((item) => item.assessment_origin === "manual_review");
  const manualReview: ManualReviewDraft | null =
    manual &&
    (manual.assessed_theory_level !== null ||
      manual.assessed_practice_level !== null ||
      (manual.summary !== null && manual.summary !== ""))
      ? {
          assessed_theory_level: manual.assessed_theory_level,
          assessed_practice_level: manual.assessed_practice_level,
          summary: manual.summary,
        }
      : null;
  const declarations: DeclarationDraft[] = row.evidence
    .filter((ev) => ev.evidence_kind === "self_declaration")
    .map((ev) => ({ id: "decl-" + ev.id, supportRole: ev.support_role, note: ev.note ?? "" }));
  const keptEvidence: KeptEvidenceDraft[] = row.evidence
    .filter((ev) => ev.evidence_kind !== "self_declaration")
    .map((ev) => ({
      id: "kept-" + ev.id,
      evidence_kind: ev.evidence_kind,
      support_role: ev.support_role,
      education_record_ref: ev.education_record_id ? REF_EDU_PREFIX + ev.education_record_id : null,
      work_experience_record_ref: ev.work_experience_record_id
        ? REF_WORK_PREFIX + ev.work_experience_record_id
        : null,
      engineering_evidence_id: ev.engineering_evidence_id,
      project_contribution_id: ev.project_contribution_id,
      source_reference: ev.source_reference,
      note: ev.note,
    }));
  return {
    skill_id: row.skill_id,
    name: row.skill_display?.name ?? row.skill_id,
    skill_key: row.skill_display?.skill_key ?? "",
    theory: row.self_assessed_theory_level === null ? "" : String(row.self_assessed_theory_level),
    practice:
      row.self_assessed_practice_level === null ? "" : String(row.self_assessed_practice_level),
    declarationNote: row.declaration_note ?? "",
    manualReview,
    declarations,
    keptEvidence,
  };
}

function parseArrayField(raw: string, field: string): unknown[] {
  if (!raw.trim()) return [];
  const parsed: unknown = JSON.parse(raw);
  if (!Array.isArray(parsed)) {
    throw new Error("invalid array: " + field);
  }
  return parsed;
}

export default function ProfileTab({ selection, onSelect }: WorkbenchTabProps) {
  const [profiles, setProfiles] = useState<CareerProfileSummary[]>([]);
  const [selectedProfileId, setSelectedProfileId] = useState("");
  const [revisions, setRevisions] = useState<ProfileRevisionSummary[]>([]);
  const [selectedRevision, setSelectedRevision] = useState<ProfileRevisionDetail | null>(null);
  const [baseRevision, setBaseRevision] = useState<ProfileRevisionDetail | null>(null);
  const [baseId, setBaseId] = useState("");

  const [title, setTitle] = useState("");
  const [headline, setHeadline] = useState("");
  const [summary, setSummary] = useState("");
  const [changeSummary, setChangeSummary] = useState("");
  const [educationJson, setEducationJson] = useState("[]");
  const [workJson, setWorkJson] = useState("[]");
  const [goalsJson, setGoalsJson] = useState("[]");
  const [eduCount, setEduCount] = useState(0);
  const [workCount, setWorkCount] = useState(0);
  const [goalCount, setGoalCount] = useState(0);
  const [skillRows, setSkillRows] = useState<SkillEditorRow[]>([]);

  const [skillQuery, setSkillQuery] = useState("");
  const [skillResults, setSkillResults] = useState<SkillSummary[]>([]);
  const [searching, setSearching] = useState(false);

  const [busy, setBusy] = useState(false);
  // Synchronous in-flight guard: state updates are async, so a rapid double
  // click could otherwise fire the same write twice before `busy` disables it.
  const actionLock = useRef(false);
  const [saving, setSaving] = useState(false);
  const [confirmingId, setConfirmingId] = useState("");
  const [baseLoading, setBaseLoading] = useState(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const idCounter = useRef(1);
  const nextId = useCallback((prefix: string) => `${prefix}-${idCounter.current++}`, []);

  const applyBase = useCallback((detail: ProfileRevisionDetail) => {
    setBaseRevision(detail);
    setBaseId(detail.id);
    setHeadline(detail.headline ?? "");
    setSummary(detail.summary ?? "");
    setChangeSummary(detail.change_summary ?? "");
    const eduRows = detail.education_records ?? [];
    const workRows = detail.work_experience_records ?? [];
    const goalRows = detail.career_goals ?? [];
    setEduCount(eduRows.length);
    setWorkCount(workRows.length);
    setGoalCount(goalRows.length);
    setEducationJson(JSON.stringify(eduRows.map(educationInput), null, 2));
    setWorkJson(JSON.stringify(workRows.map(workInput), null, 2));
    setGoalsJson(JSON.stringify(goalRows.map(goalInput), null, 2));
    setSkillRows((detail.profile_skills ?? []).map(skillRowFromBase));
  }, []);

  const clearEditor = useCallback(() => {
    setBaseRevision(null);
    setBaseId("");
    setHeadline("");
    setSummary("");
    setChangeSummary("");
    setEduCount(0);
    setWorkCount(0);
    setGoalCount(0);
    setEducationJson("[]");
    setWorkJson("[]");
    setGoalsJson("[]");
    setSkillRows([]);
  }, []);

  const loadSkillResults = useCallback(async (query: string) => {
    setSearching(true);
    try {
      const result = await p3Api.listSkills({ query: query.trim() || undefined, status: "active" });
      setSkillResults(result.items);
    } catch (err) {
      setError(formatApiError(err));
      setSkillResults([]);
    } finally {
      setSearching(false);
    }
  }, []);

  const loadProfiles = useCallback(async () => {
    setError(null);
    try {
      const result = await p3Api.listProfiles();
      setProfiles(result.items);
      setSelectedProfileId((current) => {
        if (current && result.items.some((item) => item.id === current)) return current;
        return result.items[0]?.id ?? "";
      });
    } catch (err) {
      setError(formatApiError(err));
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadProfiles();
      void loadSkillResults("");
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadProfiles, loadSkillResults]);

  const loadRevisions = useCallback(
    async (profileId: string) => {
      if (!profileId) {
        setRevisions([]);
        clearEditor();
        return;
      }
      try {
        const result = await p3Api.listRevisions(profileId);
        setRevisions(result.items);
        if (result.items.length === 0) {
          clearEditor();
          return;
        }
        const latest = result.items.reduce((best, item) =>
          item.version > best.version ? item : best,
        );
        const detail = await p3Api.getRevision(latest.id);
        applyBase(detail);
      } catch (err) {
        setError(formatApiError(err));
      }
    },
    [applyBase, clearEditor],
  );

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSelectedRevision(null);
      void loadRevisions(selectedProfileId);
    }, 0);
    return () => window.clearTimeout(timer);
  }, [selectedProfileId, loadRevisions]);

  async function createProfile() {
    if (actionLock.current) return;
    actionLock.current = true;
    setError(null);
    setNotice(null);
    if (!title.trim()) {
      setError(t("profile.titleRequired"));
      actionLock.current = false;
      return;
    }
    setBusy(true);
    try {
      const created = await p3Api.createProfile({ title: title.trim() });
      setTitle("");
      setNotice(t("profile.selected"));
      await loadProfiles();
      setSelectedProfileId(created.id);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
      actionLock.current = false;
    }
  }

  async function loadBaseIntoEditor() {
    setError(null);
    setNotice(null);
    if (!baseId) return;
    setBaseLoading(true);
    try {
      const detail = await p3Api.getRevision(baseId);
      applyBase(detail);
      setNotice(t("profile.editor.baseLoaded", { version: detail.version }));
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBaseLoading(false);
    }
  }

  function addSkill(skill: SkillSummary) {
    setError(null);
    setNotice(null);
    if (skillRows.some((row) => row.skill_id === skill.id)) {
      setError(t("profile.editor.skillDuplicate"));
      return;
    }
    setSkillRows((current) => [
      ...current,
      {
        skill_id: skill.id,
        name: skill.name,
        skill_key: skill.skill_key,
        theory: "",
        practice: "",
        declarationNote: "",
        manualReview: null,
        declarations: [],
        keptEvidence: [],
      },
    ]);
    setNotice(t("profile.editor.skillAdded", { name: skill.name }));
  }

  function removeSkill(skillId: string) {
    setSkillRows((current) => current.filter((row) => row.skill_id !== skillId));
  }

  function updateSkill(skillId: string, patch: Partial<SkillEditorRow>) {
    setSkillRows((current) =>
      current.map((row) => (row.skill_id === skillId ? { ...row, ...patch } : row)),
    );
  }

  function addDeclaration(skillId: string) {
    setSkillRows((current) =>
      current.map((row) =>
        row.skill_id === skillId
          ? {
              ...row,
              declarations: [
                ...row.declarations,
                { id: nextId("decl"), supportRole: "primary", note: "" },
              ],
            }
          : row,
      ),
    );
  }

  function updateDeclaration(skillId: string, declarationId: string, patch: Partial<DeclarationDraft>) {
    setSkillRows((current) =>
      current.map((row) =>
        row.skill_id === skillId
          ? {
              ...row,
              declarations: row.declarations.map((item) =>
                item.id === declarationId ? { ...item, ...patch } : item,
              ),
            }
          : row,
      ),
    );
  }

  function removeDeclaration(skillId: string, declarationId: string) {
    setSkillRows((current) =>
      current.map((row) =>
        row.skill_id === skillId
          ? { ...row, declarations: row.declarations.filter((item) => item.id !== declarationId) }
          : row,
      ),
    );
  }

  async function saveRevision() {
    if (actionLock.current) return;
    setError(null);
    setNotice(null);
    if (!selectedProfileId) {
      setError(t("profile.editor.needProfile"));
      return;
    }
    let educationRecords: unknown[] = [];
    let workRecords: unknown[] = [];
    let careerGoals: unknown[] = [];
    try {
      educationRecords = parseArrayField(educationJson, "education_records");
    } catch {
      setError(t("profile.editor.errorJsonArray", { field: "education_records" }));
      return;
    }
    try {
      workRecords = parseArrayField(workJson, "work_experience_records");
    } catch {
      setError(t("profile.editor.errorJsonArray", { field: "work_experience_records" }));
      return;
    }
    try {
      careerGoals = parseArrayField(goalsJson, "career_goals");
    } catch {
      setError(t("profile.editor.errorJsonArray", { field: "career_goals" }));
      return;
    }
    for (const row of skillRows) {
      if (row.declarations.some((item) => !item.note.trim())) {
        setError(t("profile.editor.evidenceNoteRequired"));
        return;
      }
    }
    const profileSkills = skillRows.map((row) => {
      const skill: Record<string, unknown> = { skill_id: row.skill_id };
      if (row.theory !== "") skill.self_assessed_theory_level = Number(row.theory);
      if (row.practice !== "") skill.self_assessed_practice_level = Number(row.practice);
      if (row.declarationNote.trim()) skill.declaration_note = row.declarationNote.trim();
      if (row.manualReview) skill.manual_review = row.manualReview;
      const evidence: Record<string, unknown>[] = [];
      for (const kept of row.keptEvidence) {
        const item: Record<string, unknown> = {
          evidence_kind: kept.evidence_kind,
          support_role: kept.support_role,
        };
        if (kept.education_record_ref) item.education_record_ref = kept.education_record_ref;
        if (kept.work_experience_record_ref) {
          item.work_experience_record_ref = kept.work_experience_record_ref;
        }
        if (kept.engineering_evidence_id) item.engineering_evidence_id = kept.engineering_evidence_id;
        if (kept.project_contribution_id) {
          item.project_contribution_id = kept.project_contribution_id;
        }
        if (kept.source_reference) item.source_reference = kept.source_reference;
        if (kept.note) item.note = kept.note;
        evidence.push(item);
      }
      for (const decl of row.declarations) {
        evidence.push({
          evidence_kind: "self_declaration",
          support_role: decl.supportRole,
          note: decl.note.trim(),
        });
      }
      skill.evidence = evidence;
      return skill;
    });
    const body: Record<string, unknown> = {
      education_records: educationRecords,
      work_experience_records: workRecords,
      career_goals: careerGoals,
      profile_skills: profileSkills,
    };
    if (baseRevision && baseRevision.status === "confirmed") {
      body.parent_revision_id = baseRevision.id;
    }
    if (headline.trim()) body.headline = headline.trim();
    if (summary.trim()) body.summary = summary.trim();
    if (changeSummary.trim()) body.change_summary = changeSummary.trim();
    actionLock.current = true;
    setSaving(true);
    try {
      const created = await p3Api.createRevision(selectedProfileId, body);
      setNotice(t("profile.editor.draftSaved", { version: created.version }));
      setSelectedRevision(created);
      const result = await p3Api.listRevisions(selectedProfileId);
      setRevisions(result.items);
      applyBase(created);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setSaving(false);
      actionLock.current = false;
    }
  }

  async function viewRevision(revisionId: string) {
    setError(null);
    try {
      const detail = await p3Api.getRevision(revisionId);
      setSelectedRevision(detail);
    } catch (err) {
      setError(formatApiError(err));
    }
  }

  async function confirmRevision(revision: ProfileRevisionDetail) {
    if (actionLock.current) return;
    setError(null);
    setNotice(null);
    if (revision.status !== "draft") {
      setError(t("profile.editor.confirmOnlyDraft"));
      return;
    }
    actionLock.current = true;
    setConfirmingId(revision.id);
    try {
      const confirmed = await p3Api.confirmRevision(revision.id);
      setNotice(t("profile.editor.confirmedDraft", { version: confirmed.version }));
      setSelectedRevision(confirmed);
      onSelect({ profileRevisionId: confirmed.id, gapAnalysisId: null });
      await loadRevisions(confirmed.profile_id);
      applyBase(confirmed);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setConfirmingId("");
      actionLock.current = false;
    }
  }

  function assignForGap(revision: { id: string; version: number; status: string }) {
    setError(null);
    setNotice(null);
    if (revision.status !== "confirmed") {
      setError(t("profile.editor.useForGapNeedConfirm"));
      return;
    }
    onSelect({ profileRevisionId: revision.id, gapAnalysisId: null });
    setNotice(t("profile.editor.usedForGap", { version: revision.version }));
  }

  const selectedForGap = revisions.find((item) => item.id === selection.profileRevisionId) ?? null;

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}
      <div className="tab-grid">
        <Panel
          title={t("profile.createTitle")}
          description={t("profile.createDescription")}
          testId="profile-create-panel"
        >
          <div className="form-grid">
            <Field label={t("profile.titleLabel")}>
              <input
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder={t("profile.titlePlaceholder")}
                maxLength={200}
                data-testid="profile-title-input"
              />
            </Field>
          </div>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void createProfile()}
            disabled={busy}
            data-testid="profile-create-button"
          >
            {busy ? t("common.submitting") : t("profile.createButton")}
          </button>
        </Panel>

        <Panel
          title={t("profile.listTitle", { count: profiles.length })}
          testId="profile-list-panel"
        >
          {profiles.length === 0 ? (
            <EmptyState>{t("profile.empty")}</EmptyState>
          ) : (
            <div className="list-stack">
              {profiles.map((profile) => (
                <article
                  key={profile.id}
                  className={"list-card" + (profile.id === selectedProfileId ? " list-card-active" : "")}
                  data-testid={"profile-card-" + profile.id}
                >
                  <div className="list-card-main">
                    <div className="list-card-title">
                      <strong>{profile.title}</strong>
                      <Badge tone={profile.status === "active" ? "ok" : "neutral"}>
                        {enumLabel("careerProfileStatus", profile.status)}
                      </Badge>
                    </div>
                    <div className="meta-row">
                      <span>{t("common.idLabel", { id: shortSha(profile.id) })}</span>
                      <span>{t("profile.created", { time: formatInstant(profile.created_at) })}</span>
                      <span>{t("profile.updated", { time: formatInstant(profile.updated_at) })}</span>
                    </div>
                  </div>
                  <div className="list-card-actions">
                    <button
                      type="button"
                      className={"btn" + (profile.id === selectedProfileId ? " btn-primary" : "")}
                      onClick={() => setSelectedProfileId(profile.id)}
                      data-testid={"profile-select-" + profile.id}
                    >
                      {profile.id === selectedProfileId ? t("profile.selected") : t("profile.select")}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </Panel>
      </div>

      <Panel
        title={t("profile.revisionsTitle", { count: revisions.length })}
        description={t("profile.revisionsDescription")}
        testId="profile-revisions-panel"
      >
        <p className="muted">
          {selectedForGap
            ? t("profile.editor.usedForGap", { version: selectedForGap.version })
            : t("profile.editor.useForGapHint")}
        </p>
        {revisions.length === 0 ? (
          <EmptyState>{t("profile.revisionsEmpty")}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>{t("audits.colVersion")}</th>
                <th>{t("snapshots.colStatus")}</th>
                <th>{t("profile.headlineLabel")}</th>
                <th>{t("snapshots.colCreatedAt")}</th>
                <th>{t("snapshots.colActions")}</th>
              </tr>
            </thead>
            <tbody>
              {revisions.map((revision) => (
                <tr key={revision.id} data-testid={"revision-row-" + revision.version}>
                  <td>{t("common.versionTag", { n: revision.version })}</td>
                  <td>
                    <Badge tone={revision.status === "confirmed" ? "ok" : "neutral"}>
                      {enumLabel("profileRevisionStatus", revision.status)}
                    </Badge>
                  </td>
                  <td>{revision.headline ?? t("common.dash")}</td>
                  <td>{formatInstant(revision.created_at)}</td>
                  <td>
                    <div className="row-actions">
                      <button
                        type="button"
                        className="btn btn-small"
                        onClick={() => void viewRevision(revision.id)}
                        data-testid={"revision-select-" + revision.id}
                      >
                        {t("profile.viewRevision")}
                      </button>
                      {revision.status === "draft" ? (
                        <button
                          type="button"
                          className="btn btn-small btn-primary"
                          onClick={() => void viewRevision(revision.id)}
                          data-testid={"revision-open-confirm-" + revision.version}
                        >
                          {t("profile.confirmRevision")}
                        </button>
                      ) : null}
                      {revision.status === "confirmed" ? (
                        <button
                          type="button"
                          className="btn btn-small"
                          onClick={() => assignForGap(revision)}
                          data-testid={"revision-gap-" + revision.version}
                        >
                          {t("profile.editor.useForGap")}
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

      <Panel
        title={t("profile.editor.title")}
        description={t("profile.editor.description")}
        testId="profile-editor-panel"
      >
        <div className="form-grid form-grid-2">
          <Field label={t("profile.editor.baseLabel")} hint={t("profile.editor.baseHint")}>
            <select
              value={baseId}
              onChange={(event) => setBaseId(event.target.value)}
              data-testid="profile-base-select"
            >
              <option value="">{t("profile.editor.baseNone")}</option>
              {revisions.map((revision) => (
                <option key={revision.id} value={revision.id}>
                  {t("common.versionWithLabel", {
                    version: revision.version,
                    label: enumLabel("profileRevisionStatus", revision.status),
                  })}
                </option>
              ))}
            </select>
          </Field>
          <div className="row-actions">
            <button
              type="button"
              className="btn"
              onClick={() => void loadBaseIntoEditor()}
              disabled={!baseId || baseLoading}
              data-testid="profile-base-load-button"
            >
              {baseLoading ? t("profile.editor.baseLoading") : t("profile.editor.baseLoad")}
            </button>
          </div>
          <Field label={t("profile.headlineLabel")}>
            <input
              value={headline}
              onChange={(event) => setHeadline(event.target.value)}
              maxLength={300}
              data-testid="profile-headline-input"
            />
          </Field>
          <Field label={t("profile.summaryLabel")}>
            <textarea
              value={summary}
              onChange={(event) => setSummary(event.target.value)}
              rows={2}
              data-testid="profile-summary-input"
            />
          </Field>
          <Field label={t("profile.changeSummaryLabel")}>
            <textarea
              value={changeSummary}
              onChange={(event) => setChangeSummary(event.target.value)}
              rows={2}
              data-testid="profile-change-summary-input"
            />
          </Field>
        </div>
        <p className="muted">
          {eduCount + workCount + goalCount > 0
            ? t("profile.editor.carriedRows", {
                edu: eduCount,
                work: workCount,
                goal: goalCount,
              })
            : t("profile.editor.carriedNone")}
        </p>

        <h3>{t("profile.editor.skillsTitle")}</h3>
        <p className="muted">{t("profile.editor.skillsHint")}</p>
        <div className="form-grid form-grid-2">
          <Field label={t("profile.editor.skillSearchLabel")}>
            <input
              value={skillQuery}
              onChange={(event) => setSkillQuery(event.target.value)}
              placeholder={t("profile.editor.skillSearchPlaceholder")}
              data-testid="profile-skill-search-input"
            />
          </Field>
          <div className="row-actions">
            <button
              type="button"
              className="btn"
              onClick={() => void loadSkillResults(skillQuery)}
              disabled={searching}
              data-testid="profile-skill-search-button"
            >
              {searching ? t("common.loading") : t("profile.editor.skillSearchButton")}
            </button>
          </div>
        </div>
        <h4>{t("profile.editor.skillResultsTitle", { count: skillResults.length })}</h4>
        {skillResults.length === 0 ? (
          <EmptyState>{t("profile.skills.empty")}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>{t("profile.editor.skillResultsTitle", { count: skillResults.length })}</th>
                <th>{t("profile.skills.categoryLabel")}</th>
                <th>{t("snapshots.colActions")}</th>
              </tr>
            </thead>
            <tbody>
              {skillResults.map((skill) => (
                <tr key={skill.id}>
                  <td>
                    <strong>{skill.name}</strong> <span className="mono">{skill.skill_key}</span>
                  </td>
                  <td>{enumLabel("skillCategory", skill.category)}</td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-small"
                      onClick={() => addSkill(skill)}
                      disabled={skillRows.some((row) => row.skill_id === skill.id)}
                      data-testid={"profile-skill-add-" + skill.id}
                    >
                      {t("profile.editor.skillAdd")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        <h4>{t("profile.editor.declaredTitle", { count: skillRows.length })}</h4>
        {skillRows.length === 0 ? (
          <EmptyState>{t("profile.editor.declaredEmpty")}</EmptyState>
        ) : (
          <div className="list-stack">
            {skillRows.map((row, index) => (
              <div key={row.skill_id} className="sub-panel" data-testid={"profile-skill-card-" + index}>
                <div className="meta-row">
                  <strong>{row.name}</strong>
                  <span className="mono">{row.skill_key}</span>
                  <button
                    type="button"
                    className="btn btn-small"
                    onClick={() => removeSkill(row.skill_id)}
                    data-testid={"profile-skill-remove-" + index}
                  >
                    {t("profile.editor.removeSkill")}
                  </button>
                </div>
                <div className="form-grid form-grid-2">
                  <Field label={t("profile.editor.theoryLabel")}>
                    <select
                      value={row.theory}
                      onChange={(event) => updateSkill(row.skill_id, { theory: event.target.value })}
                      data-testid={"profile-skill-theory-" + index}
                    >
                      <option value="">{t("profile.editor.levelUnset")}</option>
                      <option value="0">{t("profile.editor.levelOption", { level: 0 })}</option>
                      <option value="1">{t("profile.editor.levelOption", { level: 1 })}</option>
                      <option value="2">{t("profile.editor.levelOption", { level: 2 })}</option>
                      <option value="3">{t("profile.editor.levelOption", { level: 3 })}</option>
                      <option value="4">{t("profile.editor.levelOption", { level: 4 })}</option>
                    </select>
                  </Field>
                  <Field label={t("profile.editor.practiceLabel")}>
                    <select
                      value={row.practice}
                      onChange={(event) =>
                        updateSkill(row.skill_id, { practice: event.target.value })
                      }
                      data-testid={"profile-skill-practice-" + index}
                    >
                      <option value="">{t("profile.editor.levelUnset")}</option>
                      <option value="0">{t("profile.editor.levelOption", { level: 0 })}</option>
                      <option value="1">{t("profile.editor.levelOption", { level: 1 })}</option>
                      <option value="2">{t("profile.editor.levelOption", { level: 2 })}</option>
                      <option value="3">{t("profile.editor.levelOption", { level: 3 })}</option>
                      <option value="4">{t("profile.editor.levelOption", { level: 4 })}</option>
                    </select>
                  </Field>
                </div>
                <Field label={t("profile.editor.declarationNoteLabel")}>
                  <textarea
                    value={row.declarationNote}
                    onChange={(event) =>
                      updateSkill(row.skill_id, { declarationNote: event.target.value })
                    }
                    placeholder={t("profile.editor.declarationNotePlaceholder")}
                    rows={2}
                    data-testid={"profile-skill-note-" + index}
                  />
                </Field>
                <div className="sub-panel">
                  <div className="meta-row">
                    <strong>{t("profile.editor.evidenceTitle")}</strong>
                    <button
                      type="button"
                      className="btn btn-small"
                      onClick={() => addDeclaration(row.skill_id)}
                      data-testid={"profile-skill-decl-add-" + index}
                    >
                      {t("profile.editor.evidenceAdd")}
                    </button>
                  </div>
                  <p className="muted">{t("profile.editor.evidenceHint")}</p>
                  {row.declarations.length === 0 ? (
                    <p className="muted">{t("profile.editor.evidenceEmpty")}</p>
                  ) : (
                    row.declarations.map((decl, declIndex) => (
                      <div key={decl.id} className="form-grid form-grid-2">
                        <Field label={t("profile.editor.evidenceNoteLabel")}>
                          <textarea
                            value={decl.note}
                            onChange={(event) =>
                              updateDeclaration(row.skill_id, decl.id, {
                                note: event.target.value,
                              })
                            }
                            placeholder={t("profile.editor.evidenceNotePlaceholder")}
                            rows={2}
                            data-testid={"profile-skill-decl-note-" + index + "-" + declIndex}
                          />
                        </Field>
                        <Field label={t("profile.editor.evidenceRoleLabel")}>
                          <select
                            value={decl.supportRole}
                            onChange={(event) =>
                              updateDeclaration(row.skill_id, decl.id, {
                                supportRole: event.target.value,
                              })
                            }
                            data-testid={"profile-skill-decl-role-" + index + "-" + declIndex}
                          >
                            {enumOptions("supportRole").map((option) => (
                              <option key={option.value} value={option.value}>
                                {option.label}
                              </option>
                            ))}
                          </select>
                        </Field>
                        <button
                          type="button"
                          className="btn btn-small"
                          onClick={() => removeDeclaration(row.skill_id, decl.id)}
                        >
                          {t("profile.editor.removeEvidence")}
                        </button>
                      </div>
                    ))
                  )}
                  {row.keptEvidence.length > 0 ? (
                    <div>
                      <p className="muted">
                        {t("profile.editor.evidenceKeptTitle", { count: row.keptEvidence.length })}
                      </p>
                      <p className="muted">{t("profile.editor.evidenceKeptHint")}</p>
                      {row.keptEvidence.map((kept) => (
                        <div key={kept.id} className="meta-row">
                          <Badge tone="neutral">
                            {enumLabel("evidenceKind", kept.evidence_kind)}
                          </Badge>
                          <Badge tone="info">{enumLabel("supportRole", kept.support_role)}</Badge>
                          <span>{kept.note}</span>
                        </div>
                      ))}
                    </div>
                  ) : null}
                </div>
              </div>
            ))}
          </div>
        )}

        <details className="sub-panel">
          <summary>{t("profile.editor.advancedTitle")}</summary>
          <p className="muted">{t("profile.editor.advancedHint")}</p>
          <Field label={t("profile.editor.educationLabel")}>
            <textarea
              className="mono"
              value={educationJson}
              onChange={(event) => setEducationJson(event.target.value)}
              rows={4}
              data-testid="profile-education-json"
            />
          </Field>
          <Field label={t("profile.editor.workLabel")}>
            <textarea
              className="mono"
              value={workJson}
              onChange={(event) => setWorkJson(event.target.value)}
              rows={4}
              data-testid="profile-work-json"
            />
          </Field>
          <Field label={t("profile.editor.goalsLabel")}>
            <textarea
              className="mono"
              value={goalsJson}
              onChange={(event) => setGoalsJson(event.target.value)}
              rows={4}
              data-testid="profile-goals-json"
            />
          </Field>
        </details>

        <div className="row-actions">
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void saveRevision()}
            disabled={saving || !selectedProfileId}
            data-testid="profile-save-revision-button"
          >
            {saving ? t("profile.editor.savingDraft") : t("profile.editor.saveDraft")}
          </button>
          {baseRevision && baseRevision.status === "draft" ? (
            <button
              type="button"
              className="btn"
              onClick={() => void confirmRevision(baseRevision)}
              disabled={confirmingId === baseRevision.id}
              data-testid="profile-editor-confirm-button"
            >
              {confirmingId === baseRevision.id
                ? t("common.submitting")
                : t("profile.editor.confirmDraft")}
            </button>
          ) : null}
          {baseRevision && baseRevision.status === "confirmed" ? (
            <button
              type="button"
              className="btn"
              onClick={() =>
                assignForGap({
                  id: baseRevision.id,
                  version: baseRevision.version,
                  status: baseRevision.status,
                })
              }
              data-testid="profile-editor-gap-button"
            >
              {t("profile.editor.useForGap")}
            </button>
          ) : null}
        </div>
      </Panel>

      {selectedRevision ? (
        <Panel
          title={t("profile.revisionDetailTitle", { version: selectedRevision.version })}
          description={t("profile.revisionDetailDescription")}
          testId="revision-detail-panel"
        >
          <dl className="kv-grid">
            <div>
              <dt>{t("profile.headlineLabel")}</dt>
              <dd>{selectedRevision.headline ?? t("common.dash")}</dd>
            </div>
            <div>
              <dt>{t("profile.summaryLabel")}</dt>
              <dd>{selectedRevision.summary ?? t("common.dash")}</dd>
            </div>
            <div>
              <dt>{t("profile.changeSummaryLabel")}</dt>
              <dd>{selectedRevision.change_summary ?? t("common.dash")}</dd>
            </div>
            <div>
              <dt>{t("snapshots.colStatus")}</dt>
              <dd>
                <Badge tone={selectedRevision.status === "confirmed" ? "ok" : "neutral"}>
                  {enumLabel("profileRevisionStatus", selectedRevision.status)}
                </Badge>
              </dd>
            </div>
            <div>
              <dt>{t("snapshots.colCreatedAt")}</dt>
              <dd>{formatInstant(selectedRevision.created_at)}</dd>
            </div>
          </dl>
          <p className="muted">
            {t("profile.fingerprintLabel", { value: shortSha(selectedRevision.content_fingerprint) })}
          </p>
          <details className="sub-panel">
            <summary>{t("profile.techContentLabel")}</summary>
            <pre className="code-block">{JSON.stringify(selectedRevision, null, 2)}</pre>
          </details>
          {selectedRevision.status === "draft" ? (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => void confirmRevision(selectedRevision)}
              disabled={confirmingId === selectedRevision.id}
              data-testid="revision-confirm-button"
            >
              {confirmingId === selectedRevision.id
                ? t("common.submitting")
                : t("profile.confirmRevision")}
            </button>
          ) : null}
          {selectedRevision.status === "confirmed" ? (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() =>
                assignForGap({
                  id: selectedRevision.id,
                  version: selectedRevision.version,
                  status: selectedRevision.status,
                })
              }
              data-testid="revision-gap-button"
            >
              {t("profile.editor.useForGap")}
            </button>
          ) : null}
        </Panel>
      ) : null}
    </div>
  );
}