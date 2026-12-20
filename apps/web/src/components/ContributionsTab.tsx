"use client";

import { useCallback, useEffect, useState } from "react";
import {
  api,
  type Contribution,
  type Evidence,
} from "@/lib/api";
import {
  Badge,
  EmptyState,
  ErrorBanner,
  Field,
  Notice,
  Panel,
  sourceTone,
} from "@/components/ui";
import { enumLabel, enumOptions, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";

interface Props {
  projectId: string;
}

function splitLines(value: string): string[] {
  return value
    .split("\n")
    .map((item) => item.trim())
    .filter(Boolean);
}

export default function ContributionsTab({ projectId }: Props) {
  const [contributions, setContributions] = useState<Contribution[]>([]);
  const [evidence, setEvidence] = useState<Evidence[]>([]);
  const [area, setArea] = useState("");
  const [tasks, setTasks] = useState("");
  const [decisions, setDecisions] = useState("");
  const [implementation, setImplementation] = useState("");
  const [testing, setTesting] = useState("");
  const [reviews, setReviews] = useState("");
  const [aiLevel, setAiLevel] = useState("limited");
  const [proficiency, setProficiency] = useState("");
  const [notes, setNotes] = useState("");
  const [relatedIds, setRelatedIds] = useState<string[]>([]);
  const [parentId, setParentId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [contributionResult, evidenceResult] = await Promise.all([
        api.listContributions(projectId),
        api.listEvidence(projectId),
      ]);
      setContributions(contributionResult.items);
      setEvidence(evidenceResult.items);
    } catch (err) {
      setError(formatApiError(err));
    }
  }, [projectId]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  function toggleRelated(id: string) {
    setRelatedIds((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  }

  async function createContribution() {
    setError(null);
    setNotice(null);
    if (!area.trim()) {
      setError(t("contributions.areaRequired"));
      return;
    }
    setBusy(true);
    try {
      const body: Record<string, unknown> = {
        responsibility_area: area.trim(),
        claimed_tasks: splitLines(tasks),
        claimed_design_decisions: splitLines(decisions),
        claimed_implementation: splitLines(implementation),
        claimed_testing: splitLines(testing),
        claimed_reviews: splitLines(reviews),
        ai_assistance_level: aiLevel,
        self_assessed_proficiency: proficiency || null,
        related_evidence_ids: relatedIds,
      };
      if (notes.trim()) body.notes = notes.trim();
      if (parentId) body.parent_contribution_id = parentId;
      const created = await api.createContribution(projectId, body);
      setArea("");
      setTasks("");
      setDecisions("");
      setImplementation("");
      setTesting("");
      setReviews("");
      setNotes("");
      setRelatedIds([]);
      setParentId("");
      setNotice(t("contributions.createdNotice", { version: created.version_number }));
      await load();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  const separator = t("common.listSeparator");

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}
      <Notice tone="info">{t("contributions.note")}</Notice>
      <Panel
        title={t("contributions.createTitle")}
        description={t("contributions.createDescription")}
        testId="contribution-create-panel"
      >
        <div className="form-grid form-grid-2">
          <Field label={t("contributions.areaLabel")}>
            <input
              value={area}
              onChange={(event) => setArea(event.target.value)}
              maxLength={200}
              placeholder={t("contributions.areaPlaceholder")}
              data-testid="contribution-area-input"
            />
          </Field>
          <Field label={t("contributions.aiLabel")}>
            <select value={aiLevel} onChange={(event) => setAiLevel(event.target.value)}>
              {enumOptions("aiAssistanceLevel").map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </Field>
          <Field label={t("contributions.proficiencyLabel")}>
            <select
              value={proficiency}
              onChange={(event) => setProficiency(event.target.value)}
            >
              <option value="">{t("contributions.undeclaredOption")}</option>
              {enumOptions("proficiencyLevel").map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </Field>
          <Field label={t("contributions.parentLabel")}>
            <select
              value={parentId}
              onChange={(event) => setParentId(event.target.value)}
              data-testid="contribution-parent-select"
            >
              <option value="">{t("contributions.parentNone")}</option>
              {contributions.map((item) => (
                <option key={item.id} value={item.id}>
                  {t("common.versionWithLabel", {
                    version: item.version_number,
                    label: item.responsibility_area,
                  })}
                </option>
              ))}
            </select>
          </Field>
          <Field label={t("contributions.tasksLabel")}>
            <textarea rows={2} value={tasks} onChange={(event) => setTasks(event.target.value)} />
          </Field>
          <Field label={t("contributions.decisionsLabel")}>
            <textarea
              rows={2}
              value={decisions}
              onChange={(event) => setDecisions(event.target.value)}
            />
          </Field>
          <Field label={t("contributions.implementationLabel")}>
            <textarea
              rows={2}
              value={implementation}
              onChange={(event) => setImplementation(event.target.value)}
            />
          </Field>
          <Field label={t("contributions.testingLabel")}>
            <textarea rows={2} value={testing} onChange={(event) => setTesting(event.target.value)} />
          </Field>
          <Field label={t("contributions.reviewsLabel")}>
            <textarea rows={2} value={reviews} onChange={(event) => setReviews(event.target.value)} />
          </Field>
          <Field label={t("contributions.notesLabel")}>
            <textarea rows={2} value={notes} onChange={(event) => setNotes(event.target.value)} />
          </Field>
        </div>
        <div className="field">
          <span className="field-label">
            {t("contributions.relatedLabel", { count: relatedIds.length })}
          </span>
          {evidence.length === 0 ? (
            <EmptyState>{t("contributions.noEvidence")}</EmptyState>
          ) : (
            <div className="checkbox-grid">
              {evidence.map((item) => (
                <label key={item.id} className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={relatedIds.includes(item.id)}
                    onChange={() => toggleRelated(item.id)}
                    data-testid={`contribution-evidence-${item.id}`}
                  />
                  <Badge tone={sourceTone(item.source_type)}>
                    {enumLabel("evidenceSourceType", item.source_type)}
                  </Badge>
                  <span>{item.title}</span>
                </label>
              ))}
            </div>
          )}
        </div>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => void createContribution()}
          disabled={busy}
          data-testid="contribution-create-button"
        >
          {busy ? t("common.submitting") : t("contributions.createButton")}
        </button>
      </Panel>

      <Panel
        title={t("contributions.historyTitle", { count: contributions.length })}
        testId="contribution-list-panel"
      >
        {contributions.length === 0 ? (
          <EmptyState>{t("contributions.empty")}</EmptyState>
        ) : (
          <div className="list-stack">
            {contributions.map((item) => (
              <article key={item.id} className="list-card column" data-testid={`contribution-card-${item.id}`}>
                <div className="list-card-title">
                  <strong>
                    {t("common.versionWithLabel", {
                      version: item.version_number,
                      label: item.responsibility_area,
                    })}
                  </strong>
                  <Badge tone="user">{t("contributions.userDeclared")}</Badge>
                  <Badge tone="neutral">
                    {t("contributions.aiAssistanceBadge", {
                      value: enumLabel("aiAssistanceLevel", item.ai_assistance_level),
                    })}
                  </Badge>
                  {item.self_assessed_proficiency ? (
                    <Badge tone="neutral">
                      {t("contributions.proficiencyBadge", {
                        value: enumLabel("proficiencyLevel", item.self_assessed_proficiency),
                      })}
                    </Badge>
                  ) : null}
                </div>
                <div className="meta-row">
                  <span>{t("contributions.claimId", { id: item.id })}</span>
                  <span>
                    {t("contributions.parentVersionLabel", {
                      value: item.parent_contribution_id ?? t("common.dash"),
                    })}
                  </span>
                  <span>{t("contributions.created", { time: formatInstant(item.created_at) })}</span>
                </div>
                <div className="claim-columns">
                  <div>
                    <span className="field-label">{t("contributions.tasks")}</span>
                    <p>{item.claimed_tasks.join(separator) || t("common.dash")}</p>
                  </div>
                  <div>
                    <span className="field-label">{t("contributions.designDecisions")}</span>
                    <p>{item.claimed_design_decisions.join(separator) || t("common.dash")}</p>
                  </div>
                  <div>
                    <span className="field-label">{t("contributions.implementation")}</span>
                    <p>{item.claimed_implementation.join(separator) || t("common.dash")}</p>
                  </div>
                  <div>
                    <span className="field-label">{t("contributions.testing")}</span>
                    <p>{item.claimed_testing.join(separator) || t("common.dash")}</p>
                  </div>
                  <div>
                    <span className="field-label">{t("contributions.reviews")}</span>
                    <p>{item.claimed_reviews.join(separator) || t("common.dash")}</p>
                  </div>
                </div>
                {item.notes ? <p>{item.notes}</p> : null}
                <div className="meta-row">
                  <span>
                    {t("contributions.relatedEvidence", {
                      value:
                        item.related_evidence_ids.length > 0
                          ? item.related_evidence_ids.join(", ")
                          : t("common.none"),
                    })}
                  </span>
                </div>
              </article>
            ))}
          </div>
        )}
      </Panel>
    </div>
  );
}
