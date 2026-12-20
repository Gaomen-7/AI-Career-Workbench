"use client";

import { useCallback, useEffect, useState } from "react";
import {
  api,
  shortSha,
  type Repository,
  type Snapshot,
  type SnapshotFile,
} from "@/lib/api";
import { Badge, EmptyState, ErrorBanner, Field, Notice, Panel } from "@/components/ui";
import { enumLabel, formatApiError, formatBytes, formatInstant, t, type ApiErrorDisplay } from "@/i18n";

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
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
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
      setError(formatApiError(err));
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
        if (!cancelled) setError(formatApiError(err));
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
        if (!cancelled) setError(formatApiError(err));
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
        if (!cancelled) setError(formatApiError(err));
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [snapshotId]);

  async function importSnapshot() {
    if (!repoId) {
      setError(t("snapshots.repoRequired"));
      return;
    }
    const value = commitSha.trim();
    if (!value) {
      setError(t("snapshots.commitShaRequired"));
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const snapshot = await api.importSnapshot(repoId, value);
      setCommitSha("");
      setNotice(
        t("snapshots.imported", {
          sha: shortSha(snapshot.commit_sha),
          status: enumLabel("snapshotStatus", snapshot.snapshot_status),
        }),
      );
      await loadSnapshots(repoId);
      setSnapshotId(snapshot.id);
    } catch (err) {
      setError(formatApiError(err));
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
        title={t("snapshots.importPanelTitle")}
        description={t("snapshots.importPanelDescription")}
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
            aria-label={t("snapshots.selectRepoAria")}
            data-testid="snapshot-repo-select"
          >
            <option value="">{t("snapshots.selectRepoPlaceholder")}</option>
            {repos.map((repo) => (
              <option key={repo.id} value={repo.id}>
                {repo.name}
              </option>
            ))}
          </select>
          <Field label={t("snapshots.commitShaLabel")}>
            <input
              value={commitSha}
              onChange={(event) => setCommitSha(event.target.value)}
              placeholder={t("snapshots.commitShaPlaceholder")}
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
            {busy ? t("snapshots.importing") : t("snapshots.importButton")}
          </button>
        </div>
        {repos.length === 0 ? <EmptyState>{t("snapshots.emptyRepos")}</EmptyState> : null}
      </Panel>

      <Panel
        title={t("snapshots.historyTitle", { count: snapshots.length })}
        description={t("snapshots.historyDescription")}
        testId="snapshot-list-panel"
      >
        {snapshots.length === 0 ? (
          <EmptyState>{t("snapshots.empty")}</EmptyState>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>{t("snapshots.colCommitSha")}</th>
                <th>{t("snapshots.colStatus")}</th>
                <th>{t("snapshots.colIntegrity")}</th>
                <th>{t("snapshots.colFileCount")}</th>
                <th>{t("snapshots.colMetadataSize")}</th>
                <th>{t("snapshots.colImportedAt")}</th>
                <th>{t("snapshots.colCreatedAt")}</th>
                <th>{t("snapshots.colActions")}</th>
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
                      {enumLabel("snapshotStatus", snapshot.snapshot_status)}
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
                      {enumLabel("integrityStatus", snapshot.integrity_status)}
                    </Badge>
                  </td>
                  <td>{snapshot.file_count}</td>
                  <td>{formatBytes(snapshot.metadata_bytes)}</td>
                  <td>{formatInstant(snapshot.imported_at)}</td>
                  <td>{formatInstant(snapshot.created_at)}</td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-small"
                      onClick={() => setSnapshotId(snapshot.id)}
                      data-testid={`snapshot-select-${snapshot.id}`}
                    >
                      {t("common.view")}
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
          title={t("snapshots.detailTitle", { sha: shortSha(selectedSnapshot.commit_sha) })}
          description={t("snapshots.detailDescription")}
          testId="snapshot-detail-panel"
        >
          <dl className="kv-grid">
            <div>
              <dt>{t("snapshots.colCommitSha")}</dt>
              <dd className="mono break-all">{selectedSnapshot.commit_sha}</dd>
            </div>
            <div>
              <dt>{t("snapshots.treeSha")}</dt>
              <dd className="mono break-all">{selectedSnapshot.tree_sha}</dd>
            </div>
            <div>
              <dt>{t("snapshots.parentCommits")}</dt>
              <dd className="mono break-all">
                {selectedSnapshot.parent_commit_shas.length > 0
                  ? selectedSnapshot.parent_commit_shas.join(", ")
                  : t("snapshots.rootCommit")}
              </dd>
            </div>
            <div>
              <dt>{t("snapshots.authorLabel")}</dt>
              <dd>
                {t("snapshots.personLine", {
                  name: selectedSnapshot.author_name,
                  email: selectedSnapshot.author_email,
                  timestamp: selectedSnapshot.author_timestamp,
                  tz: selectedSnapshot.author_tz,
                })}
              </dd>
            </div>
            <div>
              <dt>{t("snapshots.committerLabel")}</dt>
              <dd>
                {t("snapshots.personLine", {
                  name: selectedSnapshot.committer_name,
                  email: selectedSnapshot.committer_email,
                  timestamp: selectedSnapshot.committer_timestamp,
                  tz: selectedSnapshot.committer_tz,
                })}
              </dd>
            </div>
            <div>
              <dt>{t("snapshots.importerVersion")}</dt>
              <dd>{selectedSnapshot.importer_version}</dd>
            </div>
            <div>
              <dt>{t("snapshots.lastVerifiedAt")}</dt>
              <dd>{formatInstant(selectedSnapshot.last_verified_at)}</dd>
            </div>
            <div>
              <dt>{t("snapshots.encoding")}</dt>
              <dd>{selectedSnapshot.commit_encoding ?? t("common.dash")}</dd>
            </div>
          </dl>
          <div className="sub-panel">
            <span className="field-label">{t("snapshots.commitMessageLabel")}</span>
            <pre className="code-block">{selectedSnapshot.commit_message}</pre>
          </div>
          <div className="sub-panel">
            <div className="meta-row">
              <strong>{t("snapshots.filesTitle", { count: files.length })}</strong>
              <span className="muted">{t("snapshots.filesHint")}</span>
            </div>
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("snapshots.colPath")}</th>
                  <th>{t("snapshots.colMode")}</th>
                  <th>{t("snapshots.colObjectType")}</th>
                  <th>{t("snapshots.colObjectSha")}</th>
                  <th>{t("snapshots.colSize")}</th>
                  <th>{t("snapshots.colFlags")}</th>
                  <th>{t("snapshots.colInspectionStatus")}</th>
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
                      {file.is_symlink ? (
                        <Badge tone="warn">{t("snapshots.flagSymlink")}</Badge>
                      ) : null}{" "}
                      {file.is_submodule ? (
                        <Badge tone="warn">{t("snapshots.flagSubmodule")}</Badge>
                      ) : null}
                      {!file.is_symlink && !file.is_submodule ? t("common.dash") : null}
                    </td>
                    <td>{enumLabel("contentInspectionStatus", file.content_inspection_status)}</td>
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
