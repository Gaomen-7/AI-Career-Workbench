"use client";

import type { ReactNode } from "react";
import { t, type ApiErrorDisplay } from "@/i18n";

export function Panel({
  title,
  description,
  actions,
  children,
  testId,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
  children: ReactNode;
  testId?: string;
}) {
  return (
    <section className="panel" data-testid={testId}>
      <header className="panel-head">
        <div>
          <h2>{title}</h2>
          {description ? <p className="muted">{description}</p> : null}
        </div>
        {actions ? <div className="panel-actions">{actions}</div> : null}
      </header>
      {children}
    </section>
  );
}

export type BadgeTone =
  | "neutral"
  | "ok"
  | "warn"
  | "danger"
  | "info"
  | "user"
  | "agent"
  | "git"
  | "system"
  | "fixture";

export function Badge({ tone = "neutral", children }: { tone?: BadgeTone; children: ReactNode }) {
  return <span className={`badge tone-${tone}`}>{children}</span>;
}

export function ErrorBanner({ message }: { message: string | ApiErrorDisplay | null }) {
  if (!message) return null;
  const display = typeof message === "string" ? { title: message } : message;
  return (
    <div className="banner banner-error" role="alert">
      <div>{display.title}</div>
      {display.detail || display.requestId ? (
        <details className="error-tech">
          <summary>{t("common.techDetailsLabel")}</summary>
          {display.detail ? <div>{display.detail}</div> : null}
          {display.requestId ? (
            <div className="mono">{t("common.requestIdLabel", { requestId: display.requestId })}</div>
          ) : null}
        </details>
      ) : null}
    </div>
  );
}

export function Notice({ tone = "info", children }: { tone?: "info" | "warn" | "ok"; children: ReactNode }) {
  return <div className={`banner banner-${tone}`}>{children}</div>;
}

export function EmptyState({ children }: { children: ReactNode }) {
  return <div className="empty-state">{children}</div>;
}

export function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: ReactNode;
}) {
  return (
    <label className="field">
      <span className="field-label">{label}</span>
      {children}
      {hint ? <span className="field-hint">{hint}</span> : null}
    </label>
  );
}

export function sourceTone(sourceType: string): BadgeTone {
  switch (sourceType) {
    case "git_metadata":
      return "git";
    case "system_verified":
      return "system";
    case "agent_reported":
      return "agent";
    case "user_declared":
    case "user_uploaded":
      return "user";
    default:
      return "neutral";
  }
}

export function verificationTone(status: string): BadgeTone {
  switch (status) {
    case "system_verified":
    case "source_checked":
      return "ok";
    case "unverified":
      return "warn";
    case "rejected":
    case "stale":
      return "danger";
    default:
      return "neutral";
  }
}
