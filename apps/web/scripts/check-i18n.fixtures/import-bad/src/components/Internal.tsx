import { hasMessage, t } from "@/i18n";

export function Internal() {
  void hasMessage("nav.projects");
  return <span>{t("nav.projects")}</span>;
}
