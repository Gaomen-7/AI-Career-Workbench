"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiError,
  interviewPracticeApi,
  type CareerPackBlock,
  type CareerPackSection,
  type InterviewAnswer,
  type InterviewPracticeSummary,
  type PracticeStatus,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Notice, type BadgeTone } from "@/components/ui";
import { enumLabel, formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";

const EMPTY_ANSWER: InterviewAnswer = {
  situation: null,
  task: null,
  action: null,
  result: null,
  free_text: null,
  notes: null,
};

function statusTone(status: PracticeStatus): BadgeTone {
  return status === "practiced" ? "ok" : "warn";
}

function cleanAnswerText(value: string | null): string | null {
  if (value === null) return null;
  const cleaned = value.trim();
  return cleaned.length > 0 ? cleaned : null;
}

function PracticeRow({
  label,
  value,
  testId,
}: {
  label: string;
  value: string | null;
  testId: string;
}) {
  if (!value) return null;
  return (
    <div className="meta-row" data-testid={testId}>
      <span className="field-label">{label}</span>
      <span style={{ whiteSpace: "pre-wrap" }}>{value}</span>
    </div>
  );
}

export default function InterviewPracticePanel({
  packId,
  packStatus,
  packFresh,
  sections,
}: {
  packId: string;
  packStatus: string;
  packFresh: boolean;
  sections: CareerPackSection[];
}) {
  const questionBlocks: CareerPackBlock[] =
    sections.find((item) => item.code === "interview_prep")?.blocks ?? [];

  const [practices, setPractices] = useState<Record<string, InterviewPracticeSummary>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [editingKey, setEditingKey] = useState("");
  const [editingRecord, setEditingRecord] = useState<InterviewPracticeSummary | null>(null);
  const [status, setStatus] = useState<PracticeStatus>("practiced");
  const [situation, setSituation] = useState("");
  const [task, setTask] = useState("");
  const [action, setAction] = useState("");
  const [result, setResult] = useState("");
  const [freeText, setFreeText] = useState("");
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const actionLock = useRef(false);

  const writable = packStatus === "confirmed" && packFresh;

  const applyError = useCallback((err: unknown) => {
    setError(formatApiError(err));
    if (!(err instanceof ApiError)) return;
    switch (err.code) {
      case "practice_already_exists":
        setHint(t("interview.errorAlreadyExists"));
        break;
      case "career_pack_stale":
        setHint(t("interview.errorPracticeStale"));
        break;
      case "career_pack_superseded":
      case "career_pack_not_confirmed":
        setHint(t("interview.errorPracticeSuperseded"));
        break;
      case "version_conflict":
        setHint(t("interview.errorVersionConflict"));
        break;
      case "validation_error":
        setHint(t("interview.errorValidation"));
        break;
      default:
        setHint(t("interview.errorGeneric"));
        break;
    }
  }, []);

  const loadPractices = useCallback(async () => {
    setLoading(true);
    try {
      const listed = await interviewPracticeApi.listPractices({ careerPackId: packId });
      const map: Record<string, InterviewPracticeSummary> = {};
      for (const item of listed.items) map[item.question_key] = item;
      setPractices(map);
    } catch (err) {
      applyError(err);
    } finally {
      setLoading(false);
    }
  }, [applyError, packId]);

  useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(() => {
      setPractices({});
      setEditingKey("");
      setEditingRecord(null);
      setError(null);
      setHint(null);
      setNotice(null);
      void (async () => {
        try {
          const listed = await interviewPracticeApi.listPractices({ careerPackId: packId });
          if (cancelled) return;
          const map: Record<string, InterviewPracticeSummary> = {};
          for (const item of listed.items) map[item.question_key] = item;
          setPractices(map);
        } catch (err) {
          if (!cancelled) applyError(err);
        } finally {
          setLoading(false);
        }
      })();
    }, 0);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [packId, applyError]);

  function startPractice(block: CareerPackBlock) {
    if (!writable) return;
    const existing = practices[block.block_id] ?? null;
    const answer = existing ? existing.answer : EMPTY_ANSWER;
    setEditingKey(block.block_id);
    setEditingRecord(existing);
    setStatus(existing ? existing.status : "practiced");
    setSituation(answer.situation ?? "");
    setTask(answer.task ?? "");
    setAction(answer.action ?? "");
    setResult(answer.result ?? "");
    setFreeText(answer.free_text ?? "");
    setNotes(answer.notes ?? "");
    setError(null);
    setHint(null);
    setNotice(null);
  }

  function closeEditor() {
    setEditingKey("");
    setEditingRecord(null);
  }

  function upsertPractice(saved: InterviewPracticeSummary) {
    setPractices((current) => ({ ...current, [saved.question_key]: saved }));
  }

  async function savePractice(questionKey: string) {
    if (!writable || actionLock.current) return;
    const answer: InterviewAnswer = {
      situation: cleanAnswerText(situation),
      task: cleanAnswerText(task),
      action: cleanAnswerText(action),
      result: cleanAnswerText(result),
      free_text: cleanAnswerText(freeText),
      notes: cleanAnswerText(notes),
    };
    if (!answer.situation && !answer.task && !answer.action && !answer.result && !answer.free_text) {
      setHint(t("interview.blankAnswer"));
      return;
    }
    actionLock.current = true;
    setBusy(true);
    setError(null);
    setHint(null);
    setNotice(null);
    try {
      let saved: InterviewPracticeSummary;
      if (editingRecord) {
        saved = await interviewPracticeApi.updatePractice(editingRecord.id, {
          expected_updated_at: editingRecord.updated_at,
          status,
          answer,
        });
      } else {
        saved = await interviewPracticeApi.createPractice({
          career_pack_id: packId,
          question_key: questionKey,
          status,
          answer,
        });
      }
      upsertPractice(saved);
      setEditingKey("");
      setEditingRecord(null);
      setNotice(t("interview.saved"));
    } catch (err) {
      applyError(err);
      if (err instanceof ApiError && err.code === "version_conflict" && editingRecord) {
        try {
          const latest = await interviewPracticeApi.getPractice(editingRecord.id);
          upsertPractice(latest);
          setEditingRecord(latest);
          setStatus(latest.status);
          setSituation(latest.answer.situation ?? "");
          setTask(latest.answer.task ?? "");
          setAction(latest.answer.action ?? "");
          setResult(latest.answer.result ?? "");
          setFreeText(latest.answer.free_text ?? "");
          setNotes(latest.answer.notes ?? "");
        } catch {
          // keep the conflict hint; user may refresh
        }
      } else if (err instanceof ApiError && err.code === "practice_already_exists") {
        await loadPractices();
        closeEditor();
      }
    } finally {
      setBusy(false);
      actionLock.current = false;
    }
  }

  return (
    <div className="sub-panel" data-testid="interview-practice-panel">
      <h3>{t("interview.title")}</h3>
      <p className="muted">{t("interview.description")}</p>
      <p className="muted">{t("interview.ownerNote")}</p>
      {!writable ? <Notice tone="warn">{t("interview.staleNotice")}</Notice> : null}
      <ErrorBanner message={error} />
      {hint ? <Notice tone="warn">{hint}</Notice> : null}
      {notice ? <Notice tone="ok">{notice}</Notice> : null}
      <div className="row-actions">
        <button
          type="button"
          className="btn btn-small"
          onClick={() => void loadPractices()}
          disabled={loading || busy}
          data-testid="interview-refresh-button"
        >
          {t("interview.refresh")}
        </button>
        {loading ? <span className="muted">{t("common.loading")}</span> : null}
      </div>

      {questionBlocks.length === 0 ? (
        <EmptyState>{t("interview.noQuestions")}</EmptyState>
      ) : (
        <div className="list-stack">
          {questionBlocks.map((block) => {
            const record = practices[block.block_id] ?? null;
            const isEditing = editingKey === block.block_id;
            return (
              <div
                key={block.block_id}
                className="sub-panel"
                data-testid={"interview-question-" + block.block_id}
                data-question-key={block.block_id}
              >
                <div className="meta-row">
                  <strong>{block.title}</strong>
                  <Badge tone="neutral">{enumLabel("careerPackBlockKind", block.kind)}</Badge>
                  {record ? (
                    <Badge tone={statusTone(record.status)}>
                      {enumLabel("practiceStatus", record.status)}
                    </Badge>
                  ) : (
                    <Badge tone="neutral">{t("interview.practiceStatusNone")}</Badge>
                  )}
                  {record?.stale ? <Badge tone="danger">{t("interview.recordStale")}</Badge> : null}
                </div>
                <div className="meta-row">
                  {block.provenance.map((entry, index) => (
                    <Badge key={entry.ref_type + ":" + entry.ref_id + ":" + index} tone="neutral">
                      {entry.label}
                    </Badge>
                  ))}
                </div>
                <pre
                  className="code-block"
                  style={{ whiteSpace: "pre-wrap" }}
                  data-testid={"interview-question-text-" + block.block_id}
                >
                  {block.content}
                </pre>
                <p className="muted">{t("interview.frameworkHint")}</p>

                {record && !isEditing ? (
                  <div className="sub-panel" data-testid={"interview-record-" + block.block_id}>
                    <div className="meta-row">
                      <span>{t("interview.packVersionLabel", { version: record.career_pack_version ?? 0 })}</span>
                      {record.requirement_name ? <Badge tone="neutral">{record.requirement_name}</Badge> : null}
                      <span>{t("interview.updatedAtLabel", { value: formatInstant(record.updated_at) })}</span>
                    </div>
                    <PracticeRow
                      label={t("interview.situation")}
                      value={record.answer.situation}
                      testId={block.block_id + "-out-situation"}
                    />
                    <PracticeRow
                      label={t("interview.task")}
                      value={record.answer.task}
                      testId={block.block_id + "-out-task"}
                    />
                    <PracticeRow
                      label={t("interview.action")}
                      value={record.answer.action}
                      testId={block.block_id + "-out-action"}
                    />
                    <PracticeRow
                      label={t("interview.result")}
                      value={record.answer.result}
                      testId={block.block_id + "-out-result"}
                    />
                    <PracticeRow
                      label={t("interview.freeText")}
                      value={record.answer.free_text}
                      testId={block.block_id + "-out-free"}
                    />
                    {record.answer.notes ? (
                      <Notice tone="info">
                        <span>{record.answer.notes}</span>
                      </Notice>
                    ) : null}
                    {writable ? (
                      <div className="row-actions">
                        <button
                          type="button"
                          className="btn btn-small"
                          onClick={() => startPractice(block)}
                          disabled={busy}
                          data-testid={"interview-edit-" + block.block_id}
                        >
                          {t("interview.editPractice")}
                        </button>
                      </div>
                    ) : null}
                  </div>
                ) : null}

                {!record && !isEditing && writable ? (
                  <div className="row-actions">
                    <button
                      type="button"
                      className="btn btn-small btn-primary"
                      onClick={() => startPractice(block)}
                      data-testid={"interview-start-" + block.block_id}
                    >
                      {t("interview.startPractice")}
                    </button>
                  </div>
                ) : null}

                {isEditing ? (
                  <div className="sub-panel" data-testid={"interview-editor-" + block.block_id}>
                    <h4>{t("interview.starLegend")}</h4>
                    <div className="form-grid form-grid-2">
                      <label className="field">
                        <span className="field-label">{t("interview.situation")}</span>
                        <textarea
                          rows={2}
                          value={situation}
                          onChange={(event) => setSituation(event.target.value)}
                          data-testid={"interview-input-situation-" + block.block_id}
                        />
                      </label>
                      <label className="field">
                        <span className="field-label">{t("interview.task")}</span>
                        <textarea
                          rows={2}
                          value={task}
                          onChange={(event) => setTask(event.target.value)}
                          data-testid={"interview-input-task-" + block.block_id}
                        />
                      </label>
                      <label className="field">
                        <span className="field-label">{t("interview.action")}</span>
                        <textarea
                          rows={3}
                          value={action}
                          onChange={(event) => setAction(event.target.value)}
                          data-testid={"interview-input-action-" + block.block_id}
                        />
                      </label>
                      <label className="field">
                        <span className="field-label">{t("interview.result")}</span>
                        <textarea
                          rows={2}
                          value={result}
                          onChange={(event) => setResult(event.target.value)}
                          data-testid={"interview-input-result-" + block.block_id}
                        />
                      </label>
                    </div>
                    <label className="field">
                      <span className="field-label">{t("interview.freeText")}</span>
                      <textarea
                        rows={3}
                        value={freeText}
                        onChange={(event) => setFreeText(event.target.value)}
                        data-testid={"interview-input-free-" + block.block_id}
                      />
                    </label>
                    <label className="field">
                      <span className="field-label">{t("interview.notes")}</span>
                      <textarea
                        rows={2}
                        value={notes}
                        onChange={(event) => setNotes(event.target.value)}
                        data-testid={"interview-input-notes-" + block.block_id}
                      />
                    </label>
                    <label className="field">
                      <span className="field-label">{t("interview.statusLabel")}</span>
                      <select
                        value={status}
                        onChange={(event) =>
                          setStatus(event.target.value === "needs_improvement" ? "needs_improvement" : "practiced")
                        }
                        data-testid={"interview-status-select-" + block.block_id}
                      >
                        <option value="practiced">{t("interview.statusPracticed")}</option>
                        <option value="needs_improvement">{t("interview.statusNeedsImprovement")}</option>
                      </select>
                    </label>
                    <div className="row-actions">
                      <button
                        type="button"
                        className="btn btn-small btn-primary"
                        onClick={() => void savePractice(block.block_id)}
                        disabled={busy}
                        data-testid={"interview-save-" + block.block_id}
                      >
                        {busy ? t("interview.saving") : t("interview.saveButton")}
                      </button>
                      <button
                        type="button"
                        className="btn btn-small"
                        onClick={closeEditor}
                        disabled={busy}
                        data-testid={"interview-cancel-" + block.block_id}
                      >
                        {t("interview.cancel")}
                      </button>
                    </div>
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}