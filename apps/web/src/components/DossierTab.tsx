"use client";

import { useCallback, useEffect, useState } from "react";
import {
  api,
  AUDIT_STATUS_LABELS,
  EVIDENCE_TYPE_LABELS,
  errorMessage,
  formatTime,
  INTEGRITY_LABELS,
  shortSha,
  SNAPSHOT_STATUS_LABELS,
  SOURCE_TYPE_LABELS,
  type Audit,
  type Dossier,
} from "@/lib/api";
import {
  Badge,
  EmptyState,
  ErrorBanner,
  Notice,
  Panel,
  formatBytes,
  sourceTone,
  verificationTone,
} from "@/components/ui";
import { AuditOutputView } from "@/components/AuditsTab";

interface Props {
  projectId: string;
}

export default function DossierTab({ projectId }: Props) {
  const [dossier, setDossier] = useState<Dossier | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.getDossier(projectId);
      setDossier(result);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  if (loading && !dossier) {
    return <EmptyState>正在加载 Dossier…</EmptyState>;
  }
  if (!dossier) {
    return (
      <div className="tab-stack">
        <ErrorBanner message={error} />
        <button type="button" className="btn" onClick={() => void load()}>
          重试
        </button>
      </div>
    );
  }

  const truncation = dossier.truncation;
  const anyTruncated =
    truncation.snapshots ||
    truncation.evidence ||
    truncation.audit ||
    truncation.contributions ||
    truncation.repositories;
  const truncatedPartitions = [
    truncation.snapshots ? "snapshots" : null,
    truncation.contributions ? "contributions" : null,
    truncation.audit ? "audit" : null,
    truncation.evidence ? "evidence" : null,
    truncation.repositories ? "repositories" : null,
  ].filter((item): item is string => item !== null);
  const repoById = new Map(dossier.repositories.map((repo) => [repo.id, repo]));
  const latestConfirmed: Audit | null = dossier.audit.latest_confirmed;

  return (
    <div className="tab-stack" data-testid="dossier-panel">
      <ErrorBanner message={error} />
      <Notice tone="info">
        可信度分区展示且不合并：Git 元数据 / 系统验证 / Agent 报告 / 用户声明 / 用户上传；Fixture 输出
        (fixture_output) 与用户确认 (user_confirmation) 分开展示。未确认审计不会显示为最终确认档案。
      </Notice>
      {anyTruncated ? (
        <div data-testid="dossier-truncation-summary">
          <Notice tone="warn">
            响应已按确定性策略 {truncation.policy} 截断（{truncatedPartitions.join(" / ")}）。
            截断分区不代表数据为空；各分区截断状态在下方分别标示，total_count 与来源计数仍为真实全量值。
          </Notice>
        </div>
      ) : null}

      <Panel
        title="Engineering Practice Dossier"
        description={`项目：${dossier.project.name} · 状态：${dossier.project.status}`}
        actions={
          <button type="button" className="btn" onClick={() => void load()} data-testid="dossier-refresh-button">
            刷新
          </button>
        }
        testId="dossier-project-panel"
      >
        <dl className="kv-grid">
          <div>
            <dt>项目 ID</dt>
            <dd className="mono">{dossier.project.id}</dd>
          </div>
          <div>
            <dt>目标</dt>
            <dd>{dossier.project.goal ?? "—"}</dd>
          </div>
          <div>
            <dt>描述</dt>
            <dd>{dossier.project.description ?? "—"}</dd>
          </div>
          <div>
            <dt>技术栈</dt>
            <dd>{dossier.project.tech_stack.join(" / ") || "—"}</dd>
          </div>
          <div>
            <dt>创建时间</dt>
            <dd>{formatTime(dossier.project.created_at)}</dd>
          </div>
          <div>
            <dt>更新时间</dt>
            <dd>{formatTime(dossier.project.updated_at)}</dd>
          </div>
        </dl>
      </Panel>

      <Panel
        title={`关联仓库 (${dossier.repositories.length}${truncation.repositories ? "，已截断" : ""})`}
        description={
          truncation.repositories
            ? "关联仓库列表已按确定性排序截断显示（聚合硬上限或体积预算）；解除关联不破坏共享历史。"
            : "链接信息与仓库元数据；解除关联不破坏共享历史。"
        }
        testId="dossier-repositories-panel"
      >
        {truncation.repositories ? (
          <div data-testid="dossier-repositories-truncated-notice">
            <Notice tone="warn">
              关联仓库列表已截断：仅展示排序后的前 {dossier.repositories.length} 条，
              不代表未关联其他仓库（truncation.repositories=true）。
            </Notice>
          </div>
        ) : null}
        {dossier.repositories.length === 0 ? (
          <EmptyState>
            {truncation.repositories ? "关联仓库列表已被截断移除（truncation.repositories=true）。" : "尚未关联仓库。"}
          </EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>仓库</th>
                <th>规范化路径</th>
                <th>可用状态</th>
                <th>关联时间</th>
              </tr>
            </thead>
            <tbody>
              {dossier.repositories.map((repo) => (
                <tr key={repo.id}>
                  <td>{repo.name}</td>
                  <td className="mono path-text">{repo.path_normalized}</td>
                  <td>{repo.availability_status}</td>
                  <td>{formatTime(repo.link.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>

      <Panel
        title="快照摘要（每仓库最新 20 条）"
        description="显示 Commit SHA 与 Snapshot 时间；仅元数据，不读取 Blob 内容。"
        testId="dossier-snapshots-panel"
      >
        {truncation.snapshots ? (
          <div data-testid="dossier-snapshots-truncated-notice">
            <Notice tone="warn">
              快照摘要已按 P1 规则截断（truncation.snapshots=true）；各仓库 total_count 仍为真实全量值。
            </Notice>
          </div>
        ) : null}
        {dossier.snapshots.every((group) => group.items.length === 0) ? (
          <EmptyState>暂无快照。</EmptyState>
        ) : (
          <div className="list-stack">
            {dossier.snapshots.map((group) => (
              <div key={group.repository_id} className="sub-panel">
                <div className="meta-row">
                  <strong>{repoById.get(group.repository_id)?.name ?? group.repository_id}</strong>
                  <span>total_count：{group.total_count}</span>
                  <span>本页显示：{group.items.length}</span>
                </div>
                {group.items.length === 0 ? (
                  <p className="muted">
                    {truncation.snapshots
                      ? "（该仓库快照摘要已被截断；total_count 为真实值）"
                      : "（该仓库暂无快照）"}
                  </p>
                ) : (
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Commit SHA</th>
                        <th>状态</th>
                        <th>完整性</th>
                        <th>条目</th>
                        <th>元数据大小</th>
                        <th>导入时间</th>
                        <th>Snapshot 创建时间</th>
                      </tr>
                    </thead>
                    <tbody>
                      {group.items.map((rawItem) => {
                        const item = rawItem as Record<string, unknown>;
                        const id = String(item.id ?? "");
                        const snapshotStatus = String(item.snapshot_status ?? "");
                        const integrityStatus = String(item.integrity_status ?? "");
                        return (
                          <tr key={id}>
                            <td className="mono">{shortSha(String(item.commit_sha ?? ""))}</td>
                            <td>
                              <Badge tone={snapshotStatus === "available" ? "ok" : "warn"}>
                                {SNAPSHOT_STATUS_LABELS[snapshotStatus] ?? snapshotStatus}
                              </Badge>
                            </td>
                            <td>
                              <Badge tone={integrityStatus === "verified" ? "ok" : "warn"}>
                                {INTEGRITY_LABELS[integrityStatus] ?? integrityStatus}
                              </Badge>
                            </td>
                            <td>{String(item.file_count ?? "")}</td>
                            <td>
                              {formatBytes(
                                typeof item.metadata_bytes === "number"
                                  ? item.metadata_bytes
                                  : null,
                              )}
                            </td>
                            <td>{formatTime(String(item.imported_at ?? ""))}</td>
                            <td>{formatTime(String(item.created_at ?? ""))}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                )}
              </div>
            ))}
          </div>
        )}
      </Panel>

      <Panel
        title={`证据分区（total_count ${dossier.evidence.total_count}）`}
        description="最新 200 条 + 按来源计数 + 分页引用；不同来源/验证状态不合并。"
        testId="dossier-evidence-panel"
      >
        {truncation.evidence ? (
          <div data-testid="dossier-evidence-truncated-notice">
            <Notice tone="warn">
              证据列表已按 P4 规则截断（truncation.evidence=true）；total_count 与来源计数仍为真实全量值。
            </Notice>
          </div>
        ) : null}
        <div className="chip-row">
          {Object.entries(dossier.evidence.source_type_counts).map(([source, count]) => (
            <Badge key={source} tone={sourceTone(source)}>
              {SOURCE_TYPE_LABELS[source] ?? source}：{count}
            </Badge>
          ))}
        </div>
        <div className="meta-row">
          <span>
            分页引用：{dossier.evidence.pagination.endpoint} · limit=
            {dossier.evidence.pagination.limit} · offset={dossier.evidence.pagination.offset}
          </span>
          <span>本页显示：{dossier.evidence.items.length} / {dossier.evidence.total_count}</span>
        </div>
        {dossier.evidence.items.length === 0 ? (
          <EmptyState>暂无证据。</EmptyState>
        ) : (
          <div className="list-stack">
            {dossier.evidence.items.map((item) => (
              <article key={item.id} className="list-card column">
                <div className="list-card-title">
                  <strong>{item.title}</strong>
                  <Badge tone={sourceTone(item.source_type)}>
                    {SOURCE_TYPE_LABELS[item.source_type] ?? item.source_type}
                  </Badge>
                  <Badge tone={verificationTone(item.verification_status)}>
                    {item.verification_status}
                  </Badge>
                  <Badge tone="neutral">
                    {EVIDENCE_TYPE_LABELS[item.evidence_type] ?? item.evidence_type}
                  </Badge>
                </div>
                <div className="meta-row">
                  <span>来源引用：{item.source_reference}</span>
                  <span>创建：{formatTime(item.created_at)}</span>
                  <span>created_by：{item.created_by ?? "—"}</span>
                </div>
                {item.content_hash ? (
                  <div className="meta-row">
                    <span>content_hash：<span className="mono break-all">{item.content_hash}</span></span>
                  </div>
                ) : null}
              </article>
            ))}
          </div>
        )}
      </Panel>

      <Panel
        title="审计分区（最新 confirmed + 历史摘要）"
        description="fixture_output（Fixture/Rule 确定性输出）与 user_confirmation（用户确认状态）分开呈现。"
        testId="dossier-audit-panel"
      >
        {latestConfirmed ? (
          <div className="sub-panel">
            <div className="meta-row">
              <strong>最新确认档案 v{latestConfirmed.version_number}</strong>
              <Badge tone="ok">已确认</Badge>
              <Badge tone="fixture">Fixture/Rule · {latestConfirmed.provider_name}</Badge>
              <span>确认时间：{formatTime(latestConfirmed.confirmed_at)}</span>
            </div>
            <p className="muted">
              Provider {latestConfirmed.provider_name} / {latestConfirmed.provider_version} /
              模板 {latestConfirmed.template_version} · 指纹{" "}
              <span className="mono">{shortSha(latestConfirmed.input_fingerprint)}</span>
            </p>
            <Notice tone="info">
              用户确认仅表示接受档案内容，不等于系统独立证明全部陈述为真实；Fixture 输出非真实 LLM 生成。
            </Notice>
            <AuditOutputView audit={latestConfirmed} />
          </div>
        ) : truncation.audit ? (
          <div data-testid="dossier-audit-truncated-notice">
            <Notice tone="warn">
              最新确认档案因响应体积预算截断而未包含（truncation.audit=true），
              不代表没有已确认审计；完整档案可通过 GET /audits/{'{id}'} 获取。
            </Notice>
          </div>
        ) : (
          <EmptyState>
            尚无已确认审计档案。未确认的 review_required / failed / superseded 版本不会显示为最终确认档案。
          </EmptyState>
        )}
        <div className="sub-panel">
          <strong>
            审计历史摘要（{dossier.audit.history.length}）
            {truncation.audit ? " · 已截断" : ""}
          </strong>
          {truncation.audit ? (
            <p className="muted" data-testid="dossier-audit-history-truncated-note">
              审计历史摘要已按 P2/P3 规则截断或清空（truncation.audit=true），不代表没有历史版本。
            </p>
          ) : null}
          {dossier.audit.history.length === 0 ? (
            <p className="muted">
              {truncation.audit ? "历史摘要已全部被截断移除" : "无历史版本"}
            </p>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>版本</th>
                  <th>状态</th>
                  <th>创建时间</th>
                </tr>
              </thead>
              <tbody>
                {dossier.audit.history.map((item) => (
                  <tr key={item.id}>
                    <td>v{item.version_number}</td>
                    <td>
                      <Badge tone={item.status === "confirmed" ? "ok" : "warn"}>
                        {AUDIT_STATUS_LABELS[item.status] ?? item.status}
                      </Badge>
                    </td>
                    <td>{formatTime(item.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </Panel>

      <Panel
        title="贡献声明分区（最新完整声明 + 历史摘要）"
        description="用户声明的贡献归属；不计算贡献百分比，不合并到系统验证证据。"
        testId="dossier-contributions-panel"
      >
        {dossier.contributions.latest ? (
          <div className="sub-panel">
            <div className="list-card-title">
              <strong>
                v{dossier.contributions.latest.version_number} ·{" "}
                {dossier.contributions.latest.responsibility_area}
              </strong>
              <Badge tone="user">用户声明</Badge>
              <Badge tone="neutral">
                AI 辅助：{dossier.contributions.latest.ai_assistance_level}
              </Badge>
            </div>
            <div className="meta-row">
              <span>创建：{formatTime(dossier.contributions.latest.created_at)}</span>
              {dossier.contributions.latest.self_assessed_proficiency ? (
                <span>自评熟练度：{dossier.contributions.latest.self_assessed_proficiency}</span>
              ) : null}
            </div>
            {dossier.contributions.latest.notes ? (
              <p>{dossier.contributions.latest.notes}</p>
            ) : null}
            <div className="claim-columns">
              <div>
                <span className="field-label">任务</span>
                <p>{dossier.contributions.latest.claimed_tasks.join("；") || "—"}</p>
              </div>
              <div>
                <span className="field-label">设计决策</span>
                <p>{dossier.contributions.latest.claimed_design_decisions.join("；") || "—"}</p>
              </div>
              <div>
                <span className="field-label">实现</span>
                <p>{dossier.contributions.latest.claimed_implementation.join("；") || "—"}</p>
              </div>
              <div>
                <span className="field-label">测试</span>
                <p>{dossier.contributions.latest.claimed_testing.join("；") || "—"}</p>
              </div>
              <div>
                <span className="field-label">评审</span>
                <p>{dossier.contributions.latest.claimed_reviews.join("；") || "—"}</p>
              </div>
            </div>
          </div>
        ) : truncation.contributions ? (
          <div data-testid="dossier-contributions-truncated-notice">
            <Notice tone="warn">
              最新贡献声明因响应体积预算截断而未包含（truncation.contributions=true），
              不代表没有贡献声明；历史摘要仍按真实记录展示。
            </Notice>
          </div>
        ) : (
          <EmptyState>尚无贡献声明。</EmptyState>
        )}
        <div className="sub-panel">
          <strong>
            贡献历史摘要（{dossier.contributions.history.length}）
            {truncation.contributions ? " · 已截断" : ""}
          </strong>
          {dossier.contributions.history.length === 0 ? (
            <p className="muted">
              {truncation.contributions ? "历史摘要已全部被截断移除" : "无历史版本"}
            </p>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>版本</th>
                  <th>责任领域</th>
                  <th>创建时间</th>
                </tr>
              </thead>
              <tbody>
                {dossier.contributions.history.map((item) => (
                  <tr key={item.id}>
                    <td>v{item.version_number}</td>
                    <td>{item.responsibility_area}</td>
                    <td>{formatTime(item.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </Panel>
    </div>
  );
}
