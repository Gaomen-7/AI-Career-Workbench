"use client";

import { useCallback, useEffect, useState } from "react";
import type { ChangeEvent } from "react";
import {
  api,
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
  sourceTone,
  verificationTone,
} from "@/components/ui";
import { enumLabel, enumOptions, formatApiError, formatBytes, formatInstant, t, type ApiErrorDisplay } from "@/i18n";

interface Props {
  projectId: string;
}

function parseLocator(raw: string, allowEmpty: boolean): Record<string, unknown> | null {
  if (!raw.trim()) {
    return allowEmpty ? null : {};
  }
  const parsed: unknown = JSON.parse(raw);
  if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
    throw new Error("invalid locator");
  }
  return parsed as Record<string, unknown>;
}

function LocatorSummary({ evidence }: { evidence: Evidence }) {
  const locator = evidence.locator_json;
  const keys = Object.keys(locator);
  if (keys.length === 0) return <span className="muted">{t("evidence.noLocator")}</span>;
  return (
    <div className="locator-box">
      {evidence.content_hash ? (
        <div>
          {t("evidence.locatorContentSha")}
          <span className="mono break-all">{evidence.content_hash}</span>
        </div>
      ) : null}
      <details>
        <summary>{t("evidence.locatorSummary", { count: keys.length })}</summary>
        <div className="meta-row">
          <span>{t("common.techDetailsLabel")}</span>
        </div>
        {typeof locator.display_filename === "string" ? (
          <div>
            {t("evidence.locatorFile")}
            <span className="mono">{locator.display_filename}</span>
            {typeof locator.size_bytes === "number"
              ? t("evidence.locatorFileSize", { size: formatBytes(locator.size_bytes) })
              : null}
          </div>
        ) : null}
        {typeof locator.storage_id === "string" ? (
          <div>
            {t("evidence.locatorStorageId")}
            <span className="mono">{locator.storage_id}</span>
          </div>
        ) : null}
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
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);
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
      setError(formatApiError(err));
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
      setError(t("evidence.errorTitleAndRefRequired"));
      return;
    }
    let locator: Record<string, unknown>;
    try {
      locator = parseLocator(declLocator, false) ?? {};
    } catch {
      setError(t("evidence.errorLocatorObject"));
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
      await api.declareEvidence(projectId, body);
      setDeclTitle("");
      setDeclDescription("");
      setDeclSourceRef("");
      setDeclLocator("{}");
      setNotice(t("evidence.declaredNotice"));
      await load();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  async function upload() {
    setError(null);
    setNotice(null);
    if (!uploadFile) {
      setError(t("evidence.errorFileRequired"));
      return;
    }
    if (!uploadTitle.trim()) {
      setError(t("evidence.errorUploadTitleRequired"));
      return;
    }
    let locator: Record<string, unknown> | null = null;
    try {
      locator = parseLocator(uploadLocator, true);
    } catch {
      setError(t("evidence.errorLocatorObject"));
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
      await api.uploadEvidence(projectId, form);
      setUploadFile(null);
      setUploadTitle("");
      setUploadDescription("");
      setUploadLocator("");
      setNotice(t("evidence.uploadedNotice"));
      await load();
    } catch (err) {
      setError(formatApiError(err));
    } finally {
      setBusy(false);
    }
  }

  function onFileChange(event: ChangeEvent<HTMLInputElement>) {
    setUploadFile(event.target.files?.[0] ?? null);
  }

  const evidenceTypeOptions = enumOptions("evidenceType");
  const sourceOptions = enumOptions("evidenceSourceType");

  return (
    <div className="tab-stack">
      <ErrorBanner message={error} />
      {notice ? <Notice tone="ok">{notice}</Notice> : null}
      <Notice tone="info">{t("evidence.note")}</Notice>

      <div className="tab-grid">
        <Panel
          title={t("evidence.declareTitle")}
          description={t("evidence.declareDescription")}
          testId="evidence-declare-panel"
        >
          <div className="form-grid">
            <Field label={t("evidence.evidenceTypeLabel")}>
              <select value={declType} onChange={(event) => setDeclType(event.target.value)}>
                {evidenceTypeOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {t("evidence.optionWithCode", { label: option.label, value: option.value })}
                  </option>
                ))}
              </select>
            </Field>
            <Field label={t("evidence.titleLabel")}>
              <input
                value={declTitle}
                onChange={(event) => setDeclTitle(event.target.value)}
                maxLength={300}
                data-testid="evidence-title-input"
              />
            </Field>
            <Field label={t("evidence.descriptionLabel")}>
              <textarea
                value={declDescription}
                onChange={(event) => setDeclDescription(event.target.value)}
                rows={2}
              />
            </Field>
            <Field label={t("evidence.sourceRefLabel")}>
              <input
                value={declSourceRef}
                onChange={(event) => setDeclSourceRef(event.target.value)}
                placeholder={t("evidence.sourceRefPlaceholder")}
                data-testid="evidence-source-ref-input"
              />
            </Field>
            <Field label={t("evidence.repoLabel")}>
              <select
                value={declRepoId}
                onChange={(event) => setDeclRepoId(event.target.value)}
              >
                <option value="">{t("evidence.repoNone")}</option>
                {repos.map((repo) => (
                  <option key={repo.id} value={repo.id}>
                    {repo.name}
                  </option>
                ))}
              </select>
            </Field>
            <Field label={t("evidence.locatorLabel")} hint={t("evidence.locatorHint")}>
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
            {busy ? t("common.submitting") : t("evidence.declareButton")}
          </button>
        </Panel>

        <Panel
          title={t("evidence.uploadTitle")}
          description={t("evidence.uploadDescription")}
          testId="evidence-upload-panel"
        >
          <div className="form-grid">
            <Field label={t("evidence.fileLabel")}>
              <input
                type="file"
                onChange={onFileChange}
                data-testid="evidence-upload-file"
              />
            </Field>
            <Field label={t("evidence.evidenceTypeLabel")}>
              <select value={uploadType} onChange={(event) => setUploadType(event.target.value)}>
                {evidenceTypeOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {t("evidence.optionWithCode", { label: option.label, value: option.value })}
                  </option>
                ))}
              </select>
            </Field>
            <Field label={t("evidence.uploadTitleLabel")}>
              <input
                value={uploadTitle}
                onChange={(event) => setUploadTitle(event.target.value)}
                maxLength={300}
                data-testid="evidence-upload-title"
              />
            </Field>
            <Field label={t("evidence.uploadDescriptionLabel")}>
              <textarea
                value={uploadDescription}
                onChange={(event) => setUploadDescription(event.target.value)}
                rows={2}
              />
            </Field>
            <Field label={t("evidence.uploadLocatorLabel")}>
              <input
                className="mono"
                value={uploadLocator}
                onChange={(event) => setUploadLocator(event.target.value)}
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
            {busy ? t("evidence.uploading") : t("evidence.uploadButton")}
          </button>
        </Panel>
      </div>

      <Panel
        title={t("evidence.listTitle", { count: evidence.length })}
        description={t("evidence.listDescription")}
        actions={
          <div className="inline-form">
            <select
              value={sourceFilter}
              onChange={(event) => setSourceFilter(event.target.value)}
              aria-label={t("evidence.filterSourceAria")}
              data-testid="evidence-source-filter"
            >
              <option value="">{t("evidence.allSources")}</option>
              {sourceOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <select
              value={typeFilter}
              onChange={(event) => setTypeFilter(event.target.value)}
              aria-label={t("evidence.filterTypeAria")}
              data-testid="evidence-type-filter"
            >
              <option value="">{t("evidence.allTypes")}</option>
              {evidenceTypeOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <button type="button" className="btn btn-small" onClick={() => void load()}>
              {t("common.refresh")}
            </button>
          </div>
        }
        testId="evidence-list-panel"
      >
        {evidence.length === 0 ? (
          <EmptyState>{t("evidence.empty")}</EmptyState>
        ) : (
          <div className="list-stack">
            {evidence.map((item) => (
              <article key={item.id} className="list-card column" data-testid={`evidence-card-${item.id}`}>
                <div className="list-card-title">
                  <strong>{item.title}</strong>
                  <Badge tone={sourceTone(item.source_type)}>
                    {enumLabel("evidenceSourceType", item.source_type)}
                  </Badge>
                  <Badge tone={verificationTone(item.verification_status)}>
                    {enumLabel("verificationStatus", item.verification_status)}
                  </Badge>
                  <Badge tone="neutral">
                    {enumLabel("evidenceType", item.evidence_type)}
                  </Badge>
                </div>
                {item.description ? <p>{item.description}</p> : null}
                <div className="meta-row">
                  <span>{t("evidence.sourceRefValue", { value: item.source_reference })}</span>
                  <span>
                    {t("evidence.createdBy", { value: item.created_by ?? t("common.dash") })}
                  </span>
                  <span>{t("evidence.created", { time: formatInstant(item.created_at) })}</span>
                </div>
                <LocatorSummary evidence={item} />
                {item.verification_json ? (
                  <details>
                    <summary>{t("common.techDetailsLabel")}</summary>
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
