import { t } from "@/i18n";

export function Danger() {
  return <div dangerouslySetInnerHTML={{ __html: t("nav.projects") }} />;
}
