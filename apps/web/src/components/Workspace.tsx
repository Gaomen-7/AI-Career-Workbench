"use client";

import { useCallback, useEffect, useState } from "react";
import { api, API_BASE, errorMessage, type Project } from "@/lib/api";
import { Badge, ErrorBanner } from "@/components/ui";
import AuditsTab from "@/components/AuditsTab";
import ContributionsTab from "@/components/ContributionsTab";
import DossierTab from "@/components/DossierTab";
import EvidenceTab from "@/components/EvidenceTab";
import ProjectsTab from "@/components/ProjectsTab";
import RepositoriesTab from "@/components/RepositoriesTab";
import SnapshotsTab from "@/components/SnapshotsTab";

type TabId =
  | "projects"
  | "repositories"
  | "snapshots"
  | "evidence"
  | "audits"
  | "contributions"
  | "dossier";

const TABS: Array<{ id: TabId; label: string }> = [
  { id: "projects", label: "项目" },
  { id: "repositories", label: "仓库" },
  { id: "snapshots", label: "快照" },
  { id: "evidence", label: "证据" },
  { id: "audits", label: "审计" },
  { id: "contributions", label: "贡献声明" },
  { id: "dossier", label: "Dossier" },
];

type HealthState = "loading" | "ok" | "error";

function HealthPill({ label, state }: { label: string; state: HealthState }) {
  if (state === "loading") return <Badge tone="neutral">{label}：检查中…</Badge>;
  if (state === "ok") return <Badge tone="ok">{label}：正常</Badge>;
  return <Badge tone="danger">{label}：异常</Badge>;
}

export default function Workspace() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [activeTab, setActiveTab] = useState<TabId>("projects");
  const [apiHealth, setApiHealth] = useState<HealthState>("loading");
  const [dbHealth, setDbHealth] = useState<HealthState>("loading");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const loadProjects = useCallback(async () => {
    setError(null);
    try {
      const result = await api.listProjects();
      setProjects(result.items);
      setSelectedId((current) => {
        if (current && result.items.some((item) => item.id === current)) return current;
        return result.items[0]?.id ?? "";
      });
      return result.items;
    } catch (err) {
      setError(errorMessage(err));
      return [] as Project[];
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function boot() {
      const items = await loadProjects();
      if (cancelled) return;
      if (typeof window !== "undefined") {
        const params = new URLSearchParams(window.location.search);
        const projectParam = params.get("project");
        const tabParam = params.get("tab");
        if (projectParam && items.some((item) => item.id === projectParam)) {
          setSelectedId(projectParam);
        }
        if (tabParam && TABS.some((tab) => tab.id === tabParam)) {
          setActiveTab(tabParam as TabId);
        }
      }
    }
    void boot();
    return () => {
      cancelled = true;
    };
  }, [loadProjects]);

  useEffect(() => {
    let cancelled = false;
    async function checkHealth() {
      try {
        await api.health();
        if (!cancelled) setApiHealth("ok");
      } catch {
        if (!cancelled) setApiHealth("error");
      }
      try {
        await api.healthDb();
        if (!cancelled) setDbHealth("ok");
      } catch {
        if (!cancelled) setDbHealth("error");
      }
    }
    void checkHealth();
    return () => {
      cancelled = true;
    };
  }, []);

  function syncUrl(projectId: string, tab: TabId) {
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    if (projectId) params.set("project", projectId);
    else params.delete("project");
    if (tab !== "projects") params.set("tab", tab);
    else params.delete("tab");
    const query = params.toString();
    window.history.replaceState(null, "", query ? `?${query}` : window.location.pathname);
  }

  function selectProject(id: string) {
    setSelectedId(id);
    syncUrl(id, activeTab);
  }

  function selectTab(tab: TabId) {
    setActiveTab(tab);
    syncUrl(selectedId, tab);
  }

  const selectedProject = projects.find((item) => item.id === selectedId) ?? null;

  return (
    <main className="app-shell">
      <header className="app-header">
        <div>
          <h1>AI Career Workbench</h1>
          <p className="brand-sub">
            P2 · Engineering Practice Dossier · Workspace UI
            <span className="api-base">API：{API_BASE}</span>
          </p>
        </div>
        <div className="health-row">
          <HealthPill label="API" state={apiHealth} />
          <HealthPill label="数据库" state={dbHealth} />
        </div>
      </header>

      <div className="toolbar">
        <label className="project-select">
          <span>当前项目</span>
          <select
            value={selectedId}
            onChange={(event) => selectProject(event.target.value)}
            data-testid="project-select"
          >
            <option value="">（未选择项目）</option>
            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                {project.name}
                {project.status === "archived" ? "（已归档）" : ""}
              </option>
            ))}
          </select>
        </label>
        {selectedProject ? (
          <div className="meta-row">
            <Badge tone={selectedProject.status === "active" ? "ok" : "neutral"}>
              {selectedProject.status === "active" ? "进行中" : "已归档（只读）"}
            </Badge>
            <span className="mono">ID {selectedProject.id}</span>
          </div>
        ) : null}
        <button
          type="button"
          className="btn"
          onClick={() => void loadProjects()}
          disabled={loading}
          data-testid="refresh-projects-button"
        >
          {loading ? "刷新中…" : "刷新项目"}
        </button>
      </div>

      <nav className="tab-nav" aria-label="P2 工作区导航">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            className={`tab-button${activeTab === tab.id ? " active" : ""}`}
            onClick={() => selectTab(tab.id)}
            data-testid={`tab-${tab.id}`}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      <ErrorBanner message={error} />

      <div className="tab-content">
        {activeTab === "projects" ? (
          <ProjectsTab
            projects={projects}
            selectedId={selectedId}
            onSelect={selectProject}
            onRefresh={async () => {
              await loadProjects();
            }}
          />
        ) : !selectedId ? (
          <div className="banner banner-info">
            请先在“项目”页创建或选择一个项目，再使用{tabLabel(activeTab)}功能。
          </div>
        ) : activeTab === "repositories" ? (
          <RepositoriesTab key={selectedId} projectId={selectedId} />
        ) : activeTab === "snapshots" ? (
          <SnapshotsTab key={selectedId} projectId={selectedId} />
        ) : activeTab === "evidence" ? (
          <EvidenceTab key={selectedId} projectId={selectedId} />
        ) : activeTab === "audits" ? (
          <AuditsTab key={selectedId} projectId={selectedId} />
        ) : activeTab === "contributions" ? (
          <ContributionsTab key={selectedId} projectId={selectedId} />
        ) : (
          <DossierTab key={selectedId} projectId={selectedId} />
        )}
      </div>
    </main>
  );
}

function tabLabel(tab: TabId): string {
  return TABS.find((item) => item.id === tab)?.label ?? tab;
}
