"use client";

import { useCallback, useEffect, useState } from "react";
import { p3Api, type SkillSummary } from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Notice, Panel } from "@/components/ui";
import { enumLabel, enumOptions, formatApiError, t, type ApiErrorDisplay } from "@/i18n";

function parseAliases(raw: string): string[] {
  return raw
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

export default function SkillsTab() {
  const [skills, setSkills] = useState<SkillSummary[]>([]);
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [skillKey, setSkillKey] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("programming");
  const [aliases, setAliases] = useState("");
  const [editingId, setEditingId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const result = await p3Api.listSkills({
        query: query.trim() || undefined,
        status: statusFilter || undefined,
        category: categoryFilter || undefined,
      });
      setSkills(result.items);
    } catch (err) {
      setError(formatApiError(err));
    }
  }, [query, statusFilter, categoryFilter]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  async function createSkill() {
    setError(null);
    setNotice(null);
    if (!skillKey.trim()) {
      setError(t("profile.skills.keyRequired"));
      return;
    }
    if (!name.trim()) {
      setError(t("profile.skills.nameRequired"));
      return;
    }
    setBusy(true);
    try {
      const displayName = name.trim();
      await p3Api.createSkill({
        skill_key: skillKey.trim(),
        name: name.trim(),
        description: description.trim() || null,
        category,
        aliases: parseAliases(aliases),
      });
      setSkillKey("");
      setName("");
      setDescription("");
      setAliases("");
      // Write responses follow the frozen minimal summary DTO (id/skill_key/origin/status/updated_at).
      setNotice(t("profile.skills.created", { name: displayName }));
      await load();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  function startEdit(skill: SkillSummary) {
    setEditingId(skill.id);
    setName(skill.name);
    setDescription(skill.description ?? "");
    setCategory(skill.category);
    setAliases(skill.aliases.join(","));
  }

  async function saveEdit() {
    if (!editingId) return;
    setError(null);
    setNotice(null);
    if (!name.trim()) {
      setError(t("profile.skills.nameRequired"));
      return;
    }
    setBusy(true);
    try {
      const displayName = name.trim();
      await p3Api.updateSkill(editingId, {
        name: name.trim(),
        description: description.trim() || null,
        category,
        aliases: parseAliases(aliases),
      });
      setNotice(t("profile.skills.updated", { name: displayName }));
      setEditingId("");
      setName("");
      setDescription("");
      setAliases("");
      await load();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  async function toggleStatus(skill: SkillSummary) {
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const displayName = skill.name;
      if (skill.status === "deprecated") {
        await p3Api.restoreSkill(skill.id);
      } else {
        await p3Api.deprecateSkill(skill.id);
      }
      setNotice(
        skill.status === "deprecated"
          ? t("profile.skills.restored", { name: displayName })
          : t("profile.skills.deprecated", { name: displayName }),
      );
      await load();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  const categoryOptions = enumOptions("skillCategory");
  const statusOptions = enumOptions("skillStatus");

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}

      <Panel
        title={t("profile.skills.title")}
        description={t("profile.skills.description")}
        testId="skills-panel"
      >
        <div className="inline-form wrap">
          <Field label={t("profile.skills.filterQueryLabel")}>
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder={t("profile.skills.filterQueryPlaceholder")}
              maxLength={100}
            />
          </Field>
          <Field label={t("profile.skills.filterStatusLabel")}>
            <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
              <option value="">{t("profile.skills.filterAllStatus")}</option>
              {statusOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </Field>
          <Field label={t("profile.skills.filterCategoryLabel")}>
            <select
              value={categoryFilter}
              onChange={(event) => setCategoryFilter(event.target.value)}
            >
              <option value="">{t("profile.skills.filterAllCategory")}</option>
              {categoryOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </Field>
          <button
            type="button"
            className="btn btn-small"
            onClick={() => void load()}
            disabled={busy}
          >
            {t("profile.skills.searchButton")}
          </button>
        </div>
      </Panel>

      <div className="tab-grid">
        <Panel
          title={editingId ? t("profile.skills.editTitle") : t("profile.skills.createTitle")}
          testId="skill-form-panel"
        >
          <div className="form-grid">
            {!editingId ? (
              <Field label={t("profile.skills.keyLabel")}>
                <input
                  value={skillKey}
                  onChange={(event) => setSkillKey(event.target.value)}
                  placeholder={t("profile.skills.keyPlaceholder")}
                  className="mono"
                />
              </Field>
            ) : null}
            <Field label={t("profile.skills.nameLabel")}>
              <input value={name} onChange={(event) => setName(event.target.value)} />
            </Field>
            <Field label={t("profile.skills.descriptionLabel")}>
              <textarea value={description} onChange={(event) => setDescription(event.target.value)} rows={2} />
            </Field>
            <Field label={t("profile.skills.categoryLabel")}>
              <select value={category} onChange={(event) => setCategory(event.target.value)}>
                {categoryOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </Field>
            <Field label={t("profile.skills.aliasesLabel")} hint={t("profile.skills.aliasesHint")}>
              <input value={aliases} onChange={(event) => setAliases(event.target.value)} />
            </Field>
          </div>
          <div className="row-actions">
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => (editingId ? void saveEdit() : void createSkill())}
              disabled={busy}
              data-testid="skill-submit-button"
            >
              {editingId ? t("profile.skills.editButton") : t("profile.skills.createButton")}
            </button>
            {editingId ? (
              <button
                type="button"
                className="btn"
                onClick={() => {
                  setEditingId("");
                  setName("");
                  setDescription("");
                  setAliases("");
                }}
              >
                {t("profile.skills.cancel")}
              </button>
            ) : null}
          </div>
        </Panel>

        <Panel
          title={t("profile.skills.listTitle", { count: skills.length })}
          testId="skill-list-panel"
        >
          {skills.length === 0 ? (
            <EmptyState>{t("profile.skills.empty")}</EmptyState>
          ) : (
            <div className="list-stack">
              {skills.map((skill) => (
                <article key={skill.id} className={"list-card" + (skill.id === editingId ? " list-card-active" : "")}>
                  <div className="list-card-main">
                    <div className="list-card-title">
                      <strong>{skill.name}</strong>
                      <Badge tone={skill.status === "active" ? "ok" : "warn"}>
                        {enumLabel("skillStatus", skill.status)}
                      </Badge>
                      <Badge tone="neutral">{enumLabel("skillOrigin", skill.origin)}</Badge>
                      <Badge tone="neutral">{enumLabel("skillCategory", skill.category)}</Badge>
                    </div>
                    <div className="meta-row">
                      <span className="mono">{skill.skill_key}</span>
                      <span>{skill.aliases.join(", ") || t("common.dash")}</span>
                    </div>
                    {skill.description ? <p className="muted">{skill.description}</p> : null}
                  </div>
                  <div className="list-card-actions">
                    <button
                      type="button"
                      className="btn btn-small"
                      onClick={() => startEdit(skill)}
                      disabled={busy}
                    >
                      {t("profile.skills.editTitle")}
                    </button>
                    <button
                      type="button"
                      className="btn btn-small btn-ghost"
                      onClick={() => void toggleStatus(skill)}
                      disabled={busy}
                    >
                      {skill.status === "deprecated"
                        ? t("profile.skills.restore")
                        : t("profile.skills.deprecate")}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </Panel>
      </div>
    </div>
  );
}
