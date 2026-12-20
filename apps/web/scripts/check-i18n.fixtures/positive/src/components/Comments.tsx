// 中文注释：仅注释不应触发 AST 规则
import { t } from "@/i18n";

export function Comments() {
  /* 中文块注释 */
  return <span>{t("nav.projects")}</span>;
}
