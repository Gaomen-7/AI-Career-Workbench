import { enumLabel, enumOptions, formatApiError, formatBytes, formatCalendarDate, formatDateRange, formatInstant, formatNumber, formatUnixSeconds, t } from "@/i18n";

interface Project {
  id: string;
  name: string;
  status: string;
  created_at: string;
}

export function Positive({ project }: { project: Project }) {
  const { status } = project;
  const friendly = enumLabel("projectStatus", status);
  return (
    <section>
      <h2>{t("nav.projects")}</h2>
      <span>{friendly}</span>
      <span>{enumLabel("projectStatus", project.status)}</span>
      <span>{project.name}</span>
      <span>{formatInstant(project.created_at)}</span>
      <span>{formatBytes(1024)}</span>
      <span>{formatCalendarDate("2026-09-01", "day")}</span>
      <span>{formatDateRange("2024-06-01", "month", null, null, false)}</span>
      <span>{formatNumber(1024)}</span>
      <span>{formatUnixSeconds(1734456789) ?? t("common.unknownValue")}</span>
      <select>
        {enumOptions("projectStatus").map((option) => (
          <option key={option.value} value={option.value}>{option.label}</option>
        ))}
      </select>
      <button>{t("errors.unknownWithCode", { code: "x_y" })}</button>
      <details>
        <summary>{t("common.loading")}</summary>
        <pre>{JSON.stringify(project, null, 2)}</pre>
      </details>
      <p>{formatApiError(new Error("boom")).title}</p>
    </section>
  );
}

export function PositiveAliases({ project }: { project: Project }) {
  let status: string;
  ({ status } = project);
  const label = enumLabel("projectStatus", status);
  let s: string;
  s = project.status;
  const label2 = enumLabel("projectStatus", s);
  return <span>{label}{label2}</span>;
}
