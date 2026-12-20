import { t } from "@/i18n";

export function Params({ base, dynamicParams }: { base: Record<string, string>; dynamicParams: Record<string, string | number> }) {
  return (
    <div>
      <span>{t("errors.unknownWithCode", {})}</span>
      <span>{t("errors.unknownWithCode", { code: "x", extra: "y" })}</span>
      <span>{t("errors.unknownWithCode", { ...base })}</span>
      <span>{t("nav.projects", { code: "x" })}</span>
      <span>{t("errors.unknownWithCode", { code: "" })}</span>
      <span>{t("errors.unknownWithCode", dynamicParams)}</span>
    </div>
  );
}
