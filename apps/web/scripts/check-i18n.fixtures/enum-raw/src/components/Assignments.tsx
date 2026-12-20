import type { Project } from "./Types";

export function AssignDestructure({ project }: { project: Project }) {
  let status: string;
  ({ status } = project);
  return <span>{status}</span>;
}

export function AssignDestructureRenamed({ project }: { project: Project }) {
  let s: string;
  ({ status: s } = project);
  return <span>{s}</span>;
}

export function AssignParen({ project }: { project: Project }) {
  let a: string;
  (a = project.status);
  return <span>{a}</span>;
}

export function AssignChain({ project }: { project: Project }) {
  let s: string;
  s = project.status;
  let t2: string;
  t2 = s;
  return <span>{t2}</span>;
}

export function AssignIndex({ project }: { project: Project }) {
  let q: string;
  q = project["status"];
  return <span>{q}</span>;
}
