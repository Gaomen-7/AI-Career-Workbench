import { t } from "@/i18n";

export function BadText({ cond }: { cond: boolean }) {
  return (
    <div>
      <button>保存 Save</button>
      <button title="硬编码" placeholder="请输入名称">x</button>
      <span>{"已归档"}</span>
      <span>{cond ? "是" : "否"}</span>
      <span>{" "}</span>
      <span>{t("nav.projects")}</span>
    </div>
  );
}
