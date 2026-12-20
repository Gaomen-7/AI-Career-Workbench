"use client";

import { useCallback, useEffect, useState } from "react";
import {
  p3Api,
  shortSha,
  type CareerProfileSummary,
  type ProfileRevisionDetail,
  type ProfileRevisionSummary,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Notice, Panel } from "@/components/ui";
import { enumLabel, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";

function parseArrayField(raw: string, field: string): unknown[] {
  if (!raw.trim()) return [];
  const parsed: unknown = JSON.parse(raw);
  if (!Array.isArray(parsed)) {
    throw new Error("invalid array: " + field);
  }
  return parsed;
}

export default function ProfileTab() {
  const [profiles, setProfiles] = useState<CareerProfileSummary[]>([]);
  const [selectedProfileId, setSelectedProfileId] = useState("");
  const [revisions, setRevisions] = useState<ProfileRevisionSummary[]>([]);
  const [selectedRevision, setSelectedRevision] = useState<ProfileRevisionDetail | null>(null);
  const [title, setTitle] = useState("");
  const [headline, setHeadline] = useState("");
  const [summary, setSummary] = useState("");
  const [changeSummary, setChangeSummary] = useState("");
  const [parentRevisionId, setParentRevisionId] = useState("");
  const [education, setEducation] = useState("[]");
  const [work, setWork] = useState("[]");
  const [goals, setGoals] = useState("[]");
  const [skills, setSkills] = useState("[]");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadRevisions = useCallback(async (profileId: string) => {
    if (!profileId) {
      setRevisions([]);
      return;
    }
    try {
      const result = await p3Api.listRevisions(profileId);
      setRevisions(result.items);
    } catch (err) {
      setError(formatApiError(err));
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
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadProfiles]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSelectedRevision(null);
      void loadRevisions(selectedProfileId);
    }, 0);
    return () => window.clearTimeout(timer);
  }, [selectedProfileId, loadRevisions]);

  async function createProfile() {
    setError(null);
    setNotice(null);
    if (!title.trim()) {
      setError(t("profile.titleRequired"));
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
    }
  }

  async function createRevision() {
    setError(null);
    setNotice(null);
    if (!selectedProfileId) {
      setError(t("profile.empty"));
      return;
    }
    let educationRecords: unknown[] = [];
    let workRecords: unknown[] = [];
    let careerGoals: unknown[] = [];
    let profileSkills: unknown[] = [];
    try {
      educationRecords = parseArrayField(education, "education_records");
    } catch {
      setError(t("profile.errorJsonArray", { field: "education_records" }));
      return;
    }
    try {
      workRecords = parseArrayField(work, "work_experience_records");
    } catch {
      setError(t("profile.errorJsonArray", { field: "work_experience_records" }));
      return;
    }
    try {
      careerGoals = parseArrayField(goals, "career_goals");
    } catch {
      setError(t("profile.errorJsonArray", { field: "career_goals" }));
      return;
    }
    try {
      profileSkills = parseArrayField(skills, "profile_skills");
    } catch {
      setError(t("profile.errorJsonArray", { field: "profile_skills" }));
      return;
    }
    setBusy(true);
    try {
      const body: Record<string, unknown> = {
        education_records: educationRecords,
        work_experience_records: workRecords,
        career_goals: careerGoals,
        profile_skills: profileSkills,
      };
      if (parentRevisionId) body.parent_revision_id = parentRevisionId;
      if (headline.trim()) body.headline = headline.trim();
      if (summary.trim()) body.summary = summary.trim();
      if (changeSummary.trim()) body.change_summary = changeSummary.trim();
      const created = await p3Api.createRevision(selectedProfileId, body);
      setHeadline("");
      setSummary("");
      setChangeSummary("");
      setParentRevisionId("");
      setNotice(t("profile.revisionCreated", { version: created.version }));
      await loadRevisions(selectedProfileId);
      setSelectedRevision(created);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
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
    setError(null);
    setNotice(null);
    if (revision.status !== "draft") {
      setError(t("profile.confirmRequired"));
      return;
    }
    setBusy(true);
    try {
      const confirmed = await p3Api.confirmRevision(revision.id);
      setNotice(t("profile.revisionConfirmed", { version: confirmed.version }));
      setSelectedRevision(confirmed);
      await loadRevisions(confirmed.profile_id);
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
                <tr key={revision.id}>
                  <td>{t("common.versionTag", { n: revision.version })}</td>
                  <td>
                    <Badge tone={revision.status === "confirmed" ? "ok" : "neutral"}>
                      {enumLabel("profileRevisionStatus", revision.status)}
                    </Badge>
                  </td>
                  <td>{revision.headline ?? t("common.dash")}</td>
                  <td>{formatInstant(revision.created_at)}</td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-small"
                      onClick={() => void viewRevision(revision.id)}
                      data-testid={"revision-select-" + revision.id}
                    >
                      {t("profile.viewRevision")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>

      <Panel
        title={t("profile.createRevisionTitle")}
        description={t("profile.createRevisionDescription")}
        testId="profile-create-revision-panel"
      >
        <div className="form-grid form-grid-2">
          <Field label={t("profile.parentRevisionLabel")}>
            <select
              value={parentRevisionId}
              onChange={(event) => setParentRevisionId(event.target.value)}
            >
              <option value="">{t("profile.parentRevisionNone")}</option>
              {revisions
                .filter((revision) => revision.status === "confirmed")
                .map((revision) => (
                  <option key={revision.id} value={revision.id}>
                    {t("common.versionWithLabel", {
                      version: revision.version,
                      label: revision.headline ?? t("common.dash"),
                    })}
                  </option>
                ))}
            </select>
          </Field>
          <Field label={t("profile.headlineLabel")}>
            <input value={headline} onChange={(event) => setHeadline(event.target.value)} maxLength={300} />
          </Field>
          <Field label={t("profile.summaryLabel")}>
            <textarea value={summary} onChange={(event) => setSummary(event.target.value)} rows={2} />
          </Field>
          <Field label={t("profile.changeSummaryLabel")}>
            <textarea
              value={changeSummary}
              onChange={(event) => setChangeSummary(event.target.value)}
              rows={2}
            />
          </Field>
          <Field label={t("profile.educationLabel")}>
            <textarea
              className="mono"
              value={education}
              onChange={(event) => setEducation(event.target.value)}
              rows={2}
            />
          </Field>
          <Field label={t("profile.workLabel")}>
            <textarea
              className="mono"
              value={work}
              onChange={(event) => setWork(event.target.value)}
              rows={2}
            />
          </Field>
          <Field label={t("profile.goalsLabel")}>
            <textarea
              className="mono"
              value={goals}
              onChange={(event) => setGoals(event.target.value)}
              rows={2}
            />
          </Field>
          <Field label={t("profile.skillsLabel")}>
            <textarea
              className="mono"
              value={skills}
              onChange={(event) => setSkills(event.target.value)}
              rows={2}
            />
          </Field>
        </div>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => void createRevision()}
          disabled={busy || !selectedProfileId}
          data-testid="revision-create-button"
        >
          {t("profile.createRevisionButton")}
        </button>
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
              disabled={busy}
              data-testid="revision-confirm-button"
            >
              {t("profile.confirmRevision")}
            </button>
          ) : null}
        </Panel>
      ) : null}
    </div>
  );
}
