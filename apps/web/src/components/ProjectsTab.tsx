"use client";

import { useState } from "react";
import { api, ApiError, errorMessage, formatTime, shortSha, type Project } from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Panel } from "@/components/ui";

interface Props {
  projects: Project[];
  selectedId: string;
  onSelect: (id: string) => void;
  onRefresh: () => Promise<void>;
}

export default function ProjectsTab({ projects, selectedId, onSelect, onRefresh }: Props) {
  const [name, setName] = useState("");
  const [goal, setGoal] = useState("");
  const [description, setDescription] = useState("");
  const [techStack, setTechStack] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function createProject() {
    setError(null);
    if (!name.trim()) {
      setError("项目名称不能为空");
      return;
    }
    setBusy(true);
    try {
      const created = await api.createProject({
        name: name.trim(),
        goal: goal.trim() || undefined,
        description: description.trim() || undefined,
        tech_stack: techStack
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean),
      });
      setName("");
      setGoal("");
      setDescription("");
      setTechStack("");
      await onRefresh();
      onSelect(created.id);
    } catch (err) {
      setError(err instanceof ApiError ? `[${err.code}] ${err.message}` : errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function toggleArchive(project: Project) {
    setError(null);
    setBusy(true);
    try {
      const nextStatus = project.status === "active" ? "archived" : "active";
      await api.updateProject(project.id, {
        expected_updated_at: project.updated_at,
        status: nextStatus,
      });
      await onRefresh();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="tab-grid">
      <Panel
        title="新建项目"
        description="每个项目是一个工程实践档案容器；归档后只读，可显式重新激活。"
        testId="projects-create-panel"
      >
        <ErrorBanner message={error} />
        <div className="form-grid">
          <Field label="项目名称 (必填)">
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="例如：求职竞争力工作台"
              maxLength={200}
              data-testid="project-name-input"
            />
          </Field>
          <Field label="目标">
            <input
              value={goal}
              onChange={(event) => setGoal(event.target.value)}
              placeholder="一句话目标"
            />
          </Field>
          <Field label="描述">
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              rows={2}
              placeholder="可选描述"
            />
          </Field>
          <Field label="技术栈" hint="逗号分隔，例如 TypeScript, FastAPI, PostgreSQL">
            <input
              value={techStack}
              onChange={(event) => setTechStack(event.target.value)}
              placeholder="TypeScript, FastAPI"
            />
          </Field>
        </div>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => void createProject()}
          disabled={busy}
          data-testid="project-create-button"
        >
          {busy ? "提交中…" : "创建项目"}
        </button>
      </Panel>

      <Panel
        title={`项目列表 (${projects.length})`}
        description="选择项目后，在顶部导航进入仓库、快照、证据、审计、贡献声明与 Dossier。"
        testId="projects-list-panel"
      >
        {projects.length === 0 ? (
          <EmptyState>还没有项目。请先在左侧创建第一个项目。</EmptyState>
        ) : (
          <div className="list-stack">
            {projects.map((project) => (
              <article
                key={project.id}
                className={`list-card${project.id === selectedId ? " list-card-active" : ""}`}
                data-testid={`project-card-${project.id}`}
              >
                <div className="list-card-main">
                  <div className="list-card-title">
                    <strong>{project.name}</strong>
                    <Badge tone={project.status === "active" ? "ok" : "neutral"}>
                      {project.status === "active" ? "进行中" : "已归档"}
                    </Badge>
                  </div>
                  {project.goal ? <p className="muted">{project.goal}</p> : null}
                  {project.description ? <p>{project.description}</p> : null}
                  <div className="meta-row">
                    <span>ID {shortSha(project.id)}</span>
                    <span>创建 {formatTime(project.created_at)}</span>
                    <span>更新 {formatTime(project.updated_at)}</span>
                    {project.tech_stack.length > 0 ? (
                      <span>技术栈：{project.tech_stack.join(" / ")}</span>
                    ) : null}
                  </div>
                </div>
                <div className="list-card-actions">
                  <button
                    type="button"
                    className={`btn${project.id === selectedId ? " btn-primary" : ""}`}
                    onClick={() => onSelect(project.id)}
                    data-testid={`project-select-${project.id}`}
                  >
                    {project.id === selectedId ? "当前项目" : "选择"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost"
                    onClick={() => void toggleArchive(project)}
                    disabled={busy}
                  >
                    {project.status === "active" ? "归档" : "重新激活"}
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </Panel>
    </div>
  );
}
