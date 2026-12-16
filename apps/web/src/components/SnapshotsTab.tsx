"use client";

import { useCallback, useEffect, useState } from "react";
import {
  api,
  errorMessage,
  formatTime,
  INTEGRITY_LABELS,
  shortSha,
  SNAPSHOT_STATUS_LABELS,
  type Repository,
  type Snapshot,
  type SnapshotFile,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Notice, Panel, formatBytes } from "@/components/ui";

interface Props {
  projectId: string;
}

export default function SnapshotsTab({ projectId }: Props) {
  const [repos, setRepos] = useState<Repository[]>([]);
  const [repoId, setRepoId] = useState("");
  const [snapshots, setSnapshots] = useState<Snapshot[]>([]);
  const [snapshotId, setSnapshotId] = useState("");
  const [files, setFiles] = useState<SnapshotFile[]>([]);
  const [commitSha, setCommitSha] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadSnapshots = useCallback(async (targetRepoId: string) => {
    if (!targetRepoId) {
      setSnapshots([]);
      return;
    }
    try {
      const result = await api.listSnapshots(targetRepoId);
      setSnapshots(result.items);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setError(null);
      setNotice(null);
      try {
        const result = await api.listProjectRepositories(projectId);
        if (cancelled) return;
        setRepos(result.items);
        const first = result.items[0]?.id ?? "";
        setRepoId((current) => {
          if (current && result.items.some((item) => item.id === current)) {
            return current;
          }
          return first;
        });
        if (first) {
          await loadSnapshots(first);
        } else {
          setSnapshots([]);
        }
      } catch (err) {
        if (!cancelled) setError(errorMessage(err));
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [projectId, loadSnapshots]);

  useEffect(() => {
    if (!repoId) return;
    let cancelled = false;
    async function load() {
      try {
        const result = await api.listSnapshots(repoId);
        if (cancelled) return;
        setSnapshots(result.items);
        setSnapshotId((current) => {
          if (current && result.items.some((item) => item.id === current)) return current;
          return result.items[0]?.id ?? "";
        });
      } catch (err) {
        if (!cancelled) setError(errorMessage(err));
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [repoId]);

  useEffect(() => {
    if (!snapshotId) return;
    let cancelled = false;
    async function load() {
      try {
        const result = await api.listSnapshotFiles(snapshotId, 200);
        if (!cancelled) setFiles(result.items);
      } catch (err) {
        if (!cancelled) setError(errorMessage(err));
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [snapshotId]);

  async function importSnapshot() {
    if (!repoId) {
      setError("请先选择已关联的仓库");
      return;
    }
    const value = commitSha.trim();
    if (!value) {
      setError("请输入完整 Commit SHA（40 或 64 位小写十六进制）");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const snapshot = await api.importSnapshot(repoId, value);
      setCommitSha("");
      setNotice(`已导入 Commit ${shortSha(snapshot.commit_sha)}（状态：${SNAPSHOT_STATUS_LABELS[snapshot.snapshot_status] ?? snapshot.snapshot_status}）`);
      await loadSnapshots(repoId);
      setSnapshotId(snapshot.id);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const selectedSnapshot = snapshots.find((item) => item.id === snapshotId) ?? null;

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}
      <Panel
        title="导入 Commit 元数据快照"
        description="只读读取 Commit/Tree/File 元数据并落库；不读取或持久化 Blob 内容，绝不执行仓库代码。"
        testId="snapshot-import-panel"
      >
        <div className="inline-form wrap">
          <select
            value={repoId}
            onChange={(event) => {
              setRepoId(event.target.value);
              setSnapshots([]);
              setSnapshotId("");
              setFiles([]);
            }}
            aria-label="选择仓库"
            data-testid="snapshot-repo-select"
          >
            <option value="">选择已关联仓库…</option>
            {repos.map((repo) => (
              <option key={repo.id} value={repo.id}>
                {repo.name}
              </option>
            ))}
          </select>
          <Field label="完整 Commit SHA">
            <input
              value={commitSha}
              onChange={(event) => setCommitSha(event.target.value)}
              placeholder="40 或 64 位小写十六进制"
              className="mono"
              data-testid="snapshot-commit-input"
            />
          </Field>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void importSnapshot()}
            disabled={busy || !repoId}
            data-testid="snapshot-import-button"
          >
            {busy ? "导入中…" : "导入快照"}
          </button>
        </div>
        {repos.length === 0 ? (
          <EmptyState>当前项目尚未关联仓库。请先在“仓库”页登记并关联仓库。</EmptyState>
        ) : null}
      </Panel>

      <Panel
        title={`快照历史 (${snapshots.length})`}
        description="同一 (仓库, Commit SHA) 重复导入复用既有记录，只更新验证事实，不覆盖原始元数据。"
        testId="snapshot-list-panel"
      >
        {snapshots.length === 0 ? (
          <EmptyState>还没有快照。请先导入一个完整 Commit SHA。</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Commit SHA</th>
                <th>状态</th>
                <th>完整性</th>
                <th>条目数</th>
                <th>元数据大小</th>
                <th>导入时间</th>
                <th>创建时间</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              {snapshots.map((snapshot) => (
                <tr
                  key={snapshot.id}
                  className={snapshot.id === snapshotId ? "row-active" : ""}
                >
                  <td className="mono">{shortSha(snapshot.commit_sha)}</td>
                  <td>
                    <Badge
                      tone={
                        snapshot.snapshot_status === "available"
                          ? "ok"
                          : snapshot.snapshot_status === "unavailable"
                            ? "warn"
                            : "danger"
                      }
                    >
                      {SNAPSHOT_STATUS_LABELS[snapshot.snapshot_status] ?? snapshot.snapshot_status}
                    </Badge>
                  </td>
                  <td>
                    <Badge
                      tone={
                        snapshot.integrity_status === "verified"
                          ? "ok"
                          : snapshot.integrity_status === "pending"
                            ? "warn"
                            : "danger"
                      }
                    >
                      {INTEGRITY_LABELS[snapshot.integrity_status] ?? snapshot.integrity_status}
                    </Badge>
                  </td>
                  <td>{snapshot.file_count}</td>
                  <td>{formatBytes(snapshot.metadata_bytes)}</td>
                  <td>{formatTime(snapshot.imported_at)}</td>
                  <td>{formatTime(snapshot.created_at)}</td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-small"
                      onClick={() => setSnapshotId(snapshot.id)}
                      data-testid={`snapshot-select-${snapshot.id}`}
                    >
                      查看
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>

      {selectedSnapshot ? (
        <Panel
          title={`快照详情 · ${shortSha(selectedSnapshot.commit_sha)}`}
          description="元数据快照：记录 Commit 身份、Tree 条目与大小/哈希；不持久化 Blob 内容。"
          testId="snapshot-detail-panel"
        >
          <dl className="kv-grid">
            <div>
              <dt>Commit SHA</dt>
              <dd className="mono break-all">{selectedSnapshot.commit_sha}</dd>
            </div>
            <div>
              <dt>Tree SHA</dt>
              <dd className="mono break-all">{selectedSnapshot.tree_sha}</dd>
            </div>
            <div>
              <dt>父 Commit</dt>
              <dd className="mono break-all">
                {selectedSnapshot.parent_commit_shas.length > 0
                  ? selectedSnapshot.parent_commit_shas.join(", ")
                  : "（根提交）"}
              </dd>
            </div>
            <div>
              <dt>作者</dt>
              <dd>
                {selectedSnapshot.author_name} &lt;{selectedSnapshot.author_email}&gt; ·{" "}
                {selectedSnapshot.author_timestamp} ({selectedSnapshot.author_tz})
              </dd>
            </div>
            <div>
              <dt>提交者</dt>
              <dd>
                {selectedSnapshot.committer_name} &lt;{selectedSnapshot.committer_email}&gt; ·{" "}
                {selectedSnapshot.committer_timestamp} ({selectedSnapshot.committer_tz})
              </dd>
            </div>
            <div>
              <dt>导入器版本</dt>
              <dd>{selectedSnapshot.importer_version}</dd>
            </div>
            <div>
              <dt>最后验证时间</dt>
              <dd>{formatTime(selectedSnapshot.last_verified_at)}</dd>
            </div>
            <div>
              <dt>编码</dt>
              <dd>{selectedSnapshot.commit_encoding ?? "—"}</dd>
            </div>
          </dl>
          <div className="sub-panel">
            <span className="field-label">Commit Message</span>
            <pre className="code-block">{selectedSnapshot.commit_message}</pre>
          </div>
          <div className="sub-panel">
            <div className="meta-row">
              <strong>文件元数据（{files.length} 条，按原始路径字节序）</strong>
              <span className="muted">仅元数据；不展示 Blob 内容，大文件内容不读取</span>
            </div>
            <table className="data-table">
              <thead>
                <tr>
                  <th>路径</th>
                  <th>模式</th>
                  <th>对象类型</th>
                  <th>对象 SHA</th>
                  <th>大小</th>
                  <th>标志</th>
                  <th>内容检查状态</th>
                </tr>
              </thead>
              <tbody>
                {files.map((file) => (
                  <tr key={file.id}>
                    <td className="mono break-all">{file.path_display}</td>
                    <td className="mono">{file.mode}</td>
                    <td>{file.object_type}</td>
                    <td className="mono">{shortSha(file.object_sha)}</td>
                    <td>{formatBytes(file.size_bytes)}</td>
                    <td>
                      {file.is_symlink ? <Badge tone="warn">symlink</Badge> : null}{" "}
                      {file.is_submodule ? <Badge tone="warn">submodule</Badge> : null}
                      {!file.is_symlink && !file.is_submodule ? "—" : null}
                    </td>
                    <td>{file.content_inspection_status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      ) : null}
    </div>
  );
}
