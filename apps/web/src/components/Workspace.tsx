"use client";

import { useCallback, useEffect, useState } from "react";
import { api, API_BASE, type Project } from "@/lib/api";
import { Badge, ErrorBanner } from "@/components/ui";
import AuditsTab from "@/components/AuditsTab";
import CareerPackTab from "@/components/CareerPackTab";
import ResumeTab from "@/components/ResumeTab";
import ContributionsTab from "@/components/ContributionsTab";
import DossierTab from "@/components/DossierTab";
import EvidenceTab from "@/components/EvidenceTab";
import GapTab from "@/components/GapTab";
import JobTab from "@/components/JobTab";
import MappingTab from "@/components/MappingTab";
import ProfileTab from "@/components/ProfileTab";
import ProjectsTab from "@/components/ProjectsTab";
import RepositoriesTab from "@/components/RepositoriesTab";
import SkillsTab from "@/components/SkillsTab";
import SnapshotsTab from "@/components/SnapshotsTab";
import { formatApiError, t, type ApiErrorDisplay } from "@/i18n";
import { useWorkbenchSelection, type TabId } from "@/lib/workbench";

const TABS: TabId[] = [
  "projects",
  "repositories",
  "snapshots",
  "evidence",
  "audits",
  "contributions",
  "dossier",
  "job",
  "profile",
  "skills",
  "mapping",
  "gap",
  "careerPack",
  "resume",
];

const TAB_ITEMS: ReadonlyArray<{ id: TabId; label: string }> = [
  { id: "projects", label: t("nav.projects") },
  { id: "repositories", label: t("nav.repositories") },
  { id: "snapshots", label: t("nav.snapshots") },
  { id: "evidence", label: t("nav.evidence") },
  { id: "audits", label: t("nav.audits") },
  { id: "contributions", label: t("nav.contributions") },
  { id: "dossier", label: t("nav.dossier") },
  { id: "job", label: t("nav.job") },
  { id: "profile", label: t("nav.profile") },
  { id: "skills", label: t("nav.skills") },
  { id: "mapping", label: t("nav.mapping") },
  { id: "gap", label: t("nav.gap") },
  { id: "careerPack", label: t("nav.careerPack") },
  { id: "resume", label: t("nav.resume") },
];

const P3_TABS: TabId[] = ["job", "profile", "skills", "mapping", "gap", "careerPack", "resume"];

type HealthState = "loading" | "ok" | "error";

function HealthPill({ label, state }: { label: string; state: HealthState }) {
  if (state === "loading") {
    return <Badge tone="neutral">{t("app.healthLine", { label, status: t("app.healthChecking") })}</Badge>;
  }
  if (state === "ok") {
    return <Badge tone="ok">{t("app.healthLine", { label, status: t("app.healthOk") })}</Badge>;
  }
  return <Badge tone="danger">{t("app.healthLine", { label, status: t("app.healthError") })}</Badge>;
}

export default function Workspace() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [activeTab, setActiveTab] = useState<TabId>("projects");
  const [apiHealth, setApiHealth] = useState<HealthState>("loading");
  const [dbHealth, setDbHealth] = useState<HealthState>("loading");
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
  const [loading, setLoading] = useState(true);
  const { selection, updateSelection } = useWorkbenchSelection();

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
      setError(formatApiError(err));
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
        if (tabParam && TABS.includes(tabParam as TabId)) {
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
          <h1>{t("app.title")}</h1>
          <p className="brand-sub">
            {t("app.brandSub")}
            <span className="api-base">{t("common.apiBase", { base: API_BASE })}</span>
          </p>
        </div>
        <div className="health-row">
          <HealthPill label={t("app.apiLabel")} state={apiHealth} />
          <HealthPill label={t("app.dbLabel")} state={dbHealth} />
        </div>
      </header>

      <div className="toolbar">
        <label className="project-select">
          <span>{t("app.chooseProject")}</span>
          <select
            value={selectedId}
            onChange={(event) => selectProject(event.target.value)}
            data-testid="project-select"
          >
            <option value="">{t("app.chooseProjectPlaceholder")}</option>
            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                {project.name}
                {project.status === "archived" ? t("app.archivedSuffix") : ""}
              </option>
            ))}
          </select>
        </label>
        {selectedProject ? (
          <div className="meta-row">
            <Badge tone={selectedProject.status === "active" ? "ok" : "neutral"}>
              {selectedProject.status === "active" ? t("app.active") : t("app.archivedReadonly")}
            </Badge>
            <span className="mono">{t("common.idLabel", { id: selectedProject.id })}</span>
          </div>
        ) : null}
        <button
          type="button"
          className="btn"
          onClick={() => void loadProjects()}
          disabled={loading}
          data-testid="refresh-projects-button"
        >
          {loading ? t("app.refreshing") : t("app.refresh")}
        </button>
      </div>

      <nav className="tab-nav" aria-label={t("app.navAria")}>
        {TAB_ITEMS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`tab-button${activeTab === item.id ? " active" : ""}`}
            onClick={() => selectTab(item.id)}
            data-testid={`tab-${item.id}`}
          >
            {item.label}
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
        ) : P3_TABS.includes(activeTab) ? (
          activeTab === "job" ? (
            <JobTab selection={selection} onSelect={updateSelection} onNavigate={selectTab} />
          ) : activeTab === "profile" ? (
            <ProfileTab selection={selection} onSelect={updateSelection} onNavigate={selectTab} />
          ) : activeTab === "skills" ? (
            <SkillsTab />
          ) : activeTab === "mapping" ? (
            <MappingTab selection={selection} onSelect={updateSelection} onNavigate={selectTab} />
          ) : activeTab === "gap" ? (
            <GapTab selection={selection} onSelect={updateSelection} onNavigate={selectTab} />
          ) : activeTab === "careerPack" ? (
            <CareerPackTab selection={selection} onSelect={updateSelection} onNavigate={selectTab} />
          ) : (
            <ResumeTab selection={selection} onNavigate={selectTab} />
          )
        ) : !selectedId ? (
          <div className="banner banner-info">
            {t("app.selectProjectFirst", { tab: tabLabel(activeTab) })}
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
  switch (tab) {
    case "projects":
      return t("nav.projects");
    case "repositories":
      return t("nav.repositories");
    case "snapshots":
      return t("nav.snapshots");
    case "evidence":
      return t("nav.evidence");
    case "audits":
      return t("nav.audits");
    case "contributions":
      return t("nav.contributions");
    case "dossier":
      return t("nav.dossier");
    case "job":
      return t("nav.job");
    case "profile":
      return t("nav.profile");
    case "skills":
      return t("nav.skills");
    case "mapping":
      return t("nav.mapping");
    case "gap":
      return t("nav.gap");
    case "careerPack":
      return t("nav.careerPack");
    case "resume":
      return t("nav.resume");
  }
}
