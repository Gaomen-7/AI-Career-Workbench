"use client";

import { useState } from "react";
import { api, type Project } from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Panel } from "@/components/ui";
import { enumLabel, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";

interface Props {
  projects: Project[];
  selectedId: string;
  onSelect: (id: string) => void;
  onRefresh: () => Promise<void>;
}

export default function ProjectsTab({ projects, selectedId, onSelect, onRefresh }: Props) {
  const [name, setName] = useState("");
  const [goal, setGoal] = useState("");
  const [description, setDescription] = useState("");
  const [techStack, setTechStack] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);

  async function createProject() {
    setError(null);
    if (!name.trim()) {
      setError(t("projects.nameRequired"));
      return;
    }
    setBusy(true);
    try {
      const created = await api.createProject({
        name: name.trim(),
        goal: goal.trim() || undefined,
        description: description.trim() || undefined,
        tech_stack: techStack
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean),
      });
      setName("");
      setGoal("");
      setDescription("");
      setTechStack("");
      await onRefresh();
      onSelect(created.id);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  async function toggleArchive(project: Project) {
    setError(null);
    setBusy(true);
    try {
      const nextStatus = project.status === "active" ? "archived" : "active";
      await api.updateProject(project.id, {
        expected_updated_at: project.updated_at,
        status: nextStatus,
      });
      await onRefresh();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="tab-grid">
      <Panel
        title={t("projects.createTitle")}
        description={t("projects.createDescription")}
        testId="projects-create-panel"
      >
        <ErrorBanner message={error} />
        <div className="form-grid">
          <Field label={t("projects.nameLabel")}>
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder={t("projects.namePlaceholder")}
              maxLength={200}
              data-testid="project-name-input"
            />
          </Field>
          <Field label={t("projects.goalLabel")}>
            <input
              value={goal}
              onChange={(event) => setGoal(event.target.value)}
              placeholder={t("projects.goalPlaceholder")}
            />
          </Field>
          <Field label={t("projects.descriptionLabel")}>
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              rows={2}
              placeholder={t("projects.descriptionPlaceholder")}
            />
          </Field>
          <Field label={t("projects.techStackLabel")} hint={t("projects.techStackHint")}>
            <input
              value={techStack}
              onChange={(event) => setTechStack(event.target.value)}
              placeholder={t("projects.techStackPlaceholder")}
            />
          </Field>
        </div>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => void createProject()}
          disabled={busy}
          data-testid="project-create-button"
        >
          {busy ? t("projects.submitting") : t("projects.submit")}
        </button>
      </Panel>

      <Panel
        title={t("projects.listTitle", { count: projects.length })}
        description={t("projects.listDescription")}
        testId="projects-list-panel"
      >
        {projects.length === 0 ? (
          <EmptyState>{t("projects.empty")}</EmptyState>
        ) : (
          <div className="list-stack">
            {projects.map((project) => (
              <article
                key={project.id}
                className={`list-card${project.id === selectedId ? " list-card-active" : ""}`}
                data-testid={`project-card-${project.id}`}
              >
                <div className="list-card-main">
                  <div className="list-card-title">
                    <strong>{project.name}</strong>
                    <Badge tone={project.status === "active" ? "ok" : "neutral"}>
                      {enumLabel("projectStatus", project.status)}
                    </Badge>
                  </div>
                  {project.goal ? <p className="muted">{project.goal}</p> : null}
                  {project.description ? <p>{project.description}</p> : null}
                  <div className="meta-row">
                    <span>{t("projects.id", { id: shortSha(project.id) })}</span>
                    <span>{t("projects.created", { time: formatInstant(project.created_at) })}</span>
                    <span>{t("projects.updated", { time: formatInstant(project.updated_at) })}</span>
                    {project.tech_stack.length > 0 ? (
                      <span>{t("common.techStack", { list: project.tech_stack.join(" / ") })}</span>
                    ) : null}
                  </div>
                </div>
                <div className="list-card-actions">
                  <button
                    type="button"
                    className={`btn${project.id === selectedId ? " btn-primary" : ""}`}
                    onClick={() => onSelect(project.id)}
                    data-testid={`project-select-${project.id}`}
                  >
                    {project.id === selectedId ? t("projects.selected") : t("projects.select")}
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost"
                    onClick={() => void toggleArchive(project)}
                    disabled={busy}
                  >
                    {project.status === "active" ? t("projects.archive") : t("projects.reactivate")}
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </Panel>
    </div>
  );
}

function shortSha(value: string): string {
  return value.length > 16 ? `${value.slice(0, 12)}…` : value;
}
