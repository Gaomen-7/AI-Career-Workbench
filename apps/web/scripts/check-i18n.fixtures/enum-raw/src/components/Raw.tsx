import type { Project } from "./Types";

export function Direct({ project }: { project: Project }) {
  return <span>{project.status}</span>;
}

export function Destructured({ project }: { project: Project }) {
  const { status } = project;
  return <span>{status}</span>;
}

export function Renamed({ project }: { project: Project }) {
  const { status: s } = project;
  return <span>{s}</span>;
}

export function ParamDestructure({ status }: { status: string }) {
  return <span>{status}</span>;
}

export function Indexed({ project }: { project: Project }) {
  return <span>{project["status"]}</span>;
}

export function TemplateIndexed({ project }: { project: Project }) {
  return <span>{project[`status`]}</span>;
}

export function Dynamic({ project, key }: { project: Project; key: string }) {
  return <span>{project[key]}</span>;
}

export function AliasChain({ project }: { project: Project }) {
  const s = project.status;
  const t2 = s;
  return <span>{t2}</span>;
}
