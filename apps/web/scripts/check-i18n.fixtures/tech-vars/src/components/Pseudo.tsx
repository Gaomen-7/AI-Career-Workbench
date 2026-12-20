export function Pseudo() {
  const t = (s: string) => s;
  return <button>{t("删除")}</button>;
}
