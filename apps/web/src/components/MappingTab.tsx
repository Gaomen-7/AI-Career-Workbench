"use client";

import { useCallback, useState } from "react";
import {
  p3Api,
  type MappingRow,
  type MappingSet,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Notice, Panel } from "@/components/ui";
import { enumLabel, formatApiError, t, type ApiErrorDisplay } from "@/i18n";

export default function MappingTab() {
  const [analysisId, setAnalysisId] = useState("");
  const [sets, setSets] = useState<MappingSet[]>([]);
  const [selectedSet, setSelectedSet] = useState<MappingSet | null>(null);
  const [note, setNote] = useState("");
  const [skillId, setSkillId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadSets = useCallback(async (targetId: string) => {
    if (!targetId) {
      setSets([]);
      return;
    }
    try {
      const result = await p3Api.listMappingSets(targetId);
      setSets(result.items);
    } catch (err) {
      setError(formatApiError(err));
    }
  }, []);

  const openSet = useCallback(async (setId: string) => {
    try {
      const detail = await p3Api.getMappingSet(setId);
      setSelectedSet(detail);
    } catch (err) {
      setError(formatApiError(err));
    }
  }, []);

  async function generate() {
    setError(null);
    setNotice(null);
    const target = analysisId.trim();
    if (!target) {
      setError(t("profile.mapping.analysisIdRequired"));
      return;
    }
    setBusy(true);
    try {
      const created = await p3Api.generateMapping(target);
      setNotice(t("profile.mapping.generated", { version: created.version }));
      await loadSets(target);
      await openSet(created.id);
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  async function loadVersions() {
    setError(null);
    const target = analysisId.trim();
    if (!target) {
      setError(t("profile.mapping.analysisIdRequired"));
      return;
    }
    await loadSets(target);
  }

  async function review(row: MappingRow, action: "approve" | "reject" | "select") {
    if (!selectedSet) return;
    setError(null);
    setNotice(null);
    const body: Record<string, unknown> = { action };
    if (action === "select") {
      const target = skillId.trim();
      if (!target) {
        setError(t("profile.mapping.skillIdRequired"));
        return;
      }
      body.skill_ids = [target];
    }
    if (note.trim()) body.note = note.trim();
    setBusy(true);
    try {
      await p3Api.reviewMappingRow(selectedSet.id, row.id, body);
      setNotice(t("profile.mapping.reviewed"));
      setNote("");
      setSkillId("");
      await openSet(selectedSet.id);
      if (analysisId.trim()) await loadSets(analysisId.trim());
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  async function confirmSet() {
    if (!selectedSet) return;
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const confirmed = await p3Api.confirmMappingSet(selectedSet.id);
      setNotice(t("profile.mapping.confirmed", { version: confirmed.version }));
      await openSet(confirmed.id);
      if (analysisId.trim()) await loadSets(analysisId.trim());
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  const rows = selectedSet?.rows ?? [];

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}

      <Panel
        title={t("profile.mapping.title")}
        description={t("profile.mapping.description")}
        testId="mapping-panel"
      >
        <div className="inline-form wrap">
          <Field label={t("profile.mapping.analysisIdLabel")}>
            <input
              value={analysisId}
              onChange={(event) => setAnalysisId(event.target.value)}
              placeholder={t("profile.mapping.analysisIdPlaceholder")}
              className="mono"
              data-testid="mapping-analysis-input"
            />
          </Field>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void generate()}
            disabled={busy}
            data-testid="mapping-generate-button"
          >
            {busy ? t("profile.mapping.generating") : t("profile.mapping.generateButton")}
          </button>
          <button
            type="button"
            className="btn"
            onClick={() => void loadVersions()}
            disabled={busy}
            data-testid="mapping-list-button"
          >
            {t("profile.mapping.listTitle", { count: sets.length })}
          </button>
        </div>
      </Panel>

      <Panel title={t("profile.mapping.listTitle", { count: sets.length })} testId="mapping-set-list-panel">
        {sets.length === 0 ? (
          <EmptyState>{t("profile.mapping.listEmpty")}</EmptyState>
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
              {sets.map((set) => (
                <tr key={set.id}>
                  <td>{t("common.versionTag", { n: set.version })}</td>
                  <td>
                    <Badge tone={set.status === "active" ? "ok" : set.status === "draft" ? "warn" : "neutral"}>
                      {enumLabel("mappingSetStatus", set.status)}
                    </Badge>
                  </td>
                  <td>{set.created_at}</td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-small"
                      onClick={() => void openSet(set.id)}
                      disabled={busy}
                      data-testid={"mapping-set-select-" + set.id}
                    >
                      {t("profile.mapping.viewRows")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>

      {selectedSet ? (
        <Panel
          title={t("profile.mapping.detailTitle", { version: selectedSet.version })}
          description={t("profile.mapping.versionOption", {
            version: selectedSet.version,
            status: enumLabel("mappingSetStatus", selectedSet.status),
          })}
          actions={
            selectedSet.status === "draft" ? (
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => void confirmSet()}
                disabled={busy}
                data-testid="mapping-confirm-button"
              >
                {t("profile.mapping.confirmSet")}
              </button>
            ) : null
          }
          testId="mapping-set-detail-panel"
        >
          <div className="inline-form wrap">
            <Field label={t("profile.mapping.skillIdLabel")}>
              <input
                value={skillId}
                onChange={(event) => setSkillId(event.target.value)}
                className="mono"
              />
            </Field>
            <Field label={t("profile.mapping.reviewNoteLabel")}>
              <input value={note} onChange={(event) => setNote(event.target.value)} />
            </Field>
          </div>
          <h3>{t("profile.mapping.rowsTitle", { count: rows.length })}</h3>
          {rows.length === 0 ? (
            <EmptyState>{t("profile.mapping.rowsEmpty")}</EmptyState>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("profile.mapping.colRequirement")}</th>
                  <th>{t("profile.mapping.colStatus")}</th>
                  <th>{t("profile.mapping.colMethod")}</th>
                  <th>{t("profile.mapping.colConfidence")}</th>
                  <th>{t("profile.mapping.colReview")}</th>
                  <th>{t("profile.mapping.colSkill")}</th>
                  <th>{t("profile.mapping.colActions")}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.id}>
                    <td>
                      <strong>{row.requirement_name}</strong>
                      <div className="muted">
                        {t("profile.mapping.requirementIdLabel", { value: row.requirement_id })}
                      </div>
                    </td>
                    <td>
                      <Badge tone="neutral">{enumLabel("mappingStatus", row.mapping_status)}</Badge>
                    </td>
                    <td>{enumLabel("mappingMatchMethod", row.match_method)}</td>
                    <td>{enumLabel("mappingConfidence", row.confidence)}</td>
                    <td>{enumLabel("mappingReviewStatus", row.review_status)}</td>
                    <td className="mono">{row.skill_key ?? row.skill_id ?? t("common.dash")}</td>
                    <td>
                      <div className="row-actions">
                        <button
                          type="button"
                          className="btn btn-small"
                          onClick={() => void review(row, "approve")}
                          disabled={busy}
                          data-testid={"mapping-approve-" + row.id}
                        >
                          {t("profile.mapping.approveButton")}
                        </button>
                        <button
                          type="button"
                          className="btn btn-small"
                          onClick={() => void review(row, "reject")}
                          disabled={busy}
                          data-testid={"mapping-reject-" + row.id}
                        >
                          {t("profile.mapping.rejectButton")}
                        </button>
                        <button
                          type="button"
                          className="btn btn-small"
                          onClick={() => void review(row, "select")}
                          disabled={busy}
                          data-testid={"mapping-select-" + row.id}
                        >
                          {t("profile.mapping.selectButton")}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Panel>
      ) : null}
    </div>
  );
}
