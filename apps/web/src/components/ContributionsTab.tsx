"use client";

import { useCallback, useEffect, useState } from "react";
import {
  api,
  errorMessage,
  formatTime,
  SOURCE_TYPE_LABELS,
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

interface Props {
  projectId: string;
}

const AI_LEVELS = ["none", "limited", "substantial", "dominant"];
const PROFICIENCY_LEVELS = [
  "",
  "novice",
  "advanced_beginner",
  "competent",
  "proficient",
  "expert",
];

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
  const [error, setError] = useState<string | null>(null);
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
      setError(errorMessage(err));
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
      setError("责任领域不能为空");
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
      setNotice(
        `已创建贡献声明 v${created.version_number}（user_declared 语义；不计算贡献百分比、不产生 system_verified 标记）`,
      );
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}
      <Notice tone="info">
        贡献声明一律为 user_declared 语义；不根据 Git Author、Commit 数量或行数自动计算贡献百分比。
      </Notice>
      <Panel
        title="新建贡献声明版本"
        description="每次提交创建新版本（Project 内版本号 max+1），保留历史；关联证据必须全部属于本项目。"
        testId="contribution-create-panel"
      >
        <div className="form-grid form-grid-2">
          <Field label="责任领域 (1..200)">
            <input
              value={area}
              onChange={(event) => setArea(event.target.value)}
              maxLength={200}
              placeholder="例如：后端 API 与数据模型"
              data-testid="contribution-area-input"
            />
          </Field>
          <Field label="AI 辅助程度">
            <select value={aiLevel} onChange={(event) => setAiLevel(event.target.value)}>
              {AI_LEVELS.map((level) => (
                <option key={level} value={level}>
                  {level}
                </option>
              ))}
            </select>
          </Field>
          <Field label="自评熟练度（可选）">
            <select
              value={proficiency}
              onChange={(event) => setProficiency(event.target.value)}
            >
              {PROFICIENCY_LEVELS.map((level) => (
                <option key={level || "none"} value={level}>
                  {level || "（未声明）"}
                </option>
              ))}
            </select>
          </Field>
          <Field label="父声明版本（可选）">
            <select
              value={parentId}
              onChange={(event) => setParentId(event.target.value)}
              data-testid="contribution-parent-select"
            >
              <option value="">无（v1 起点）</option>
              {contributions.map((item) => (
                <option key={item.id} value={item.id}>
                  v{item.version_number} · {item.responsibility_area}
                </option>
              ))}
            </select>
          </Field>
          <Field label="声明任务（每行一条）">
            <textarea rows={2} value={tasks} onChange={(event) => setTasks(event.target.value)} />
          </Field>
          <Field label="设计决策（每行一条）">
            <textarea
              rows={2}
              value={decisions}
              onChange={(event) => setDecisions(event.target.value)}
            />
          </Field>
          <Field label="实现工作（每行一条）">
            <textarea
              rows={2}
              value={implementation}
              onChange={(event) => setImplementation(event.target.value)}
            />
          </Field>
          <Field label="测试工作（每行一条）">
            <textarea rows={2} value={testing} onChange={(event) => setTesting(event.target.value)} />
          </Field>
          <Field label="评审工作（每行一条）">
            <textarea rows={2} value={reviews} onChange={(event) => setReviews(event.target.value)} />
          </Field>
          <Field label="备注（可选）">
            <textarea rows={2} value={notes} onChange={(event) => setNotes(event.target.value)} />
          </Field>
        </div>
        <div className="field">
          <span className="field-label">关联证据（≤200，禁止重复；{relatedIds.length} 已选）</span>
          {evidence.length === 0 ? (
            <EmptyState>当前项目暂无证据可关联。</EmptyState>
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
                    {SOURCE_TYPE_LABELS[item.source_type] ?? item.source_type}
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
          {busy ? "提交中…" : "创建贡献声明"}
        </button>
      </Panel>

      <Panel title={`贡献声明历史 (${contributions.length})`} testId="contribution-list-panel">
        {contributions.length === 0 ? (
          <EmptyState>还没有贡献声明。</EmptyState>
        ) : (
          <div className="list-stack">
            {contributions.map((item) => (
              <article key={item.id} className="list-card column" data-testid={`contribution-card-${item.id}`}>
                <div className="list-card-title">
                  <strong>v{item.version_number} · {item.responsibility_area}</strong>
                  <Badge tone="user">用户声明</Badge>
                  <Badge tone="neutral">AI 辅助：{item.ai_assistance_level}</Badge>
                  {item.self_assessed_proficiency ? (
                    <Badge tone="neutral">熟练度：{item.self_assessed_proficiency}</Badge>
                  ) : null}
                </div>
                <div className="meta-row">
                  <span>声明 ID {item.id}</span>
                  <span>父版本：{item.parent_contribution_id ? item.parent_contribution_id : "—"}</span>
                  <span>创建：{formatTime(item.created_at)}</span>
                </div>
                <div className="claim-columns">
                  <div>
                    <span className="field-label">任务</span>
                    <p>{item.claimed_tasks.join("；") || "—"}</p>
                  </div>
                  <div>
                    <span className="field-label">设计决策</span>
                    <p>{item.claimed_design_decisions.join("；") || "—"}</p>
                  </div>
                  <div>
                    <span className="field-label">实现</span>
                    <p>{item.claimed_implementation.join("；") || "—"}</p>
                  </div>
                  <div>
                    <span className="field-label">测试</span>
                    <p>{item.claimed_testing.join("；") || "—"}</p>
                  </div>
                  <div>
                    <span className="field-label">评审</span>
                    <p>{item.claimed_reviews.join("；") || "—"}</p>
                  </div>
                </div>
                {item.notes ? <p>{item.notes}</p> : null}
                <div className="meta-row">
                  <span>
                    关联证据：
                    {item.related_evidence_ids.length > 0
                      ? item.related_evidence_ids.join(", ")
                      : "无"}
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
