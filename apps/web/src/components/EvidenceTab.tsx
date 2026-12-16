"use client";

import { useCallback, useEffect, useState } from "react";
import type { ChangeEvent } from "react";
import {
  api,
  EVIDENCE_TYPE_LABELS,
  errorMessage,
  formatTime,
  SOURCE_TYPE_LABELS,
  VERIFICATION_LABELS,
  type Evidence,
  type Repository,
} from "@/lib/api";
import {
  Badge,
  EmptyState,
  ErrorBanner,
  Field,
  Notice,
  Panel,
  formatBytes,
  sourceTone,
  verificationTone,
} from "@/components/ui";

interface Props {
  projectId: string;
}

const SOURCE_OPTIONS = [
  "git_metadata",
  "user_uploaded",
  "user_declared",
  "agent_reported",
  "system_verified",
];

function parseLocator(raw: string, allowEmpty: boolean): Record<string, unknown> | null {
  if (!raw.trim()) {
    return allowEmpty ? null : {};
  }
  const parsed: unknown = JSON.parse(raw);
  if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
    throw new Error("locator_json 必须是 JSON 对象");
  }
  return parsed as Record<string, unknown>;
}

function LocatorSummary({ evidence }: { evidence: Evidence }) {
  const locator = evidence.locator_json;
  const keys = Object.keys(locator);
  if (keys.length === 0) return <span className="muted">（空）</span>;
  return (
    <div className="locator-box">
      {typeof locator.display_filename === "string" ? (
        <div>
          文件：<span className="mono">{locator.display_filename}</span>
          {typeof locator.size_bytes === "number" ? ` · ${formatBytes(locator.size_bytes)}` : ""}
        </div>
      ) : null}
      {typeof locator.storage_id === "string" ? (
        <div>
          存储标识：<span className="mono">{locator.storage_id}</span>
        </div>
      ) : null}
      {evidence.content_hash ? (
        <div>
          内容 SHA-256：<span className="mono break-all">{evidence.content_hash}</span>
        </div>
      ) : null}
      <details>
        <summary>locator_json（{keys.length} 键，仅元数据）</summary>
        <pre className="code-block">{JSON.stringify(locator, null, 2)}</pre>
      </details>
    </div>
  );
}

export default function EvidenceTab({ projectId }: Props) {
  const [evidence, setEvidence] = useState<Evidence[]>([]);
  const [repos, setRepos] = useState<Repository[]>([]);
  const [sourceFilter, setSourceFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [declType, setDeclType] = useState("design");
  const [declTitle, setDeclTitle] = useState("");
  const [declDescription, setDeclDescription] = useState("");
  const [declSourceRef, setDeclSourceRef] = useState("");
  const [declLocator, setDeclLocator] = useState("{}");
  const [declRepoId, setDeclRepoId] = useState("");

  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadType, setUploadType] = useState("implementation");
  const [uploadTitle, setUploadTitle] = useState("");
  const [uploadDescription, setUploadDescription] = useState("");
  const [uploadLocator, setUploadLocator] = useState("");

  const load = useCallback(async () => {
    setError(null);
    try {
      const filters: { source_type?: string; evidence_type?: string } = {};
      if (sourceFilter) filters.source_type = sourceFilter;
      if (typeFilter) filters.evidence_type = typeFilter;
      const [evidenceResult, repoResult] = await Promise.all([
        api.listEvidence(projectId, filters),
        api.listProjectRepositories(projectId),
      ]);
      setEvidence(evidenceResult.items);
      setRepos(repoResult.items);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, [projectId, sourceFilter, typeFilter]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void load();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  async function declare() {
    setError(null);
    setNotice(null);
    if (!declTitle.trim() || !declSourceRef.trim()) {
      setError("标题与 source_reference 不能为空");
      return;
    }
    let locator: Record<string, unknown>;
    try {
      locator = parseLocator(declLocator, false) ?? {};
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      return;
    }
    setBusy(true);
    try {
      const body: Record<string, unknown> = {
        evidence_type: declType,
        title: declTitle.trim(),
        source_reference: declSourceRef.trim(),
        locator_json: locator,
      };
      if (declDescription.trim()) body.description = declDescription.trim();
      if (declRepoId) body.repository_id = declRepoId;
      const created = await api.declareEvidence(projectId, body);
      setDeclTitle("");
      setDeclDescription("");
      setDeclSourceRef("");
      setDeclLocator("{}");
      setNotice(`已创建用户声明证据（source_type=user_declared, verification_status=unverified）`);
      void created;
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function upload() {
    setError(null);
    setNotice(null);
    if (!uploadFile) {
      setError("请选择要上传的文件");
      return;
    }
    if (!uploadTitle.trim()) {
      setError("上传证据标题不能为空");
      return;
    }
    let locator: Record<string, unknown> | null = null;
    try {
      locator = parseLocator(uploadLocator, true);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      return;
    }
    setBusy(true);
    try {
      const form = new FormData();
      form.append("file", uploadFile);
      form.append("evidence_type", uploadType);
      form.append("title", uploadTitle.trim());
      if (uploadDescription.trim()) form.append("description", uploadDescription.trim());
      if (locator !== null) form.append("locator_json", JSON.stringify(locator));
      const created = await api.uploadEvidence(projectId, form);
      setUploadFile(null);
      setUploadTitle("");
      setUploadDescription("");
      setUploadLocator("");
      const filename =
        typeof created.locator_json.display_filename === "string"
          ? created.locator_json.display_filename
          : "文件";
      setNotice(`已上传并入库：${filename}（服务端存储，source_type=user_uploaded, unverified）`);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  function onFileChange(event: ChangeEvent<HTMLInputElement>) {
    setUploadFile(event.target.files?.[0] ?? null);
  }

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}
      <Notice tone="info">
        来源可信度分区不合并：Git 元数据 / 系统验证 / Agent 报告 / 用户声明 / 用户上传分别展示，各自保留
        verification_status；公开入口只创建 user_declared 与 user_uploaded。
      </Notice>

      <div className="tab-grid">
        <Panel
          title="登记用户声明证据"
          description="POST /projects/{id}/evidence：服务端固定 source_type=user_declared、verification_status=unverified。"
          testId="evidence-declare-panel"
        >
          <div className="form-grid">
            <Field label="证据类型">
              <select value={declType} onChange={(event) => setDeclType(event.target.value)}>
                {Object.entries(EVIDENCE_TYPE_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label} ({value})
                  </option>
                ))}
              </select>
            </Field>
            <Field label="标题 (1..300)">
              <input
                value={declTitle}
                onChange={(event) => setDeclTitle(event.target.value)}
                maxLength={300}
                data-testid="evidence-title-input"
              />
            </Field>
            <Field label="描述（可选）">
              <textarea
                value={declDescription}
                onChange={(event) => setDeclDescription(event.target.value)}
                rows={2}
              />
            </Field>
            <Field label="定位引用 source_reference">
              <input
                value={declSourceRef}
                onChange={(event) => setDeclSourceRef(event.target.value)}
                placeholder="docs/design.md 或 issue #123"
                data-testid="evidence-source-ref-input"
              />
            </Field>
            <Field label="关联仓库（可选，必须已关联本项目）">
              <select
                value={declRepoId}
                onChange={(event) => setDeclRepoId(event.target.value)}
              >
                <option value="">不关联仓库</option>
                {repos.map((repo) => (
                  <option key={repo.id} value={repo.id}>
                    {repo.name}
                  </option>
                ))}
              </select>
            </Field>
            <Field
              label="locator_json（JSON 对象，可选）"
              hint="服务端保留键（storage_id/display_filename/size_bytes/content_hash/agent_* 等）不可出现"
            >
              <textarea
                className="mono"
                value={declLocator}
                onChange={(event) => setDeclLocator(event.target.value)}
                rows={2}
              />
            </Field>
          </div>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void declare()}
            disabled={busy}
            data-testid="evidence-declare-button"
          >
            {busy ? "提交中…" : "登记声明证据"}
          </button>
        </Panel>

        <Panel
          title="上传真实材料"
          description="multipart 上传：≤10 MiB；服务端计算 SHA-256 并存入受控上传目录，仅返回元数据，不展示文件内容。"
          testId="evidence-upload-panel"
        >
          <div className="form-grid">
            <Field label="文件（必填，单文件 ≤10 MiB）">
              <input
                type="file"
                onChange={onFileChange}
                data-testid="evidence-upload-file"
              />
            </Field>
            <Field label="证据类型">
              <select value={uploadType} onChange={(event) => setUploadType(event.target.value)}>
                {Object.entries(EVIDENCE_TYPE_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label} ({value})
                  </option>
                ))}
              </select>
            </Field>
            <Field label="标题 (1..300)">
              <input
                value={uploadTitle}
                onChange={(event) => setUploadTitle(event.target.value)}
                maxLength={300}
                data-testid="evidence-upload-title"
              />
            </Field>
            <Field label="描述（可选）">
              <textarea
                value={uploadDescription}
                onChange={(event) => setUploadDescription(event.target.value)}
                rows={2}
              />
            </Field>
            <Field label="locator_json（可选 JSON 对象字符串）">
              <input
                className="mono"
                value={uploadLocator}
                onChange={(event) => setUploadLocator(event.target.value)}
                placeholder='{"note": "metadata"}'
              />
            </Field>
          </div>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void upload()}
            disabled={busy}
            data-testid="evidence-upload-button"
          >
            {busy ? "上传中…" : "上传并登记证据"}
          </button>
        </Panel>
      </div>

      <Panel
        title={`证据列表 (${evidence.length})`}
        description="只读展示；Evidence 禁止物理删除，历史保留。"
        actions={
          <div className="inline-form">
            <select
              value={sourceFilter}
              onChange={(event) => setSourceFilter(event.target.value)}
              aria-label="按来源过滤"
              data-testid="evidence-source-filter"
            >
              <option value="">全部来源</option>
              {SOURCE_OPTIONS.map((value) => (
                <option key={value} value={value}>
                  {SOURCE_TYPE_LABELS[value] ?? value}
                </option>
              ))}
            </select>
            <select
              value={typeFilter}
              onChange={(event) => setTypeFilter(event.target.value)}
              aria-label="按类型过滤"
              data-testid="evidence-type-filter"
            >
              <option value="">全部类型</option>
              {Object.entries(EVIDENCE_TYPE_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
            <button type="button" className="btn btn-small" onClick={() => void load()}>
              刷新
            </button>
          </div>
        }
        testId="evidence-list-panel"
      >
        {evidence.length === 0 ? (
          <EmptyState>暂无符合条件的证据。</EmptyState>
        ) : (
          <div className="list-stack">
            {evidence.map((item) => (
              <article key={item.id} className="list-card column" data-testid={`evidence-card-${item.id}`}>
                <div className="list-card-title">
                  <strong>{item.title}</strong>
                  <Badge tone={sourceTone(item.source_type)}>
                    {SOURCE_TYPE_LABELS[item.source_type] ?? item.source_type}
                  </Badge>
                  <Badge tone={verificationTone(item.verification_status)}>
                    {VERIFICATION_LABELS[item.verification_status] ?? item.verification_status}
                  </Badge>
                  <Badge tone="neutral">
                    {EVIDENCE_TYPE_LABELS[item.evidence_type] ?? item.evidence_type}
                  </Badge>
                </div>
                {item.description ? <p>{item.description}</p> : null}
                <div className="meta-row">
                  <span>来源引用：{item.source_reference}</span>
                  <span>created_by：{item.created_by ?? "—"}</span>
                  <span>创建：{formatTime(item.created_at)}</span>
                </div>
                <LocatorSummary evidence={item} />
                {item.verification_json ? (
                  <details>
                    <summary>verification_json</summary>
                    <pre className="code-block">{JSON.stringify(item.verification_json, null, 2)}</pre>
                  </details>
                ) : null}
              </article>
            ))}
          </div>
        )}
      </Panel>
    </div>
  );
}
