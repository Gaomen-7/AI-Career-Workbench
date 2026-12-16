"use client";

import { useCallback, useEffect, useState } from "react";
import {
  api,
  errorMessage,
  shortSha,
  type DiscoverItem,
  type Repository,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Notice, Panel } from "@/components/ui";

interface Props {
  projectId: string;
}

export default function RepositoriesTab({ projectId }: Props) {
  const [allRepos, setAllRepos] = useState<Repository[]>([]);
  const [linked, setLinked] = useState<Repository[]>([]);
  const [discoverItems, setDiscoverItems] = useState<DiscoverItem[] | null>(null);
  const [discoverMeta, setDiscoverMeta] = useState<{
    truncated: boolean;
    scan_complete: boolean;
    scan_error_count: number;
  } | null>(null);
  const [pathInput, setPathInput] = useState("");
  const [nameInput, setNameInput] = useState("");
  const [linkSelect, setLinkSelect] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setError(null);
    try {
      const [repos, projectRepos] = await Promise.all([
        api.listRepositories(),
        api.listProjectRepositories(projectId),
      ]);
      setAllRepos(repos.items);
      setLinked(projectRepos.items);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, [projectId]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void refresh();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [refresh]);

  async function runDiscover() {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const result = await api.discoverRepositories();
      setDiscoverItems(result.items);
      setDiscoverMeta({
        truncated: result.truncated,
        scan_complete: result.scan_complete,
        scan_error_count: result.scan_error_count,
      });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function register(path: string, name?: string) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const repo = await api.registerRepository({
        path,
        name: name && name.trim() ? name.trim() : undefined,
      });
      setPathInput("");
      setNameInput("");
      setNotice(`已登记仓库：${repo.name}`);
      await refresh();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function linkRepo() {
    if (!linkSelect) {
      setError("请选择要关联的已登记仓库");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await api.linkRepository(projectId, linkSelect);
      setLinkSelect("");
      setNotice("已关联仓库到当前项目");
      await refresh();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function unlink(repository: Repository) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await api.unlinkRepository(projectId, repository.id);
      setNotice("已解除关联（仓库与历史快照、证据不会被删除）");
      await refresh();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const linkedIds = new Set(linked.map((item) => item.id));
  const candidates = allRepos.filter((item) => !linkedIds.has(item.id));

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}
      <Panel
        title="发现与登记本地仓库"
        description="发现为只读扫描固定工作区根目录；登记是显式动作，绝不执行仓库代码。"
        actions={
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void runDiscover()}
            disabled={busy}
            data-testid="discover-button"
          >
            {busy ? "处理中…" : "扫描工作区"}
          </button>
        }
        testId="repositories-discover-panel"
      >
        <div className="form-grid form-grid-2">
          <Field label="仓库路径（固定工作区根目录内，绝对路径或相对路径）">
            <input
              value={pathInput}
              onChange={(event) => setPathInput(event.target.value)}
              placeholder="demo"
              data-testid="repository-path-input"
            />
          </Field>
          <Field label="显示名称（可选，缺省为目录名）">
            <input
              value={nameInput}
              onChange={(event) => setNameInput(event.target.value)}
              maxLength={200}
              placeholder="可选"
            />
          </Field>
        </div>
        <button
          type="button"
          className="btn"
          onClick={() => void register(pathInput, nameInput)}
          disabled={busy || !pathInput.trim()}
          data-testid="repository-register-button"
        >
          登记仓库
        </button>
        {discoverItems ? (
          <div className="sub-panel" data-testid="discover-results">
            <div className="meta-row">
              <span>候选 {discoverItems.length} 个</span>
              <span>截断：{discoverMeta?.truncated ? "是" : "否"}</span>
              <span>扫描完整：{discoverMeta?.scan_complete ? "是" : "否"}</span>
              <span>遍历错误：{discoverMeta?.scan_error_count ?? 0}</span>
            </div>
            {discoverItems.length === 0 ? (
              <EmptyState>工作区内未发现 Git 仓库候选。</EmptyState>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>相对路径</th>
                    <th>名称</th>
                    <th>布局状态</th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  {discoverItems.map((item) => (
                    <tr key={item.path_relative}>
                      <td>{item.path_relative || "."}</td>
                      <td>{item.name}</td>
                      <td>
                        <Badge tone={item.layout_status === "ok" ? "ok" : "danger"}>
                          {item.layout_status}
                        </Badge>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-small"
                          disabled={busy || item.layout_status !== "ok"}
                          onClick={() => void register(item.path_relative)}
                        >
                          登记
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        ) : null}
      </Panel>

      <Panel
        title={`当前项目关联仓库 (${linked.length})`}
        description="一个仓库可被多个项目共享；解除关联只删除关联行，不删除仓库、快照或证据历史。"
        testId="project-repositories-panel"
      >
        <div className="inline-form">
          <select
            value={linkSelect}
            onChange={(event) => setLinkSelect(event.target.value)}
            aria-label="选择要关联的仓库"
            data-testid="link-repository-select"
          >
            <option value="">选择已登记仓库…</option>
            {candidates.map((repo) => (
              <option key={repo.id} value={repo.id}>
                {repo.name} · {shortSha(repo.id)}
              </option>
            ))}
          </select>
          <button
            type="button"
            className="btn"
            onClick={() => void linkRepo()}
            disabled={busy || !linkSelect}
            data-testid="link-repository-button"
          >
            关联到当前项目
          </button>
        </div>
        {linked.length === 0 ? (
          <EmptyState>尚未关联任何仓库。请先从上方关联或登记。</EmptyState>
        ) : (
          <div className="list-stack">
            {linked.map((repo) => (
              <article key={repo.id} className="list-card">
                <div className="list-card-main">
                  <div className="list-card-title">
                    <strong>{repo.name}</strong>
                    <Badge tone={repo.availability_status === "available" ? "ok" : "danger"}>
                      {repo.availability_status === "available" ? "本地可用" : "不可用"}
                    </Badge>
                  </div>
                  <div className="meta-row">
                    <span>ID {shortSha(repo.id)}</span>
                    <span className="mono path-text">{repo.path_normalized}</span>
                  </div>
                </div>
                <div className="list-card-actions">
                  <button
                    type="button"
                    className="btn btn-ghost"
                    disabled={busy}
                    onClick={() => void unlink(repo)}
                    data-testid={`unlink-repository-${repo.id}`}
                  >
                    解除关联
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </Panel>

      <Panel title={`全部已登记仓库 (${allRepos.length})`} testId="all-repositories-panel">
        {allRepos.length === 0 ? (
          <EmptyState>暂无已登记仓库。</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>名称</th>
                <th>规范化路径</th>
                <th>可用状态</th>
              </tr>
            </thead>
            <tbody>
              {allRepos.map((repo) => (
                <tr key={repo.id}>
                  <td>{repo.name}</td>
                  <td className="mono path-text">{repo.path_normalized}</td>
                  <td>{repo.availability_status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </div>
  );
}
