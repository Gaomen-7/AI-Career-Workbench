import { enumLabel, enumOptions, t } from "@/i18n";

export function Keys({ variable, key, group }: { variable: string; key: string; group: string }) {
  return (
    <div>
      <span>{t(variable)}</span>
      <span>{t(`nav.${key}`)}</span>
      <span>{t("no.such.key")}</span>
      <span>{enumLabel(group, "active")}</span>
      <span>{enumOptions("unknownGroup").map((o) => <span key={o.value}>{o.label}</span>)}</span>
    </div>
  );
}
