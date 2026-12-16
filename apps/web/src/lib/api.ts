// Typed API client for the P2 Engineering Practice Dossier workspace.
// Every stateful write carries a fresh Idempotency-Key (UUID); GETs never do.

export const API_BASE: string =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

export interface ApiErrorBody {
  code: string;
  message: string;
  request_id: string;
}

export class ApiError extends Error {
  status: number;
  code: string;
  requestId: string;

  constructor(status: number, body: Partial<ApiErrorBody>, fallback: string) {
    super(body.message ?? fallback);
    this.status = status;
    this.code = body.code ?? `http_${status}`;
    this.requestId = body.request_id ?? "";
  }
}

function newKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  body?: unknown;
  formData?: FormData;
  idempotencyKey?: string;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = options.method ?? "GET";
  const headers: Record<string, string> = {};
  let body: BodyInit | undefined;
  if (options.formData) {
    body = options.formData;
  } else if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.body);
  }
  if (method !== "GET") {
    headers["Idempotency-Key"] = options.idempotencyKey ?? newKey();
  }
  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body,
    cache: "no-store",
    signal: AbortSignal.timeout(30000),
  });
  if (response.status === 204) {
    return undefined as T;
  }
  const text = await response.text();
  let parsed: unknown = null;
  try {
    parsed = text ? JSON.parse(text) : null;
  } catch {
    parsed = null;
  }
  if (!response.ok) {
    throw new ApiError(
      response.status,
      (parsed ?? {}) as Partial<ApiErrorBody>,
      `HTTP ${response.status}`,
    );
  }
  return parsed as T;
}

// ---------------------------------------------------------------------------
// Response types (mirrors frozen P2 API contract R2.3)
// ---------------------------------------------------------------------------

export interface Project {
  id: string;
  name: string;
  goal: string | null;
  description: string | null;
  tech_stack: string[];
  status: "active" | "archived";
  created_at: string;
  updated_at: string;
}

export interface Repository {
  id: string;
  name: string;
  path_normalized: string;
  availability_status: "available" | "unavailable";
  created_at: string;
  updated_at: string;
}

export interface DiscoverItem {
  path_relative: string;
  name: string;
  layout_status: string;
}

export interface DiscoverResult {
  items: DiscoverItem[];
  truncated: boolean;
  scan_complete: boolean;
  scan_error_count: number;
}

export interface RepositoryLink {
  id: string;
  created_at: string;
}

export interface LinkedRepository extends Repository {
  link: RepositoryLink;
}

export interface Snapshot {
  id: string;
  repository_id: string;
  commit_sha: string;
  tree_sha: string;
  parent_commit_shas: string[];
  author_name: string;
  author_email: string;
  author_timestamp: number;
  author_tz: string;
  committer_name: string;
  committer_email: string;
  committer_timestamp: number;
  committer_tz: string;
  commit_message: string;
  commit_message_raw_b64: string;
  commit_encoding: string | null;
  imported_at: string;
  snapshot_status: "available" | "unavailable" | "integrity_failed";
  integrity_status: "pending" | "verified" | "failed";
  last_verified_at: string | null;
  file_count: number;
  metadata_bytes: number;
  importer_version: string;
  created_at: string;
  updated_at: string;
}

export interface SnapshotFile {
  id: string;
  snapshot_id: string;
  path_display: string;
  path_raw_b64: string;
  mode: string;
  object_type: string;
  object_sha: string;
  size_bytes: number | null;
  is_symlink: boolean;
  is_submodule: boolean;
  content_inspection_status: string;
  created_at: string;
  updated_at: string;
}

export interface Evidence {
  id: string;
  project_id: string;
  repository_id: string | null;
  snapshot_id: string | null;
  commit_sha: string | null;
  source_type:
    | "git_metadata"
    | "user_uploaded"
    | "user_declared"
    | "agent_reported"
    | "system_verified";
  evidence_type: string;
  title: string;
  description: string | null;
  source_reference: string;
  locator_json: Record<string, unknown>;
  content_hash: string | null;
  verification_status: string;
  verification_json: Record<string, unknown> | null;
  created_by: string | null;
  created_at: string;
  updated_at: string;
}

export interface Audit {
  id: string;
  project_id: string;
  version_number: number;
  parent_audit_id: string | null;
  status: "draft" | "generating" | "review_required" | "confirmed" | "failed" | "superseded";
  provider_name: string;
  provider_version: string;
  template_version: string;
  input_manifest_json: Record<string, unknown>;
  input_fingerprint: string;
  output_json: AuditOutput | null;
  generated_at: string | null;
  confirmed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AuditClaimItem {
  claim_key: string;
  claim: string;
  evidence_ids: string[];
  verification_marker: string;
}

export interface AuditSection {
  items: AuditClaimItem[];
  missing_information: string[];
}

export interface AuditLinkItem {
  claim_key: string;
  evidence_id: string;
  link_role: "supports" | "contradicts" | "context";
}

export interface AuditLinksSection {
  items: AuditLinkItem[];
  missing_information: string[];
}

export interface AuditUnverifiedItem {
  claim_key: string;
  reason: string;
}

export interface AuditUnverifiedSection {
  items: AuditUnverifiedItem[];
  missing_information: string[];
}

export interface AuditOutput {
  project_overview?: AuditSection;
  goals?: AuditSection;
  architecture_summary?: AuditSection;
  implementation_summary?: AuditSection;
  engineering_decisions?: AuditSection;
  testing_summary?: AuditSection;
  issues_and_resolutions?: AuditSection;
  contribution_summary?: AuditSection;
  limitations?: AuditSection;
  risks?: AuditSection;
  evidence_links?: AuditLinksSection;
  unverified_claims?: AuditUnverifiedSection;
  [key: string]: unknown;
}

export interface Contribution {
  id: string;
  project_id: string;
  version_number: number;
  parent_contribution_id: string | null;
  responsibility_area: string;
  claimed_tasks: string[];
  claimed_design_decisions: string[];
  claimed_implementation: string[];
  claimed_testing: string[];
  claimed_reviews: string[];
  ai_assistance_level: string;
  self_assessed_proficiency: string | null;
  notes: string | null;
  related_evidence_ids: string[];
  created_at: string;
  updated_at: string;
}

export interface SnapshotGroup {
  repository_id: string;
  items: Array<Record<string, unknown>>;
  total_count: number;
}

export interface EvidencePartition {
  items: Evidence[];
  total_count: number;
  source_type_counts: Record<string, number>;
  pagination: { endpoint: string; limit: number; offset: number };
}

export interface AuditPartition {
  latest_confirmed: Audit | null;
  history: Array<{ id: string; version_number: number; status: string; created_at: string }>;
}

export interface ContributionPartition {
  latest: Contribution | null;
  history: Array<{
    id: string;
    version_number: number;
    responsibility_area: string;
    created_at: string;
  }>;
}

export interface DossierTruncation {
  snapshots: boolean;
  evidence: boolean;
  audit: boolean;
  contributions: boolean;
  repositories: boolean;
  policy: string;
}

export interface Dossier {
  project: Project;
  repositories: LinkedRepository[];
  snapshots: SnapshotGroup[];
  evidence: EvidencePartition;
  audit: AuditPartition;
  contributions: ContributionPartition;
  truncation: DossierTruncation;
}

export interface ListResponse<T> {
  items: T[];
  limit: number;
  offset: number;
}

// ---------------------------------------------------------------------------
// Endpoint helpers
// ---------------------------------------------------------------------------

export const api = {
  health: () => apiRequest<{ status: string }>("/api/v1/health"),
  healthDb: () => apiRequest<{ status: string; database: string }>("/api/v1/health/db"),

  listProjects: () => apiRequest<ListResponse<Project>>("/api/v1/projects?limit=200"),
  createProject: (body: { name: string; goal?: string; description?: string; tech_stack?: string[] }) =>
    apiRequest<Project>("/api/v1/projects", { method: "POST", body }),
  updateProject: (projectId: string, body: Record<string, unknown>) =>
    apiRequest<Project>(`/api/v1/projects/${projectId}`, { method: "PATCH", body }),

  listRepositories: () => apiRequest<ListResponse<Repository>>("/api/v1/repositories?limit=200"),
  registerRepository: (body: { path: string; name?: string }) =>
    apiRequest<Repository>("/api/v1/repositories", { method: "POST", body }),
  discoverRepositories: () =>
    apiRequest<DiscoverResult>("/api/v1/repositories/discover", { method: "POST", body: {} }),
  listProjectRepositories: (projectId: string) =>
    apiRequest<ListResponse<Repository>>(`/api/v1/projects/${projectId}/repositories?limit=200`),
  linkRepository: (projectId: string, repositoryId: string) =>
    apiRequest<unknown>(`/api/v1/projects/${projectId}/repositories`, {
      method: "POST",
      body: { repository_id: repositoryId },
    }),
  unlinkRepository: (projectId: string, repositoryId: string) =>
    apiRequest<void>(`/api/v1/projects/${projectId}/repositories/${repositoryId}`, {
      method: "DELETE",
    }),

  listSnapshots: (repositoryId: string) =>
    apiRequest<ListResponse<Snapshot>>(
      `/api/v1/repositories/${repositoryId}/snapshots?limit=200`,
    ),
  importSnapshot: (repositoryId: string, commitSha: string) =>
    apiRequest<Snapshot>(`/api/v1/repositories/${repositoryId}/snapshots`, {
      method: "POST",
      body: { commit_sha: commitSha },
    }),
  listSnapshotFiles: (snapshotId: string, limit = 200) =>
    apiRequest<ListResponse<SnapshotFile>>(
      `/api/v1/snapshots/${snapshotId}/files?limit=${limit}`,
    ),

  listEvidence: (projectId: string, filters: { source_type?: string; evidence_type?: string } = {}) => {
    const params = new URLSearchParams({ limit: "200" });
    if (filters.source_type) params.set("source_type", filters.source_type);
    if (filters.evidence_type) params.set("evidence_type", filters.evidence_type);
    return apiRequest<ListResponse<Evidence>>(
      `/api/v1/projects/${projectId}/evidence?${params.toString()}`,
    );
  },
  declareEvidence: (projectId: string, body: Record<string, unknown>) =>
    apiRequest<Evidence>(`/api/v1/projects/${projectId}/evidence`, {
      method: "POST",
      body,
    }),
  uploadEvidence: (projectId: string, formData: FormData) =>
    apiRequest<Evidence>(`/api/v1/projects/${projectId}/evidence/uploads`, {
      method: "POST",
      formData,
    }),

  listAudits: (projectId: string) =>
    apiRequest<ListResponse<Audit>>(`/api/v1/projects/${projectId}/audits?limit=200`),
  createAudit: (projectId: string, evidenceIds: string[], parentAuditId: string | null) =>
    apiRequest<Audit>(`/api/v1/projects/${projectId}/audits`, {
      method: "POST",
      body: { evidence_ids: evidenceIds, parent_audit_id: parentAuditId },
    }),
  confirmAudit: (auditId: string) =>
    apiRequest<Audit>(`/api/v1/audits/${auditId}/confirm`, {
      method: "POST",
      body: {},
    }),

  listContributions: (projectId: string) =>
    apiRequest<ListResponse<Contribution>>(
      `/api/v1/projects/${projectId}/contributions?limit=200`,
    ),
  createContribution: (projectId: string, body: Record<string, unknown>) =>
    apiRequest<Contribution>(`/api/v1/projects/${projectId}/contributions`, {
      method: "POST",
      body,
    }),

  getDossier: (projectId: string) =>
    apiRequest<Dossier>(`/api/v1/projects/${projectId}/dossier`),
};

export const SOURCE_TYPE_LABELS: Record<string, string> = {
  git_metadata: "Git 元数据",
  user_uploaded: "用户上传",
  user_declared: "用户声明",
  agent_reported: "Agent 报告",
  system_verified: "系统验证",
};

export const VERIFICATION_LABELS: Record<string, string> = {
  unverified: "未验证",
  source_checked: "来源已核对",
  system_verified: "系统验证",
  rejected: "已拒绝",
  stale: "已过期",
};

export const EVIDENCE_TYPE_LABELS: Record<string, string> = {
  design: "设计",
  implementation: "实现",
  test: "测试",
  issue: "问题",
  decision: "决策",
  review: "评审",
  contribution: "贡献",
  release: "发布",
  other: "其他",
};

export const AUDIT_STATUS_LABELS: Record<string, string> = {
  draft: "草稿",
  generating: "生成中",
  review_required: "待审阅（未确认）",
  confirmed: "已确认",
  failed: "生成失败",
  superseded: "已被替代",
};

export const SNAPSHOT_STATUS_LABELS: Record<string, string> = {
  available: "可用",
  unavailable: "不可用",
  integrity_failed: "完整性失败",
};

export const INTEGRITY_LABELS: Record<string, string> = {
  pending: "待验证",
  verified: "已验证",
  failed: "验证失败",
};

export const ROLE_LABELS: Record<string, string> = {
  supports: "支持",
  contradicts: "反证",
  context: "背景",
};

export function formatTime(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString("zh-CN", { hour12: false });
}

export function shortSha(value: string | null | undefined): string {
  if (!value) return "—";
  return value.length > 16 ? `${value.slice(0, 12)}…` : value;
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    return `[${error.code}] ${error.message}（HTTP ${error.status}）`;
  }
  return error instanceof Error ? error.message : String(error);
}
