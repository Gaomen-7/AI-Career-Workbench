"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ApiError,
  careerPackApi,
  exportResumeMarkdown,
  resumeApi,
  shortSha,
  type CareerPackDetail,
  type ResumeContent,
  type ResumeDetail,
  type ResumeEducationEntry,
  type ResumeExperienceEntry,
  type ResumeSkillCandidate,
  type ResumeSkillEntry,
  type ResumeSourceRef,
  type ResumeSummary,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Notice, Panel, type BadgeTone } from "@/components/ui";
import { enumLabel, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";
import type { WorkbenchTabProps } from "@/lib/workbench";

function cloneContent(content: ResumeContent): ResumeContent {
  return JSON.parse(JSON.stringify(content)) as ResumeContent;
}

function statusTone(status: string): BadgeTone {
  switch (status) {
    case "confirmed":
      return "ok";
    case "draft":
      return "warn";
    default:
      return "neutral";
  }
}

function OriginBadge({ origin }: { origin: string }) {
  const label =
    origin === "existing_claim"
      ? t("resume.originExistingClaim")
      : origin === "user_edited_unverified"
        ? t("resume.originUserEditedUnverified")
        : origin === "profile_declared"
          ? t("resume.originProfileDeclared")
          : origin === "profile_evidence"
            ? t("resume.originProfileEvidence")
            : origin === "profile_work"
              ? t("resume.originProfileWork")
              : origin === "profile_education"
                ? t("resume.originProfileEducation")
                : t("resume.originUserDeclared");
  const tone: BadgeTone =
    origin === "existing_claim" || origin === "profile_declared" || origin.startsWith("profile_")
      ? "info"
      : origin === "user_edited_unverified"
        ? "warn"
        : "user";
  return <Badge tone={tone}>{label}</Badge>;
}

function KindBadge({ kind }: { kind: string }) {
  const label =
    kind === "work"
      ? t("resume.kindWork")
      : kind === "project"
        ? t("resume.kindProject")
        : t("resume.kindSelfDeclared");
  return <Badge tone="neutral">{label}</Badge>;
}

function BlockedReasonText({ reason }: { reason: string }) {
  return (
    <>
      {reason === "not_supported_by_declaration"
        ? t("resume.reasonNotSupported")
        : enumLabel("gapItemKind", reason)}
    </>
  );
}

function PeriodText({
  start,
  end,
  isCurrent,
}: {
  start: string | null;
  end: string | null;
  isCurrent: boolean;
}) {
  const text = isCurrent
    ? start
      ? t("resume.rangeOpen", { start })
      : t("resume.rangeCurrent")
    : start && end
      ? t("resume.rangeBoth", { start, end })
      : (start ?? end ?? "");
  if (!text) return null;
  return <p className="muted">{text}</p>;
}

function sourceRefKey(ref: ResumeSourceRef | null): string {
  return ref ? `${ref.ref_type}:${ref.ref_id}` : "";
}

function levelText(value: number | null): string {
  return value === null || value === undefined ? t("resume.levelUnrated") : String(value);
}

function newEmptyExperience(): ResumeExperienceEntry {
  return {
    kind: "self_declared",
    organization: null,
    role_title: null,
    start_date: null,
    end_date: null,
    is_current: false,
    description: null,
    highlights: [],
    source_ref: null,
    user_declared: true,
  };
}

function newEmptyEducation(): ResumeEducationEntry {
  return {
    institution: "",
    degree: null,
    field_of_study: null,
    start_date: null,
    end_date: null,
    is_current: false,
    description: null,
    highlights: [],
    source_ref: null,
    user_declared: true,
  };
}

function ExperienceFields({
  entry,
  index,
  count,
  editable,
  onChange,
  onMove,
  onRemove,
}: {
  entry: ResumeExperienceEntry;
  index: number;
  count: number;
  editable: boolean;
  onChange: (patch: Partial<ResumeExperienceEntry>) => void;
  onMove: (delta: number) => void;
  onRemove: () => void;
}) {
  const sourced = entry.source_ref !== null;
  function updateHighlight(hIndex: number, value: string) {
    const next = [...entry.highlights];
    next[hIndex] = value;
    onChange({ highlights: next });
  }
  return (
    <div
      className="sub-panel"
      data-testid={"resume-experience-" + index}
      data-source-user-declared={entry.user_declared ? "true" : "false"}
    >
      <div className="meta-row">
        <strong>{t("resume.experiencesTitle")}</strong>
        {sourced ? (
          <OriginBadge
            origin={
              entry.source_ref?.ref_type === "work_experience_record"
                ? "profile_work"
                : "profile_evidence"
            }
          />
        ) : (
          <Badge tone="user">{t("resume.selfDeclaredTag")}</Badge>
        )}
        <KindBadge kind={entry.kind} />
      </div>
      <div className="form-grid form-grid-2">
        <label className="field">
          <span className="field-label">{t("resume.org")}</span>
          <input
            type="text"
            value={entry.organization ?? ""}
            disabled={!editable}
            onChange={(event) => onChange({ organization: event.target.value })}
            data-testid={"resume-experience-org-" + index}
          />
        </label>
        <label className="field">
          <span className="field-label">{t("resume.roleTitle")}</span>
          <input
            type="text"
            value={entry.role_title ?? ""}
            disabled={!editable}
            onChange={(event) => onChange({ role_title: event.target.value })}
            data-testid={"resume-experience-role-" + index}
          />
        </label>
        <label className="field">
          <span className="field-label">{t("resume.startDate")}</span>
          <input
            type="text"
            value={entry.start_date ?? ""}
            placeholder={t("resume.datePlaceholder")}
            disabled={!editable}
            onChange={(event) => onChange({ start_date: event.target.value })}
            data-testid={"resume-experience-start-" + index}
          />
        </label>
        <label className="field">
          <span className="field-label">{t("resume.endDate")}</span>
          <input
            type="text"
            value={entry.end_date ?? ""}
            placeholder={t("resume.datePlaceholder")}
            disabled={!editable || entry.is_current}
            onChange={(event) => onChange({ end_date: event.target.value })}
            data-testid={"resume-experience-end-" + index}
          />
        </label>
      </div>
      <label className="checkbox-row">
        <input
          type="checkbox"
          checked={entry.is_current}
          disabled={!editable}
          onChange={(event) =>
            onChange(
              event.target.checked
                ? { is_current: true, end_date: null }
                : { is_current: false },
            )
          }
          data-testid={"resume-experience-current-" + index}
        />
        <span>{t("resume.current")}</span>
      </label>
      <label className="field">
        <span className="field-label">{t("resume.description")}</span>
        <textarea
          rows={3}
          value={entry.description ?? ""}
          disabled={!editable}
          onChange={(event) => onChange({ description: event.target.value })}
          data-testid={"resume-experience-desc-" + index}
        />
      </label>
      <div className="field">
        <span className="field-label">{t("resume.highlights")}</span>
        {entry.highlights.map((item, hIndex) => (
          <div key={hIndex} className="inline-form">
            <input
              type="text"
              value={item}
              placeholder={t("resume.highlightPlaceholder")}
              disabled={!editable}
              onChange={(event) => updateHighlight(hIndex, event.target.value)}
              data-testid={`resume-experience-highlight-${index}-${hIndex}`}
            />
            {editable ? (
              <button
                type="button"
                className="btn btn-small"
                onClick={() =>
                  onChange({ highlights: entry.highlights.filter((_, i) => i !== hIndex) })
                }
                data-testid={`resume-experience-highlight-remove-${index}-${hIndex}`}
              >
                {t("resume.removeItem")}
              </button>
            ) : null}
          </div>
        ))}
        {editable ? (
          <div className="row-actions">
            <button
              type="button"
              className="btn btn-small"
              onClick={() => onChange({ highlights: [...entry.highlights, ""] })}
              data-testid={"resume-experience-highlight-add-" + index}
            >
              {t("resume.addHighlight")}
            </button>
          </div>
        ) : null}
      </div>
      {editable ? (
        <div className="row-actions">
          <button
            type="button"
            className="btn btn-small"
            onClick={() => onMove(-1)}
            disabled={index === 0}
            data-testid={"resume-experience-up-" + index}
          >
            {t("resume.moveUp")}
          </button>
          <button
            type="button"
            className="btn btn-small"
            onClick={() => onMove(1)}
            disabled={index === count - 1}
            data-testid={"resume-experience-down-" + index}
          >
            {t("resume.moveDown")}
          </button>
          <button
            type="button"
            className="btn btn-small"
            onClick={onRemove}
            data-testid={"resume-experience-remove-" + index}
          >
            {t("resume.removeItem")}
          </button>
        </div>
      ) : null}
    </div>
  );
}

function EducationFields({
  entry,
  index,
  count,
  editable,
  onChange,
  onMove,
  onRemove,
}: {
  entry: ResumeEducationEntry;
  index: number;
  count: number;
  editable: boolean;
  onChange: (patch: Partial<ResumeEducationEntry>) => void;
  onMove: (delta: number) => void;
  onRemove: () => void;
}) {
  const sourced = entry.source_ref !== null;
  function updateHighlight(hIndex: number, value: string) {
    const next = [...entry.highlights];
    next[hIndex] = value;
    onChange({ highlights: next });
  }
  return (
    <div
      className="sub-panel"
      data-testid={"resume-education-" + index}
      data-source-user-declared={entry.user_declared ? "true" : "false"}
    >
      <div className="meta-row">
        <strong>{t("resume.educationTitle")}</strong>
        {sourced ? (
          <OriginBadge origin="profile_education" />
        ) : (
          <Badge tone="user">{t("resume.selfDeclaredTag")}</Badge>
        )}
      </div>
      <div className="form-grid form-grid-2">
        <label className="field">
          <span className="field-label">{t("resume.institution")}</span>
          <input
            type="text"
            value={entry.institution}
            disabled={!editable}
            onChange={(event) => onChange({ institution: event.target.value })}
            data-testid={"resume-education-institution-" + index}
          />
        </label>
        <label className="field">
          <span className="field-label">{t("resume.degree")}</span>
          <input
            type="text"
            value={entry.degree ?? ""}
            disabled={!editable}
            onChange={(event) => onChange({ degree: event.target.value })}
            data-testid={"resume-education-degree-" + index}
          />
        </label>
        <label className="field">
          <span className="field-label">{t("resume.field")}</span>
          <input
            type="text"
            value={entry.field_of_study ?? ""}
            disabled={!editable}
            onChange={(event) => onChange({ field_of_study: event.target.value })}
            data-testid={"resume-education-field-" + index}
          />
        </label>
        <label className="field">
          <span className="field-label">{t("resume.startDate")}</span>
          <input
            type="text"
            value={entry.start_date ?? ""}
            placeholder={t("resume.datePlaceholder")}
            disabled={!editable}
            onChange={(event) => onChange({ start_date: event.target.value })}
            data-testid={"resume-education-start-" + index}
          />
        </label>
        <label className="field">
          <span className="field-label">{t("resume.endDate")}</span>
          <input
            type="text"
            value={entry.end_date ?? ""}
            placeholder={t("resume.datePlaceholder")}
            disabled={!editable || entry.is_current}
            onChange={(event) => onChange({ end_date: event.target.value })}
            data-testid={"resume-education-end-" + index}
          />
        </label>
      </div>
      <label className="checkbox-row">
        <input
          type="checkbox"
          checked={entry.is_current}
          disabled={!editable}
          onChange={(event) =>
            onChange(
              event.target.checked
                ? { is_current: true, end_date: null }
                : { is_current: false },
            )
          }
          data-testid={"resume-education-current-" + index}
        />
        <span>{t("resume.current")}</span>
      </label>
      <label className="field">
        <span className="field-label">{t("resume.description")}</span>
        <textarea
          rows={2}
          value={entry.description ?? ""}
          disabled={!editable}
          onChange={(event) => onChange({ description: event.target.value })}
          data-testid={"resume-education-desc-" + index}
        />
      </label>
      <div className="field">
        <span className="field-label">{t("resume.highlights")}</span>
        {entry.highlights.map((item, hIndex) => (
          <div key={hIndex} className="inline-form">
            <input
              type="text"
              value={item}
              placeholder={t("resume.highlightPlaceholder")}
              disabled={!editable}
              onChange={(event) => updateHighlight(hIndex, event.target.value)}
              data-testid={`resume-education-highlight-${index}-${hIndex}`}
            />
            {editable ? (
              <button
                type="button"
                className="btn btn-small"
                onClick={() =>
                  onChange({ highlights: entry.highlights.filter((_, i) => i !== hIndex) })
                }
                data-testid={`resume-education-highlight-remove-${index}-${hIndex}`}
              >
                {t("resume.removeItem")}
              </button>
            ) : null}
          </div>
        ))}
        {editable ? (
          <div className="row-actions">
            <button
              type="button"
              className="btn btn-small"
              onClick={() => onChange({ highlights: [...entry.highlights, ""] })}
              data-testid={"resume-education-highlight-add-" + index}
            >
              {t("resume.addHighlight")}
            </button>
          </div>
        ) : null}
      </div>
      {editable ? (
        <div className="row-actions">
          <button
            type="button"
            className="btn btn-small"
            onClick={() => onMove(-1)}
            disabled={index === 0}
            data-testid={"resume-education-up-" + index}
          >
            {t("resume.moveUp")}
          </button>
          <button
            type="button"
            className="btn btn-small"
            onClick={() => onMove(1)}
            disabled={index === count - 1}
            data-testid={"resume-education-down-" + index}
          >
            {t("resume.moveDown")}
          </button>
          <button
            type="button"
            className="btn btn-small"
            onClick={onRemove}
            data-testid={"resume-education-remove-" + index}
          >
            {t("resume.removeItem")}
          </button>
        </div>
      ) : null}
    </div>
  );
}

function ResumePreview({ content }: { content: ResumeContent }) {
  const basics = content.basics;
  const contact = [
    basics.email,
    basics.phone,
    basics.location,
    ...basics.links,
  ]
    .map((item) => (item ?? "").trim())
    .filter((item) => item.length > 0);
  const hasContent =
    Boolean((content.summary ?? "").trim()) ||
    content.skills.length > 0 ||
    content.experiences.length > 0 ||
    content.education.length > 0;
  return (
    <div className="sub-panel" data-testid="resume-preview">
      <h3>{t("resume.previewTitle")}</h3>
      <p className="muted">{t("resume.previewNote")}</p>
      {!hasContent ? <EmptyState>{t("resume.previewEmpty")}</EmptyState> : null}
      <div className="resume-sheet" data-testid="resume-preview-sheet">
        <h1 data-testid="resume-preview-name">{basics.full_name || " "}</h1>
        {contact.length > 0 ? (
          <p className="resume-contact" data-testid="resume-preview-contact">
            {[basics.email, basics.phone, basics.location, ...basics.links]
              .filter(Boolean)
              .join(" ｜ ")}
          </p>
        ) : null}
        {content.headline ? <p data-testid="resume-preview-headline">{content.headline}</p> : null}
        {content.target_role ? (
          <p data-testid="resume-preview-target">
            {t("resume.previewTarget", { value: content.target_role })}
          </p>
        ) : null}
        {content.summary ? (
          <section data-testid="resume-preview-summary">
            <h2>{t("resume.previewSummary")}</h2>
            <p style={{ whiteSpace: "pre-wrap" }}>{content.summary}</p>
          </section>
        ) : null}
        {content.skills.length > 0 ? (
          <section data-testid="resume-preview-skills">
            <h2>{t("resume.previewSkills")}</h2>
            <ul>
              {content.skills.map((skill, index) => (
                <li key={index}>{skill.name}</li>
              ))}
            </ul>
          </section>
        ) : null}
        {content.experiences.length > 0 ? (
          <section data-testid="resume-preview-experiences">
            <h2>{t("resume.previewExperiences")}</h2>
            {content.experiences.map((entry, index) => (
              <div key={index} className="resume-entry">
                <h3>
                  {[entry.role_title, entry.organization].filter(Boolean).join(" · ") ||
                    t("resume.kindSelfDeclared")}
                </h3>
                <PeriodText
                  start={entry.start_date}
                  end={entry.end_date}
                  isCurrent={entry.is_current}
                />
                {entry.description ? (
                  <p style={{ whiteSpace: "pre-wrap" }}>{entry.description}</p>
                ) : null}
                {entry.highlights.filter((item) => item.trim()).length > 0 ? (
                  <ul>
                    {entry.highlights
                      .filter((item) => item.trim())
                      .map((item, hIndex) => (
                        <li key={hIndex}>{item}</li>
                      ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </section>
        ) : null}
        {content.education.length > 0 ? (
          <section data-testid="resume-preview-education">
            <h2>{t("resume.previewEducation")}</h2>
            {content.education.map((entry, index) => (
              <div key={index} className="resume-entry">
                <h3>{entry.institution}</h3>
                {[entry.degree, entry.field_of_study].filter(Boolean).length > 0 ? (
                  <p>{[entry.degree, entry.field_of_study].filter(Boolean).join(" · ")}</p>
                ) : null}
                <PeriodText
                  start={entry.start_date}
                  end={entry.end_date}
                  isCurrent={entry.is_current}
                />
                {entry.description ? (
                  <p style={{ whiteSpace: "pre-wrap" }}>{entry.description}</p>
                ) : null}
                {entry.highlights.filter((item) => item.trim()).length > 0 ? (
                  <ul>
                    {entry.highlights
                      .filter((item) => item.trim())
                      .map((item, hIndex) => (
                        <li key={hIndex}>{item}</li>
                      ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </section>
        ) : null}
      </div>
    </div>
  );
}

export default function ResumeTab({ selection, onNavigate }: Omit<WorkbenchTabProps, "onSelect">) {
  const packId = selection.resumePackId;
  const [pack, setPack] = useState<CareerPackDetail | null>(null);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [detail, setDetail] = useState<ResumeDetail | null>(null);
  const [content, setContent] = useState<ResumeContent | null>(null);
  const [baseline, setBaseline] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingResumeId, setLoadingResumeId] = useState("");

  const [busy, setBusy] = useState<"" | "generate" | "save" | "confirm" | "export" | "print">("");
  const actionLock = useRef(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [skillDraft, setSkillDraft] = useState("");
  const [linkDraft, setLinkDraft] = useState("");
  const [exported, setExported] = useState<{ filename: string; markdown: string } | null>(null);

  const applyError = useCallback((err: unknown) => {
    setError(formatApiError(err));
    if (!(err instanceof ApiError)) return;
    switch (err.code) {
      case "resume_stale":
        setHint(t("resume.errorStale"));
        break;
      case "resume_not_confirmed":
        setHint(t("resume.errorNotConfirmed"));
        break;
      case "resume_superseded":
        setHint(t("resume.errorSuperseded"));
        break;
      case "resume_not_found":
        setHint(t("resume.errorNotFound"));
        break;
      case "career_pack_not_confirmed":
        setHint(t("resume.errorPackNotConfirmed"));
        break;
      case "career_pack_stale":
        setHint(t("resume.errorPackStale"));
        break;
      case "career_pack_superseded":
        setHint(t("resume.errorPackSuperseded"));
        break;
      case "version_conflict":
        setHint(t("resume.errorVersionConflict"));
        break;
      case "validation_error":
        setHint(t("resume.errorValidation"));
        break;
      case "invalid_state_transition":
        setHint(t("resume.errorInvalidState"));
        break;
      case "resume_integrity_error":
      case "career_pack_integrity_error":
        setHint(t("resume.errorIntegrity"));
        break;
      case "idempotency_conflict":
        setHint(t("resume.errorIdempotencyConflict"));
        break;
      default:
        break;
    }
  }, []);

  const dirty = useMemo(() => {
    if (!content || !baseline) return false;
    return JSON.stringify(content) !== baseline;
  }, [content, baseline]);

  useEffect(() => {
    if (!dirty) return;
    const handler = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [dirty]);

  const applyDetail = useCallback((next: ResumeDetail) => {
    setDetail(next);
    const copy = cloneContent(next.content);
    setContent(copy);
    setBaseline(JSON.stringify(copy));
    setExported(null);
  }, []);

  const loadResumeDetail = useCallback(
    async (resumeId: string) => {
      setLoadingResumeId(resumeId);
      try {
        const result = await resumeApi.getResume(resumeId, true);
        applyDetail(result);
      } catch (err) {
        applyError(err);
        setDetail(null);
        setContent(null);
        setBaseline("");
      } finally {
        setLoadingResumeId("");
      }
    },
    [applyDetail, applyError],
  );

  const refreshList = useCallback(
    async (targetPackId: string | null) => {
      const result = await resumeApi.listResumes(targetPackId ? { careerPackId: targetPackId } : {});
      const sorted = [...result.items].sort((a, b) => b.version - a.version);
      setResumes(sorted);
      return sorted;
    },
    [],
  );

  useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(() => {
      async function run() {
        setError(null);
        setHint(null);
        setNotice(null);
        setExported(null);
        setLoading(true);
        try {
          let currentPack: CareerPackDetail | null = null;
          if (packId) {
            try {
              currentPack = await careerPackApi.getCareerPack(packId, true);
            } catch (err) {
              if (!cancelled) applyError(err);
            }
          }
          if (cancelled) return;
          setPack(currentPack);
          const sorted = await refreshList(packId);
          if (cancelled) return;
          if (sorted.length > 0) {
            const preferred =
              sorted.find((item) => item.status === "draft") ??
              sorted.find((item) => item.status === "confirmed") ??
              sorted[0];
            await loadResumeDetail(preferred.id);
          } else {
            setDetail(null);
            setContent(null);
            setBaseline("");
          }
        } catch (err) {
          if (!cancelled) {
            applyError(err);
            setResumes([]);
            setDetail(null);
          }
        } finally {
          if (!cancelled) setLoading(false);
        }
      }
      void run();
    }, 0);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [packId, refreshList, loadResumeDetail, applyError]);

  const packFresh = pack?.freshness ? pack.freshness.matches_current_inputs : false;
  const packReady = Boolean(pack && pack.status === "confirmed" && packFresh);
  const detailFresh = detail?.freshness ? detail.freshness.matches_current_inputs : false;
  const editable = detail?.status === "draft";

  const selectedSkillKeys = useMemo(
    () => new Set((content?.skills ?? []).map((item) => sourceRefKey(item.source_ref))),
    [content],
  );
  const selectedExperienceKeys = useMemo(
    () => new Set((content?.experiences ?? []).map((item) => sourceRefKey(item.source_ref))),
    [content],
  );
  const selectedEducationKeys = useMemo(
    () => new Set((content?.education ?? []).map((item) => sourceRefKey(item.source_ref))),
    [content],
  );

  const userDeclaredSummary = useMemo(() => {
    if (!content) return [] as string[];
    const names: string[] = [];
    for (const skill of content.skills) {
      if (skill.user_declared) names.push(skill.name);
    }
    for (const entry of content.experiences) {
      if (entry.user_declared) {
        names.push([entry.role_title, entry.organization].filter(Boolean).join(" · ") || t("resume.kindSelfDeclared"));
      }
    }
    for (const entry of content.education) {
      if (entry.user_declared) names.push(entry.institution);
    }
    return names;
  }, [content]);

  function patchContent(updater: (current: ResumeContent) => ResumeContent) {
    setContent((current) => (current ? updater(current) : current));
  }

  function selectResume(resumeId: string) {
    if (detail && detail.id !== resumeId) {
      if (dirty && !window.confirm(t("resume.unsavedConfirm"))) return;
    }
    setError(null);
    setHint(null);
    setNotice(null);
    void loadResumeDetail(resumeId);
  }

  async function generateResume() {
    if (!packId || actionLock.current) return;
    actionLock.current = true;
    setBusy("generate");
    setError(null);
    setHint(null);
    setNotice(null);
    try {
      const created = await resumeApi.generateResume(packId);
      applyDetail(created);
      setNotice(t("resume.generated", { version: created.version }));
      await refreshList(packId);
    } catch (err) {
      applyError(err);
    } finally {
      setBusy("");
      actionLock.current = false;
    }
  }

  async function saveResume() {
    if (!detail || !content || detail.status !== "draft" || actionLock.current) return;
    if (!dirty) {
      setNotice(t("resume.saveNoChanges"));
      return;
    }
    const payload = cloneContent(content);
    payload.skills = payload.skills.map((skill) => ({ ...skill, name: skill.name.trim() }));
    if (payload.skills.some((skill) => !skill.name)) {
      setHint(t("resume.errorValidation"));
      return;
    }
    payload.experiences = payload.experiences.map((entry) => ({
      ...entry,
      highlights: entry.highlights.map((item) => item.trim()).filter(Boolean),
      end_date: entry.is_current ? null : entry.end_date,
    }));
    payload.education = payload.education.map((entry) => ({
      ...entry,
      institution: entry.institution.trim(),
      highlights: entry.highlights.map((item) => item.trim()).filter(Boolean),
      end_date: entry.is_current ? null : entry.end_date,
    }));
    if (payload.education.some((entry) => !entry.institution)) {
      setHint(t("resume.errorValidation"));
      return;
    }
    actionLock.current = true;
    setBusy("save");
    setError(null);
    setHint(null);
    setNotice(null);
    try {
      const updated = await resumeApi.updateResume(detail.id, {
        expected_updated_at: detail.updated_at,
        content: payload,
      });
      applyDetail(updated);
      setNotice(t("resume.saved", { version: updated.version }));
      if (packId) await refreshList(packId);
    } catch (err) {
      applyError(err);
      if (err instanceof ApiError && err.code === "version_conflict") {
        try {
          const latest = await resumeApi.getResume(detail.id, true);
          applyDetail(latest);
        } catch {
          // keep the conflict message; user can refresh manually
        }
      }
    } finally {
      setBusy("");
      actionLock.current = false;
    }
  }

  async function confirmResumeAction() {
    if (!detail || detail.status !== "draft" || actionLock.current) return;
    actionLock.current = true;
    setBusy("confirm");
    setError(null);
    setHint(null);
    setNotice(null);
    try {
      const confirmed = await resumeApi.confirmResume(detail.id);
      applyDetail(confirmed);
      setNotice(t("resume.confirmSuccess", { version: confirmed.version }));
      if (packId) await refreshList(packId);
    } catch (err) {
      applyError(err);
    } finally {
      setBusy("");
      actionLock.current = false;
    }
  }

  async function downloadMarkdown() {
    if (!detail || detail.status !== "confirmed" || actionLock.current) return;
    actionLock.current = true;
    setBusy("export");
    setError(null);
    setHint(null);
    setNotice(null);
    try {
      const result = await exportResumeMarkdown(detail.id);
      setExported(result);
      setNotice(t("resume.exportSuccess", { filename: result.filename }));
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

  function openPrintView() {
    if (!detail || detail.status !== "confirmed" || actionLock.current) return;
    setError(null);
    setHint(null);
    setNotice(null);
    const opened = window.open(`/resume-print?id=${encodeURIComponent(detail.id)}`, "_blank");
    if (opened) {
      setNotice(t("resume.printOpened"));
    } else {
      setHint(t("resume.printOpened"));
    }
  }

  function addSkillCandidate(candidate: ResumeSkillCandidate) {
    patchContent((current) => ({
      ...current,
      skills: [
        ...current.skills,
        { name: candidate.name, source_ref: candidate.source_ref, user_declared: false },
      ],
    }));
  }

  function addSelfSkill() {
    const name = skillDraft.trim();
    if (!name) {
      setHint(t("resume.addSelfSkillMissing"));
      return;
    }
    patchContent((current) => ({
      ...current,
      skills: [...current.skills, { name, source_ref: null, user_declared: true }],
    }));
    setSkillDraft("");
    setHint(null);
  }

  function moveSkill(index: number, delta: number) {
    patchContent((current) => {
      const next = [...current.skills];
      const target = index + delta;
      if (target < 0 || target >= next.length) return current;
      const [item] = next.splice(index, 1);
      next.splice(target, 0, item);
      return { ...current, skills: next };
    });
  }

  function moveExperience(index: number, delta: number) {
    patchContent((current) => {
      const next = [...current.experiences];
      const target = index + delta;
      if (target < 0 || target >= next.length) return current;
      const [item] = next.splice(index, 1);
      next.splice(target, 0, item);
      return { ...current, experiences: next };
    });
  }

  function moveEducation(index: number, delta: number) {
    patchContent((current) => {
      const next = [...current.education];
      const target = index + delta;
      if (target < 0 || target >= next.length) return current;
      const [item] = next.splice(index, 1);
      next.splice(target, 0, item);
      return { ...current, education: next };
    });
  }

  function addLink() {
    const value = linkDraft.trim();
    if (!value) return;
    patchContent((current) => {
      if (current.basics.links.length >= 5 || current.basics.links.includes(value)) return current;
      return { ...current, basics: { ...current.basics, links: [...current.basics.links, value] } };
    });
    setLinkDraft("");
  }

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {hint ? <Notice tone="warn">{hint}</Notice> : null}
      {notice ? <Notice tone="ok">{notice}</Notice> : null}

      <Panel
        title={t("resume.contextTitle")}
        description={t("resume.boundaryNote")}
        testId="resume-context-panel"
      >
        {!packId ? (
          <div data-testid="resume-empty">
            <EmptyState>{t("resume.noPackHint")}</EmptyState>
            <div className="row-actions">
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => onNavigate("careerPack")}
                data-testid="resume-go-career-pack-button"
              >
                {t("resume.goCareerPack")}
              </button>
            </div>
          </div>
        ) : (
          <>
            {loading && !pack ? <p className="muted">{t("common.loading")}</p> : null}
            {pack ? (
              <>
                <div className="meta-row">
                  <Badge tone={statusTone(pack.status)}>
                    {t("resume.packLabel", {
                      version: pack.version,
                      status: enumLabel("careerPackStatus", pack.status),
                    })}
                  </Badge>
                  {pack.freshness ? (
                    packFresh ? (
                      <Badge tone="ok">{t("resume.freshOk")}</Badge>
                    ) : (
                      <Badge tone="danger">{t("resume.staleTitle")}</Badge>
                    )
                  ) : null}
                  <span>
                    {t("resume.targetRoleLabel", {
                      title:
                        detail && detail.career_pack_id === pack.id && detail.source.job_title
                          ? detail.source.job_title
                          : shortSha(pack.id),
                    })}
                  </span>
                </div>
                {pack.status !== "confirmed" ? (
                  <Notice tone="warn">{t("resume.packNotReady")}</Notice>
                ) : !packFresh ? (
                  <Notice tone="warn">{t("resume.packStale")}</Notice>
                ) : null}
                <div className="row-actions">
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => void generateResume()}
                    disabled={!packReady || busy !== ""}
                    data-testid="resume-generate-button"
                  >
                    {busy === "generate" ? t("resume.generating") : t("resume.generateButton")}
                  </button>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => {
                      void refreshList(packId).then((items) => {
                        const current = items.find((item) => item.id === detail?.id);
                        if (current || !detail) return;
                        setDetail(null);
                        setContent(null);
                        setBaseline("");
                      });
                    }}
                    disabled={loading}
                    data-testid="resume-refresh-button"
                  >
                    {t("resume.refresh")}
                  </button>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => onNavigate("careerPack")}
                    data-testid="resume-back-career-pack-button"
                  >
                    {t("resume.goCareerPack")}
                  </button>
                </div>
              </>
            ) : !loading ? (
              <Notice tone="warn">{t("resume.errorPackStale")}</Notice>
            ) : null}
          </>
        )}
      </Panel>

      {resumes.length > 0 ? (
        <Panel
          title={
            packId
              ? t("resume.listTitle", { count: resumes.length })
              : t("resume.allResumesTitle")
          }
          description={packId ? t("resume.historyHint") : t("resume.allResumesHint")}
          testId="resume-history-panel"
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
              {resumes.map((item) => (
                <tr
                  key={item.id}
                  data-testid={"resume-row-" + item.version}
                  data-resume-id={item.id}
                  data-resume-status={item.status}
                >
                  <td>{t("common.versionTag", { n: item.version })}</td>
                  <td>
                    <Badge tone={statusTone(item.status)}>
                      {enumLabel("resumeStatus", item.status)}
                    </Badge>
                  </td>
                  <td>{formatInstant(item.created_at)}</td>
                  <td>
                    <button
                      type="button"
                      className={"btn btn-small" + (detail?.id === item.id ? " btn-primary" : "")}
                      onClick={() => selectResume(item.id)}
                      disabled={loadingResumeId === item.id}
                      data-resume-id={item.id}
                      data-testid={"resume-view-" + item.version}
                    >
                      {t("resume.viewVersion")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      ) : packId && !loading ? (
        <Panel title={t("resume.listTitle", { count: 0 })} testId="resume-history-panel">
          <EmptyState>{t("resume.historyEmpty")}</EmptyState>
        </Panel>
      ) : null}

      {detail && content ? (
        <>
          <Panel
            title={t("resume.detailTitle", { version: detail.version })}
            testId="resume-detail-panel"
          >
            <div className="meta-row">
              <Badge tone={statusTone(detail.status)}>
                {enumLabel("resumeStatus", detail.status)}
              </Badge>
              <span>{t("resume.packLabel", {
                version: detail.source.career_pack_version,
                status: detail.source.job_title ?? shortSha(detail.career_pack_id),
              })}</span>
              <span>{t("careerPack.templateVersionLabel", { value: detail.template_version })}</span>
              <span>{t("careerPack.ruleVersionLabel", { value: detail.rule_version })}</span>
              <span>{t("careerPack.createdAtLabel", { value: formatInstant(detail.created_at) })}</span>
              {detail.confirmed_at ? (
                <span>{t("careerPack.confirmedAtLabel", { value: formatInstant(detail.confirmed_at) })}</span>
              ) : null}
              {dirty ? <Badge tone="warn">{t("resume.dirtyBadge")}</Badge> : null}
            </div>

            {detail.freshness ? (
              detailFresh ? (
                <Notice tone="ok">{t("resume.freshOk")}</Notice>
              ) : (
                <Notice tone="warn">
                  <div>{t("resume.staleTitle")}</div>
                  <div className="meta-row">
                    <span>{t("resume.changedInputsTitle")}</span>
                    {detail.freshness.changed_inputs.map((code) => (
                      <Badge key={code} tone="danger">
                        {enumLabel("freshnessInput", code)}
                      </Badge>
                    ))}
                  </div>
                  {detail.status === "draft" ? <p>{t("resume.staleConfirmHint")}</p> : null}
                  {detail.status === "confirmed" ? <p>{t("resume.staleExportHint")}</p> : null}
                </Notice>
              )
            ) : null}
            {detail.status === "draft" ? <Notice tone="info">{t("resume.statusDraftHint")}</Notice> : null}
            {detail.status === "confirmed" ? (
              <Notice tone="info">{t("resume.statusConfirmedHint")}</Notice>
            ) : null}
            {detail.status === "superseded" ? (
              <Notice tone="warn">{t("resume.statusSupersededHint")}</Notice>
            ) : null}

            <div className="sub-panel" data-testid="resume-materials-panel">
              <h3>{t("resume.materialsTitle")}</h3>
              <p className="muted">{t("resume.materialsDescription")}</p>
              <div className="form-grid form-grid-2">
                <div className="sub-panel">
                  <h4>{t("resume.skillCandidates")}</h4>
                  {detail.candidates.skills.length === 0 ? (
                    <p className="muted">{t("resume.skillCandidatesEmpty")}</p>
                  ) : (
                    <div className="list-stack">
                      {detail.candidates.skills.map((candidate) => {
                        const picked = selectedSkillKeys.has(sourceRefKey(candidate.source_ref));
                        return (
                          <div
                            key={candidate.candidate_key}
                            className="list-card column"
                            data-testid={"resume-skill-candidate-" + candidate.name}
                          >
                            <div className="meta-row">
                              <strong>{candidate.name}</strong>
                              <OriginBadge origin={candidate.origin} />
                              {picked ? (
                                <Badge tone="ok">{t("resume.skillsSelected")}</Badge>
                              ) : null}
                            </div>
                            <div className="meta-row">
                              <span>
                                {t("resume.theoryLevel", {
                                  value: levelText(candidate.self_assessed_theory_level),
                                })}
                              </span>
                              <span>
                                {t("resume.practiceLevel", {
                                  value: levelText(candidate.self_assessed_practice_level),
                                })}
                              </span>
                              <span>
                                {t("resume.supportingEvidence", {
                                  count: candidate.supporting_evidence_count,
                                })}
                              </span>
                            </div>
                            <div className="meta-row">
                              <span>
                                {candidate.jd_alignment
                                  ? t("resume.jdAlignment", {
                                      requirement: candidate.jd_alignment.requirement_name,
                                      kind: enumLabel("gapItemKind", candidate.jd_alignment.item_kind),
                                    })
                                  : t("resume.jdAlignmentNone")}
                              </span>
                            </div>
                            <div className="row-actions">
                              <button
                                type="button"
                                className="btn btn-small"
                                onClick={() => addSkillCandidate(candidate)}
                                disabled={!editable || picked}
                                data-testid={"resume-add-skill-" + candidate.name}
                              >
                                {t("resume.selectSkill")}
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                <div className="sub-panel">
                  <h4>{t("resume.experienceCandidates")}</h4>
                  {detail.candidates.experiences.length === 0 ? (
                    <p className="muted">{t("resume.experienceCandidatesEmpty")}</p>
                  ) : (
                    <div className="list-stack">
                      {detail.candidates.experiences.map((candidate) => {
                        const picked = selectedExperienceKeys.has(
                          sourceRefKey(candidate.source_ref),
                        );
                        return (
                          <div
                            key={candidate.candidate_key}
                            className="list-card column"
                            data-testid={"resume-experience-candidate-" + candidate.candidate_key}
                          >
                            <div className="meta-row">
                              <strong>
                                {[candidate.role_title, candidate.organization]
                                  .filter(Boolean)
                                  .join(" · ")}
                              </strong>
                              <KindBadge kind={candidate.kind} />
                              <OriginBadge origin={candidate.origin} />
                              {picked ? (
                                <Badge tone="ok">{t("resume.skillsSelected")}</Badge>
                              ) : null}
                            </div>
                            <div className="meta-row">
                              <span>
                                <PeriodText
                                  start={candidate.start_date}
                                  end={candidate.end_date}
                                  isCurrent={candidate.is_current}
                                />
                              </span>
                            </div>
                            {candidate.description ? (
                              <p style={{ whiteSpace: "pre-wrap" }}>{candidate.description}</p>
                            ) : null}
                            <div className="row-actions">
                              <button
                                type="button"
                                className="btn btn-small"
                                onClick={() =>
                                  patchContent((current) => ({
                                    ...current,
                                    experiences: [
                                      ...current.experiences,
                                      {
                                        kind: candidate.kind,
                                        organization: candidate.organization,
                                        role_title: candidate.role_title,
                                        start_date: candidate.start_date,
                                        end_date: candidate.end_date,
                                        is_current: candidate.is_current,
                                        description: candidate.description,
                                        highlights: [...candidate.highlights],
                                        source_ref: candidate.source_ref,
                                        user_declared: false,
                                      },
                                    ],
                                  }))
                                }
                                disabled={!editable || picked}
                                data-testid={"resume-add-experience-" + candidate.candidate_key}
                              >
                                {t("resume.selectExperience")}
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  <h4>{t("resume.educationCandidates")}</h4>
                  {detail.candidates.education.length === 0 ? (
                    <p className="muted">{t("resume.educationCandidatesEmpty")}</p>
                  ) : (
                    <div className="list-stack">
                      {detail.candidates.education.map((candidate) => {
                        const picked = selectedEducationKeys.has(
                          sourceRefKey(candidate.source_ref),
                        );
                        return (
                          <div
                            key={candidate.candidate_key}
                            className="list-card column"
                            data-testid={"resume-education-candidate-" + candidate.institution}
                          >
                            <div className="meta-row">
                              <strong>{candidate.institution}</strong>
                              <OriginBadge origin={candidate.origin} />
                              {picked ? (
                                <Badge tone="ok">{t("resume.skillsSelected")}</Badge>
                              ) : null}
                            </div>
                            <div className="meta-row">
                              <span>
                                {[candidate.degree, candidate.field_of_study]
                                  .filter(Boolean)
                                  .join(" · ")}
                              </span>
                              <span>
                                <PeriodText
                                  start={candidate.start_date}
                                  end={candidate.end_date}
                                  isCurrent={candidate.is_current}
                                />
                              </span>
                            </div>
                            <div className="row-actions">
                              <button
                                type="button"
                                className="btn btn-small"
                                onClick={() =>
                                  patchContent((current) => ({
                                    ...current,
                                    education: [
                                      ...current.education,
                                      {
                                        institution: candidate.institution,
                                        degree: candidate.degree,
                                        field_of_study: candidate.field_of_study,
                                        start_date: candidate.start_date,
                                        end_date: candidate.end_date,
                                        is_current: candidate.is_current,
                                        description: candidate.description,
                                        highlights: [...candidate.highlights],
                                        source_ref: candidate.source_ref,
                                        user_declared: false,
                                      },
                                    ],
                                  }))
                                }
                                disabled={!editable || picked}
                                data-testid={"resume-add-education-" + candidate.institution}
                              >
                                {t("resume.selectEducation")}
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>

              <div className="sub-panel">
                <h4>{t("resume.summaryHints")}</h4>
                {detail.candidates.summary_hints.length === 0 ? (
                  <p className="muted">{t("resume.summaryHintsEmpty")}</p>
                ) : (
                  <div className="list-stack">
                    {detail.candidates.summary_hints.map((hintItem) => (
                      <div
                        key={hintItem.block_id}
                        className="list-card column"
                        data-testid={"resume-summary-hint-" + hintItem.block_id}
                      >
                        <div className="meta-row">
                          <strong>{hintItem.title}</strong>
                          <OriginBadge origin={hintItem.origin} />
                        </div>
                        <p style={{ whiteSpace: "pre-wrap" }}>{hintItem.content}</p>
                        <div className="row-actions">
                          <button
                            type="button"
                            className="btn btn-small"
                            onClick={() =>
                              patchContent((current) => ({
                                ...current,
                                summary: hintItem.content,
                              }))
                            }
                            disabled={!editable}
                            data-testid={"resume-use-summary-" + hintItem.block_id}
                          >
                            {t("resume.useAsSummary")}
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="sub-panel" data-testid="resume-blocked-panel">
                <h4>{t("resume.blockedTitle")}</h4>
                {detail.candidates.blocked.length === 0 ? (
                  <p className="muted">{t("resume.blockedEmpty")}</p>
                ) : (
                  <div className="list-stack">
                    {detail.candidates.blocked.map((blocked) => (
                      <div
                        key={blocked.block_id}
                        className="list-card column"
                        data-testid={"resume-blocked-" + blocked.block_id}
                      >
                        <div className="meta-row">
                          <strong>{blocked.title}</strong>
                          <Badge tone="warn"><BlockedReasonText reason={blocked.reason} /></Badge>
                          <Badge tone="neutral">{blocked.requirement_name}</Badge>
                        </div>
                        <p style={{ whiteSpace: "pre-wrap" }}>{blocked.content}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="sub-panel" data-testid="resume-editor-panel">
              <h3>{t("resume.editorTitle")}</h3>
              {!editable ? <p className="muted">{t("resume.editorReadonly")}</p> : null}

              <div className="sub-panel">
                <h4>{t("resume.basicsTitle")}</h4>
                <div className="form-grid form-grid-2">
                  <label className="field">
                    <span className="field-label">{t("resume.fullName")}</span>
                    <input
                      type="text"
                      value={content.basics.full_name ?? ""}
                      disabled={!editable}
                      onChange={(event) =>
                        patchContent((current) => ({
                          ...current,
                          basics: { ...current.basics, full_name: event.target.value },
                        }))
                      }
                      data-testid="resume-input-full-name"
                    />
                  </label>
                  <label className="field">
                    <span className="field-label">{t("resume.email")}</span>
                    <input
                      type="text"
                      value={content.basics.email ?? ""}
                      disabled={!editable}
                      onChange={(event) =>
                        patchContent((current) => ({
                          ...current,
                          basics: { ...current.basics, email: event.target.value },
                        }))
                      }
                      data-testid="resume-input-email"
                    />
                  </label>
                  <label className="field">
                    <span className="field-label">{t("resume.phone")}</span>
                    <input
                      type="text"
                      value={content.basics.phone ?? ""}
                      disabled={!editable}
                      onChange={(event) =>
                        patchContent((current) => ({
                          ...current,
                          basics: { ...current.basics, phone: event.target.value },
                        }))
                      }
                      data-testid="resume-input-phone"
                    />
                  </label>
                  <label className="field">
                    <span className="field-label">{t("resume.location")}</span>
                    <input
                      type="text"
                      value={content.basics.location ?? ""}
                      disabled={!editable}
                      onChange={(event) =>
                        patchContent((current) => ({
                          ...current,
                          basics: { ...current.basics, location: event.target.value },
                        }))
                      }
                      data-testid="resume-input-location"
                    />
                  </label>
                  <label className="field">
                    <span className="field-label">{t("resume.targetRole")}</span>
                    <input
                      type="text"
                      value={content.target_role ?? ""}
                      disabled={!editable}
                      onChange={(event) =>
                        patchContent((current) => ({
                          ...current,
                          target_role: event.target.value,
                        }))
                      }
                      data-testid="resume-input-target-role"
                    />
                  </label>
                  <label className="field">
                    <span className="field-label">{t("resume.headline")}</span>
                    <input
                      type="text"
                      value={content.headline ?? ""}
                      disabled={!editable}
                      onChange={(event) =>
                        patchContent((current) => ({
                          ...current,
                          headline: event.target.value,
                        }))
                      }
                      data-testid="resume-input-headline"
                    />
                  </label>
                </div>
                <div className="field">
                  <span className="field-label">{t("resume.links")}</span>
                  {content.basics.links.length === 0 ? (
                    <p className="muted">{t("resume.linkEmpty")}</p>
                  ) : (
                    content.basics.links.map((link, index) => (
                      <div key={index} className="inline-form">
                        <span data-testid={"resume-link-" + index}>{link}</span>
                        {editable ? (
                          <button
                            type="button"
                            className="btn btn-small"
                            onClick={() =>
                              patchContent((current) => ({
                                ...current,
                                basics: {
                                  ...current.basics,
                                  links: current.basics.links.filter((_, i) => i !== index),
                                },
                              }))
                            }
                            data-testid={"resume-link-remove-" + index}
                          >
                            {t("resume.removeLink")}
                          </button>
                        ) : null}
                      </div>
                    ))
                  )}
                  {editable ? (
                    <div className="inline-form">
                      <input
                        type="text"
                        value={linkDraft}
                        placeholder={t("resume.linkPlaceholder")}
                        onChange={(event) => setLinkDraft(event.target.value)}
                        data-testid="resume-link-input"
                      />
                      <button
                        type="button"
                        className="btn btn-small"
                        onClick={addLink}
                        data-testid="resume-link-add-button"
                      >
                        {t("resume.addLink")}
                      </button>
                    </div>
                  ) : null}
                </div>
                <label className="field">
                  <span className="field-label">{t("resume.summary")}</span>
                  <textarea
                    rows={4}
                    value={content.summary ?? ""}
                    placeholder={t("resume.summaryPlaceholder")}
                    disabled={!editable}
                    onChange={(event) =>
                      patchContent((current) => ({ ...current, summary: event.target.value }))
                    }
                    data-testid="resume-input-summary"
                  />
                </label>
              </div>

              <div className="sub-panel">
                <h4>{t("resume.skillsTitle")}</h4>
                {content.skills.length === 0 ? (
                  <p className="muted">{t("resume.skillsEmpty")}</p>
                ) : (
                  <div className="list-stack">
                    {content.skills.map((skill, index) => (
                      <div
                        key={index}
                        className="inline-form"
                        data-testid={"resume-skill-row-" + index}
                        data-source-user-declared={skill.user_declared ? "true" : "false"}
                      >
                        <input
                          type="text"
                          value={skill.name}
                          disabled={!editable}
                          onChange={(event) =>
                            patchContent((current) => {
                              const next: ResumeSkillEntry[] = [...current.skills];
                              next[index] = { ...next[index], name: event.target.value };
                              return { ...current, skills: next };
                            })
                          }
                          data-testid={"resume-skill-name-" + index}
                        />
                        {skill.user_declared ? (
                          <Badge tone="user">{t("resume.selfDeclaredTag")}</Badge>
                        ) : (
                          <OriginBadge
                            origin={
                              detail.candidates.skills.find(
                                (c) =>
                                  sourceRefKey(c.source_ref) === sourceRefKey(skill.source_ref),
                              )?.origin ?? "existing_claim"
                            }
                          />
                        )}
                        {editable ? (
                          <>
                            <button
                              type="button"
                              className="btn btn-small"
                              onClick={() => moveSkill(index, -1)}
                              disabled={index === 0}
                              data-testid={"resume-skill-up-" + index}
                            >
                              {t("resume.moveUp")}
                            </button>
                            <button
                              type="button"
                              className="btn btn-small"
                              onClick={() => moveSkill(index, 1)}
                              disabled={index === content.skills.length - 1}
                              data-testid={"resume-skill-down-" + index}
                            >
                              {t("resume.moveDown")}
                            </button>
                            <button
                              type="button"
                              className="btn btn-small"
                              onClick={() =>
                                patchContent((current) => ({
                                  ...current,
                                  skills: current.skills.filter((_, i) => i !== index),
                                }))
                              }
                              data-testid={"resume-skill-remove-" + index}
                            >
                              {t("resume.removeItem")}
                            </button>
                          </>
                        ) : null}
                      </div>
                    ))}
                  </div>
                )}
                {editable ? (
                  <div className="inline-form">
                    <input
                      type="text"
                      value={skillDraft}
                      placeholder={t("resume.skillNamePlaceholder")}
                      aria-label={t("resume.skillName")}
                      onChange={(event) => setSkillDraft(event.target.value)}
                      data-testid="resume-self-skill-input"
                    />
                    <button
                      type="button"
                      className="btn btn-small"
                      onClick={addSelfSkill}
                      data-testid="resume-self-skill-add-button"
                    >
                      {t("resume.addSelfSkill")}
                    </button>
                  </div>
                ) : null}
              </div>

              <div className="sub-panel">
                <h4>{t("resume.experiencesTitle")}</h4>
                {content.experiences.length === 0 ? (
                  <p className="muted">{t("resume.experiencesEmpty")}</p>
                ) : (
                  <div className="list-stack">
                    {content.experiences.map((entry, index) => (
                      <ExperienceFields
                        key={index}
                        entry={entry}
                        index={index}
                        count={content.experiences.length}
                        editable={editable}
                        onChange={(patch) =>
                          patchContent((current) => {
                            const next = [...current.experiences];
                            next[index] = { ...next[index], ...patch };
                            return { ...current, experiences: next };
                          })
                        }
                        onMove={(delta) => moveExperience(index, delta)}
                        onRemove={() =>
                          patchContent((current) => ({
                            ...current,
                            experiences: current.experiences.filter((_, i) => i !== index),
                          }))
                        }
                      />
                    ))}
                  </div>
                )}
                {editable ? (
                  <div className="row-actions">
                    <button
                      type="button"
                      className="btn btn-small"
                      onClick={() =>
                        patchContent((current) => ({
                          ...current,
                          experiences: [...current.experiences, newEmptyExperience()],
                        }))
                      }
                      data-testid="resume-add-self-experience-button"
                    >
                      {t("resume.addSelfExperience")}
                    </button>
                  </div>
                ) : null}
              </div>

              <div className="sub-panel">
                <h4>{t("resume.educationTitle")}</h4>
                {content.education.length === 0 ? (
                  <p className="muted">{t("resume.educationEmpty")}</p>
                ) : (
                  <div className="list-stack">
                    {content.education.map((entry, index) => (
                      <EducationFields
                        key={index}
                        entry={entry}
                        index={index}
                        count={content.education.length}
                        editable={editable}
                        onChange={(patch) =>
                          patchContent((current) => {
                            const next = [...current.education];
                            next[index] = { ...next[index], ...patch };
                            return { ...current, education: next };
                          })
                        }
                        onMove={(delta) => moveEducation(index, delta)}
                        onRemove={() =>
                          patchContent((current) => ({
                            ...current,
                            education: current.education.filter((_, i) => i !== index),
                          }))
                        }
                      />
                    ))}
                  </div>
                )}
                {editable ? (
                  <div className="row-actions">
                    <button
                      type="button"
                      className="btn btn-small"
                      onClick={() =>
                        patchContent((current) => ({
                          ...current,
                          education: [...current.education, newEmptyEducation()],
                        }))
                      }
                      data-testid="resume-add-self-education-button"
                    >
                      {t("resume.addSelfEducation")}
                    </button>
                  </div>
                ) : null}
              </div>

              <div className="sub-panel" data-testid="resume-user-declared-notice">
                <h4>{t("resume.confirmChecklistTitle")}</h4>
                <p>{t("resume.confirmChecklistBody")}</p>
                {userDeclaredSummary.length > 0 ? (
                  <Notice tone="warn">
                    <div>
                      {t("resume.userDeclaredNotice", { items: userDeclaredSummary.join("、") })}
                    </div>
                  </Notice>
                ) : (
                  <p className="muted">{t("resume.userDeclaredNone")}</p>
                )}
              </div>

              {editable ? (
                <div className="row-actions">
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => void saveResume()}
                    disabled={busy !== "" || !dirty}
                    data-testid="resume-save-button"
                  >
                    {busy === "save" ? t("resume.saving") : t("resume.saveButton")}
                  </button>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => {
                      setContent(cloneContent(detail.content));
                      setBaseline(JSON.stringify(cloneContent(detail.content)));
                      setNotice(null);
                      setHint(null);
                    }}
                    disabled={busy !== "" || !dirty}
                    data-testid="resume-discard-button"
                  >
                    {t("resume.discard")}
                  </button>
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => void confirmResumeAction()}
                    disabled={busy !== "" || dirty || !detailFresh}
                    data-testid="resume-confirm-button"
                  >
                    {busy === "confirm" ? t("resume.confirming") : t("resume.confirmButton")}
                  </button>
                  {dirty ? <span className="muted">{t("resume.unsavedBeforeConfirm")}</span> : null}
                </div>
              ) : null}

              {detail.status === "confirmed" && detailFresh ? (
                <div className="sub-panel" data-testid="resume-export-panel">
                  <h3>{t("resume.exportTitle")}</h3>
                  <p className="muted">{t("resume.exportDescription")}</p>
                  <div className="row-actions">
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={() => void downloadMarkdown()}
                      disabled={busy !== ""}
                      data-testid="resume-export-button"
                    >
                      {busy === "export" ? t("resume.exporting") : t("resume.exportButton")}
                    </button>
                    <button
                      type="button"
                      className="btn"
                      onClick={() => openPrintView()}
                      disabled={busy !== ""}
                      data-testid="resume-print-button"
                    >
                      {t("resume.printButton")}
                    </button>
                  </div>
                  {exported ? (
                    <div className="sub-panel" data-testid="resume-export-result">
                      <p>{t("resume.exportSuccess", { filename: exported.filename })}</p>
                      <h4>{t("resume.exportPreviewTitle")}</h4>
                      <pre className="code-block" data-testid="resume-export-preview">
                        {exported.markdown}
                      </pre>
                    </div>
                  ) : null}
                </div>
              ) : null}
            </div>

            <ResumePreview content={content} />
          </Panel>
        </>
      ) : null}
    </div>
  );
}

