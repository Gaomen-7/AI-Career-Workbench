"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { resumeApi, type ResumePrintDocument } from "@/lib/api";
import { formatApiError, formatInstant, t, type ApiErrorDisplay } from "@/i18n";

function PrintPeriod({
  start,
  end,
  isCurrent,
}: {
  start: string | null;
  end: string | null;
  isCurrent: boolean;
}) {
  const text = isCurrent
    ? start
      ? t("resume.rangeOpen", { start })
      : t("resume.rangeCurrent")
    : start && end
      ? t("resume.rangeBoth", { start, end })
      : (start ?? end ?? "");
  if (!text) return null;
  return <p className="print-period">{text}</p>;
}

function PrintView() {
  const searchParams = useSearchParams();
  const resumeId = searchParams.get("id") ?? "";
  const [doc, setDoc] = useState<ResumePrintDocument | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiErrorDisplay | string | null>(null);

  const load = useCallback(async () => {
    if (!resumeId) {
      setDoc(null);
      setError(t("print.missingId"));
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const result = await resumeApi.getResumePrintDocument(resumeId);
      setDoc(result);
      setError(null);
    } catch (err) {
      setDoc(null);
      setError(formatApiError(err));
    } finally {
      setLoading(false);
    }
  }, [resumeId]);

  useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(() => {
      void (async () => {
        if (cancelled) return;
        await load();
      })();
    }, 0);
    function recheck() {
      if (document.visibilityState === "visible") void load();
    }
    window.addEventListener("focus", recheck);
    document.addEventListener("visibilitychange", recheck);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
      window.removeEventListener("focus", recheck);
      document.removeEventListener("visibilitychange", recheck);
    };
  }, [load]);

  return (
    <main className="print-page" data-testid="resume-print-page">
      <div className="print-toolbar no-print">
        <div>
          <h1>{t("print.pageTitle")}</h1>
          <p className="muted">{t("print.backHint")}</p>
          <p className="muted">{t("print.manualHint")}</p>
        </div>
        <div className="row-actions">
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => window.print()}
            disabled={!doc}
            data-testid="resume-print-action-button"
          >
            {t("print.printButton")}
          </button>
          <button
            type="button"
            className="btn"
            onClick={() => void load()}
            disabled={loading}
            data-testid="resume-print-reload-button"
          >
            {t("print.reload")}
          </button>
        </div>
      </div>

      {loading ? (
        <p className="muted no-print" data-testid="resume-print-loading">
          {t("print.loading")}
        </p>
      ) : null}

      {error ? (
        <div className="banner banner-error no-print" role="alert" data-testid="resume-print-error">
          <div>{typeof error === "string" ? error : error.title}</div>
        </div>
      ) : null}

      {doc ? (
        <article className="print-sheet" data-testid="resume-print-document">
          <header>
            <h1 data-testid="print-name">{doc.resume.basics.full_name || " "}</h1>
            {[
              doc.resume.basics.email,
              doc.resume.basics.phone,
              doc.resume.basics.location,
              ...doc.resume.basics.links,
            ].filter((item): item is string => Boolean(item && item.trim())).length > 0 ? (
              <p className="print-contact" data-testid="print-contact">
                {[
                  doc.resume.basics.email,
                  doc.resume.basics.phone,
                  doc.resume.basics.location,
                  ...doc.resume.basics.links,
                ]
                  .filter((item): item is string => Boolean(item && item.trim()))
                  .join(" ｜ ")}
              </p>
            ) : null}
            {doc.resume.headline ? <p data-testid="print-headline">{doc.resume.headline}</p> : null}
            {doc.resume.target_role ? (
              <p data-testid="print-target">
                {t("print.target", { value: doc.resume.target_role })}
              </p>
            ) : null}
          </header>

          {doc.resume.summary ? (
            <section data-testid="print-summary">
              <h2>{t("print.summary")}</h2>
              <p style={{ whiteSpace: "pre-wrap" }}>{doc.resume.summary}</p>
            </section>
          ) : null}

          {doc.resume.skills.length > 0 ? (
            <section data-testid="print-skills">
              <h2>{t("print.skills")}</h2>
              <ul>
                {doc.resume.skills.map((skill, index) => (
                  <li key={index}>{skill}</li>
                ))}
              </ul>
            </section>
          ) : null}

          {doc.resume.experiences.length > 0 ? (
            <section data-testid="print-experiences">
              <h2>{t("print.experiences")}</h2>
              {doc.resume.experiences.map((entry, index) => (
                <div key={index} className="print-entry">
                  <h3>
                    {[entry.role_title, entry.organization].filter(Boolean).join(" · ") ||
                      t("print.selfDeclared")}
                  </h3>
                  <PrintPeriod
                    start={entry.start_date}
                    end={entry.end_date}
                    isCurrent={entry.is_current}
                  />
                  {entry.description ? (
                    <p style={{ whiteSpace: "pre-wrap" }}>{entry.description}</p>
                  ) : null}
                  {entry.highlights.filter((item) => item.trim()).length > 0 ? (
                    <ul>
                      {entry.highlights
                        .filter((item) => item.trim())
                        .map((item, hIndex) => (
                          <li key={hIndex}>{item}</li>
                        ))}
                    </ul>
                  ) : null}
                </div>
              ))}
            </section>
          ) : null}

          {doc.resume.education.length > 0 ? (
            <section data-testid="print-education">
              <h2>{t("print.education")}</h2>
              {doc.resume.education.map((entry, index) => (
                <div key={index} className="print-entry">
                  <h3>{entry.institution}</h3>
                  {[entry.degree, entry.field_of_study].filter(Boolean).length > 0 ? (
                    <p>{[entry.degree, entry.field_of_study].filter(Boolean).join(" · ")}</p>
                  ) : null}
                  <PrintPeriod
                    start={entry.start_date}
                    end={entry.end_date}
                    isCurrent={entry.is_current}
                  />
                  {entry.description ? (
                    <p style={{ whiteSpace: "pre-wrap" }}>{entry.description}</p>
                  ) : null}
                  {entry.highlights.filter((item) => item.trim()).length > 0 ? (
                    <ul>
                      {entry.highlights
                        .filter((item) => item.trim())
                        .map((item, hIndex) => (
                          <li key={hIndex}>{item}</li>
                        ))}
                    </ul>
                  ) : null}
                </div>
              ))}
            </section>
          ) : null}
        </article>
      ) : null}

      {doc ? (
        <p className="muted no-print" data-testid="resume-print-meta">
          {formatInstant(doc.confirmed_at)}
        </p>
      ) : null}
    </main>
  );
}

export default function ResumePrintPage() {
  return (
    <Suspense fallback={<main className="print-page" />}>
      <PrintView />
    </Suspense>
  );
}