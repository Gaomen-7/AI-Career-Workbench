"use client";

import { useCallback, useEffect, useState } from "react";
import { api, shortSha, type DiscoverItem, type Repository } from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Notice, Panel } from "@/components/ui";
import { enumLabel, formatApiError, t, type ApiErrorDisplay } from "@/i18n";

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
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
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
      setError(formatApiError(err));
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
      setError(formatApiError(err));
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
      setNotice(t("repositories.registered", { name: repo.name }));
      await refresh();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  async function linkRepo() {
    if (!linkSelect) {
      setError(t("repositories.linkRequired"));
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await api.linkRepository(projectId, linkSelect);
      setLinkSelect("");
      setNotice(t("repositories.linked"));
      await refresh();
    } catch (err) {
      setError(formatApiError(err));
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
      setNotice(t("repositories.unlinked"));
      await refresh();
    } catch (err) {
      setError(formatApiError(err));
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
        title={t("repositories.discoverTitle")}
        description={t("repositories.discoverDescription")}
        actions={
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void runDiscover()}
            disabled={busy}
            data-testid="discover-button"
          >
            {busy ? t("repositories.processing") : t("repositories.scanWorkspace")}
          </button>
        }
        testId="repositories-discover-panel"
      >
        <div className="form-grid form-grid-2">
          <Field label={t("repositories.pathLabel")}>
            <input
              value={pathInput}
              onChange={(event) => setPathInput(event.target.value)}
              placeholder={t("repositories.pathPlaceholder")}
              data-testid="repository-path-input"
            />
          </Field>
          <Field label={t("repositories.nameLabel")}>
            <input
              value={nameInput}
              onChange={(event) => setNameInput(event.target.value)}
              maxLength={200}
              placeholder={t("repositories.namePlaceholder")}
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
          {t("repositories.register")}
        </button>
        {discoverItems ? (
          <div className="sub-panel" data-testid="discover-results">
            <div className="meta-row">
              <span>{t("repositories.candidates", { count: discoverItems.length })}</span>
              <span>
                {t("repositories.truncated", {
                  value: discoverMeta?.truncated ? t("common.yes") : t("common.no"),
                })}
              </span>
              <span>
                {t("repositories.scanComplete", {
                  value: discoverMeta?.scan_complete ? t("common.yes") : t("common.no"),
                })}
              </span>
              <span>
                {t("repositories.scanErrors", { count: discoverMeta?.scan_error_count ?? 0 })}
              </span>
            </div>
            {discoverItems.length === 0 ? (
              <EmptyState>{t("repositories.noCandidates")}</EmptyState>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>{t("repositories.relativePath")}</th>
                    <th>{t("repositories.name")}</th>
                    <th>{t("repositories.layoutStatus")}</th>
                    <th>{t("repositories.actions")}</th>
                  </tr>
                </thead>
                <tbody>
                  {discoverItems.map((item) => (
                    <tr key={item.path_relative}>
                      <td>{item.path_relative || "."}</td>
                      <td>{item.name}</td>
                      <td>
                        <Badge tone={item.layout_status === "ok" ? "ok" : "danger"}>
                          {enumLabel("repositoryLayoutStatus", item.layout_status)}
                        </Badge>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-small"
                          disabled={busy || item.layout_status !== "ok"}
                          onClick={() => void register(item.path_relative)}
                        >
                          {t("repositories.registerAction")}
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
        title={t("repositories.linkedTitle", { count: linked.length })}
        description={t("repositories.linkedDescription")}
        testId="project-repositories-panel"
      >
        <div className="inline-form">
          <select
            value={linkSelect}
            onChange={(event) => setLinkSelect(event.target.value)}
            aria-label={t("repositories.chooseRepo")}
            data-testid="link-repository-select"
          >
            <option value="">{t("repositories.chooseRepoPlaceholder")}</option>
            {candidates.map((repo) => (
              <option key={repo.id} value={repo.id}>
                {t("repositories.optionLabel", { name: repo.name, sha: shortSha(repo.id) })}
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
            {t("repositories.linkButton")}
          </button>
        </div>
        {linked.length === 0 ? (
          <EmptyState>{t("repositories.emptyLinked")}</EmptyState>
        ) : (
          <div className="list-stack">
            {linked.map((repo) => (
              <article key={repo.id} className="list-card">
                <div className="list-card-main">
                  <div className="list-card-title">
                    <strong>{repo.name}</strong>
                    <Badge tone={repo.availability_status === "available" ? "ok" : "danger"}>
                      {repo.availability_status === "available"
                        ? t("repositories.available")
                        : t("repositories.unavailable")}
                    </Badge>
                  </div>
                  <div className="meta-row">
                    <span>{t("common.idLabel", { id: shortSha(repo.id) })}</span>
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
                    {t("repositories.unlink")}
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </Panel>

      <Panel
        title={t("repositories.allTitle", { count: allRepos.length })}
        testId="all-repositories-panel"
      >
        {allRepos.length === 0 ? (
          <EmptyState>{t("repositories.emptyAll")}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>{t("repositories.name")}</th>
                <th>{t("repositories.normalizedPath")}</th>
                <th>{t("repositories.availability")}</th>
              </tr>
            </thead>
            <tbody>
              {allRepos.map((repo) => (
                <tr key={repo.id}>
                  <td>{repo.name}</td>
                  <td className="mono path-text">{repo.path_normalized}</td>
                  <td>{enumLabel("repositoryAvailabilityStatus", repo.availability_status)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </div>
  );
}
