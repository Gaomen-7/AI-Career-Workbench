"use client";

import { useCallback, useEffect, useState } from "react";
import {
  api,
  AUDIT_STATUS_LABELS,
  EVIDENCE_TYPE_LABELS,
  errorMessage,
  formatTime,
  ROLE_LABELS,
  shortSha,
  SOURCE_TYPE_LABELS,
  type Audit,
  type AuditOutput,
  type AuditSection,
  type Evidence,
} from "@/lib/api";
import {
  Badge,
  EmptyState,
  ErrorBanner,
  Notice,
  Panel,
  sourceTone,
} from "@/components/ui";

interface Props {
  projectId: string;
}

const CONTENT_SECTIONS: Array<{ key: string; label: string }> = [
  { key: "project_overview", label: "项目概览" },
  { key: "goals", label: "目标" },
  { key: "architecture_summary", label: "架构摘要" },
  { key: "implementation_summary", label: "实现摘要" },
  { key: "engineering_decisions", label: "工程决策" },
  { key: "testing_summary", label: "测试摘要" },
  { key: "issues_and_resolutions", label: "问题与解决" },
  { key: "contribution_summary", label: "贡献摘要" },
  { key: "limitations", label: "局限" },
  { key: "risks", label: "风险" },
];

function statusTone(status: string): "ok" | "warn" | "danger" | "neutral" {
  if (status === "confirmed") return "ok";
  if (status === "review_required") return "warn";
  if (status === "failed") return "danger";
  return "neutral";
}

function isAuditSection(value: unknown): value is AuditSection {
  return (
    typeof value === "object" &&
    value !== null &&
    Array.isArray((value as { items?: unknown }).items)
  );
}

export function AuditOutputView({ audit }: { audit: Audit }) {
  const output: AuditOutput | null = audit.output_json;
  if (!output) {
    return <EmptyState>该审计版本没有输出内容（status={audit.status}）。</EmptyState>;
  }
  const links = output.evidence_links;
  const unverified = output.unverified_claims;
  return (
    <div className="audit-output">
      {CONTENT_SECTIONS.map((section) => {
        const value = output[section.key];
        if (!isAuditSection(value)) return null;
        return (
          <article key={section.key} className="claim-section">
            <h4>{section.label}</h4>
            {value.items.length === 0 ? (
              <p className="muted">（无结论项）</p>
            ) : (
              value.items.map((item) => (
                <div key={item.claim_key} className="claim-item">
                  <div className="meta-row">
                    <span className="mono">{item.claim_key}</span>
                    <Badge
                      tone={
                        item.verification_marker === "evidence_linked"
                          ? "ok"
                          : item.verification_marker === "user_declared"
                            ? "user"
                            : "warn"
                      }
                    >
                      {item.verification_marker}
                    </Badge>
                  </div>
                  <p>{item.claim}</p>
                  <div className="meta-row">
                    <span>
                      关联证据：
                      {item.evidence_ids.length > 0 ? item.evidence_ids.join(", ") : "无"}
                    </span>
                  </div>
                </div>
              ))
            )}
            {value.missing_information.length > 0 ? (
              <div className="meta-row">
                <span>缺失信息：{value.missing_information.join("；")}</span>
              </div>
            ) : null}
          </article>
        );
      })}
      {links && Array.isArray(links.items) ? (
        <details className="sub-panel">
          <summary>evidence_links（{links.items.length} 条链接）</summary>
          <table className="data-table">
            <thead>
              <tr>
                <th>claim_key</th>
                <th>evidence_id</th>
                <th>link_role</th>
              </tr>
            </thead>
            <tbody>
              {links.items.map((link) => (
                <tr key={`${link.claim_key}-${link.evidence_id}`}>
                  <td className="mono">{link.claim_key}</td>
                  <td className="mono">{shortSha(link.evidence_id)}</td>
                  <td>
                    <Badge
                      tone={
                        link.link_role === "supports"
                          ? "ok"
                          : link.link_role === "contradicts"
                            ? "danger"
                            : "neutral"
                      }
                    >
                      {ROLE_LABELS[link.link_role] ?? link.link_role}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      ) : null}
      {unverified && Array.isArray(unverified.items) ? (
        <div className="sub-panel">
          <strong>未验证/待审阅结论（{unverified.items.length}）</strong>
          {unverified.items.length === 0 ? (
            <p className="muted">无</p>
          ) : (
            <ul>
              {unverified.items.map((item) => (
                <li key={item.claim_key}>
                  <span className="mono">{item.claim_key}</span>：{item.reason}
                </li>
              ))}
            </ul>
          )}
        </div>
      ) : null}
    </div>
  );
}

export default function AuditsTab({ projectId }: Props) {
  const [audits, setAudits] = useState<Audit[]>([]);
  const [evidence, setEvidence] = useState<Evidence[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [parentId, setParentId] = useState("");
  const [selectedAuditId, setSelectedAuditId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [auditResult, evidenceResult] = await Promise.all([
        api.listAudits(projectId),
        api.listEvidence(projectId),
      ]);
      setAudits(auditResult.items);
      setEvidence(evidenceResult.items);
      setSelectedAuditId((current) => {
        if (current && auditResult.items.some((item) => item.id === current)) return current;
        return auditResult.items[0]?.id ?? "";
      });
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

  function toggleEvidence(id: string) {
    setSelectedIds((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  }

  async function createAudit() {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const audit = await api.createAudit(
        projectId,
        selectedIds,
        parentId || null,
      );
      setParentId("");
      setNotice(
        audit.status === "failed"
          ? "Fixture 生成异常：已持久化 failed 版本（可追溯），未产生输出"
          : `已创建 v${audit.version_number}（待审阅；未确认前不是最终档案）`,
      );
      await load();
      setSelectedAuditId(audit.id);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function confirmAudit(audit: Audit) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const confirmed = await api.confirmAudit(audit.id);
      setNotice(`已确认 v${confirmed.version_number}：output_json 未被修改；确认表示接受内容，不等于系统证明全部陈述为真`);
      await load();
      setSelectedAuditId(confirmed.id);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const selectedAudit = audits.find((item) => item.id === selectedAuditId) ?? null;

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}
      <Panel
        title="生成 Fixture/Rule 审计版本"
        description="确定性、离线、无真实 LLM；生成异常会持久化 failed 版本并返回 201。 Provider: Fixture/Rule。"
        testId="audit-create-panel"
      >
        <div className="field">
          <span className="field-label">选择纳入输入清单的 Evidence（{selectedIds.length} 已选）</span>
          {evidence.length === 0 ? (
            <EmptyState>当前项目还没有证据；可先创建空证据清单的审计。</EmptyState>
          ) : (
            <div className="checkbox-grid">
              {evidence.map((item) => (
                <label key={item.id} className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={selectedIds.includes(item.id)}
                    onChange={() => toggleEvidence(item.id)}
                    data-testid={`audit-evidence-checkbox-${item.id}`}
                  />
                  <Badge tone={sourceTone(item.source_type)}>
                    {SOURCE_TYPE_LABELS[item.source_type] ?? item.source_type}
                  </Badge>
                  <span>
                    [{EVIDENCE_TYPE_LABELS[item.evidence_type] ?? item.evidence_type}] {item.title}
                  </span>
                </label>
              ))}
            </div>
          )}
        </div>
        <div className="inline-form wrap">
          <label className="field inline-field">
            <span className="field-label">父审计版本（可选，用于新版本）</span>
            <select
              value={parentId}
              onChange={(event) => setParentId(event.target.value)}
              data-testid="audit-parent-select"
            >
              <option value="">无（新起点）</option>
              {audits.map((audit) => (
                <option key={audit.id} value={audit.id}>
                  v{audit.version_number} · {AUDIT_STATUS_LABELS[audit.status] ?? audit.status}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void createAudit()}
            disabled={busy}
            data-testid="audit-create-button"
          >
            {busy ? "生成中…" : "生成审计版本"}
          </button>
        </div>
      </Panel>

      <Panel
        title={`审计版本历史 (${audits.length})`}
        description="未确认（review_required）版本明确标记为未确认；只有 confirmed 版本才作为 Dossier 中最新确认档案。"
        testId="audit-list-panel"
      >
        {audits.length === 0 ? (
          <EmptyState>还没有审计版本。</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>版本</th>
                <th>状态</th>
                <th>Provider</th>
                <th>指纹</th>
                <th>创建时间</th>
                <th>确认时间</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              {audits.map((audit) => (
                <tr
                  key={audit.id}
                  className={audit.id === selectedAuditId ? "row-active" : ""}
                >
                  <td>v{audit.version_number}</td>
                  <td>
                    <Badge tone={statusTone(audit.status)}>
                      {AUDIT_STATUS_LABELS[audit.status] ?? audit.status}
                    </Badge>
                  </td>
                  <td>Fixture/Rule</td>
                  <td className="mono">{shortSha(audit.input_fingerprint)}</td>
                  <td>{formatTime(audit.created_at)}</td>
                  <td>{formatTime(audit.confirmed_at)}</td>
                  <td>
                    <div className="row-actions">
                      <button
                        type="button"
                        className="btn btn-small"
                        onClick={() => setSelectedAuditId(audit.id)}
                        data-testid={`audit-select-${audit.id}`}
                      >
                        查看
                      </button>
                      {audit.status === "review_required" ? (
                        <button
                          type="button"
                          className="btn btn-small btn-primary"
                          disabled={busy}
                          onClick={() => void confirmAudit(audit)}
                          data-testid={`audit-confirm-${audit.id}`}
                        >
                          确认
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

      {selectedAudit ? (
        <Panel
          title={`审计详情 · v${selectedAudit.version_number}`}
          description={`Provider：Fixture/Rule（${selectedAudit.provider_name} / ${selectedAudit.provider_version} / ${selectedAudit.template_version}）`}
          testId="audit-detail-panel"
        >
          {selectedAudit.status !== "confirmed" ? (
            <Notice tone="warn">
              未确认：当前状态为 {AUDIT_STATUS_LABELS[selectedAudit.status] ?? selectedAudit.status}
              ，仅用于审阅，不是最终确认档案。
            </Notice>
          ) : (
            <Notice tone="ok">
              用户已确认（confirmed）。确认语义 = 用户接受档案内容，≠ 系统独立证明全部陈述为真实。
            </Notice>
          )}
          <div className="meta-row">
            <span>input_fingerprint：<span className="mono break-all">{selectedAudit.input_fingerprint}</span></span>
            <span>generated_at：{formatTime(selectedAudit.generated_at)}</span>
            <span>confirmed_at：{formatTime(selectedAudit.confirmed_at)}</span>
          </div>
          <details className="sub-panel">
            <summary>input_manifest_json</summary>
            <pre className="code-block">
              {JSON.stringify(selectedAudit.input_manifest_json, null, 2)}
            </pre>
          </details>
          <AuditOutputView audit={selectedAudit} />
        </Panel>
      ) : null}
    </div>
  );
}
