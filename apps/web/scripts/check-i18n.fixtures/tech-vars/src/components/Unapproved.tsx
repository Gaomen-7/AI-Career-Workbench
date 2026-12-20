function getLabel(): string {
  return "Hi";
}

export function Unapproved({ project }: { project: { name: string } }) {
  return <div><span>{getLabel()}</span><span>{project.name.toUpperCase()}</span></div>;
}
