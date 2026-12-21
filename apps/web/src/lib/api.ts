// Typed API client for the P2 Engineering Practice Dossier workspace.
// Every stateful write carries a fresh Idempotency-Key (UUID); GETs never do.

export const API_BASE: string =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

export interface ApiErrorBody {
  code: string;
  message: string;
  request_id: string;
  details?: Record<string, unknown>;
}

export class ApiError extends Error {
  status: number;
  code: string;
  requestId: string;
  details: Record<string, unknown>;

  constructor(status: number, body: Partial<ApiErrorBody>) {
    super("ApiError");
    this.name = "ApiError";
    this.status = status;
    this.code = body.code ?? `http_${status}`;
    this.requestId = body.request_id ?? "";
    this.details =
      body.details && typeof body.details === "object" ? body.details : {};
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
    throw new ApiError(response.status, (parsed ?? {}) as Partial<ApiErrorBody>);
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

export function shortSha(value: string | null | undefined): string {
  if (!value) return "—";
  return value.length > 16 ? `${value.slice(0, 12)}…` : value;
}

// ---------------------------------------------------------------------------
// P3 (M1 profile / M2 skills & mapping / M3 gap analysis) API
// ---------------------------------------------------------------------------

export interface P3List<T> {
  items: T[];
  limit: number;
  offset: number;
}

export interface CareerProfileSummary {
  id: string;
  title: string;
  status: "active" | "archived";
  created_at: string;
  updated_at: string;
}

export interface ProfileRevisionSummary {
  id: string;
  profile_id: string;
  version: number;
  parent_revision_id: string | null;
  status: "draft" | "confirmed" | "superseded";
  headline: string | null;
  created_at: string;
  updated_at: string;
  confirmed_at: string | null;
  counts?: Record<string, number>;
}

export interface ProfileSkillDisplay {
  id: string;
  skill_key: string;
  name: string;
  category: string;
  status: string;
  taxonomy_version?: string;
}

export interface ProfileSkillAssessment {
  id: string;
  assessment_origin: string;
  assessed_theory_level: number | null;
  assessed_practice_level: number | null;
  summary: string | null;
  created_at: string;
}

export interface ProfileSkillEvidence {
  id: string;
  evidence_kind: string;
  support_role: string;
  education_record_id: string | null;
  work_experience_record_id: string | null;
  engineering_evidence_id: string | null;
  project_contribution_id: string | null;
  source_reference: string | null;
  note: string | null;
}

export interface ProfileRevisionSkillRow {
  id: string;
  skill_id: string;
  self_assessed_theory_level: number | null;
  self_assessed_practice_level: number | null;
  declaration_note: string | null;
  assessments: ProfileSkillAssessment[];
  evidence: ProfileSkillEvidence[];
  skill_display: ProfileSkillDisplay | null;
}

export interface ProfileRevisionEducationRow {
  id: string;
  institution: string;
  degree: string | null;
  field_of_study: string | null;
  start_date: string | null;
  start_date_precision: string | null;
  end_date: string | null;
  end_date_precision: string | null;
  is_current: boolean;
  description: string | null;
  highlights_json: string[] | null;
  sort_order: number;
}

export interface ProfileRevisionWorkRow {
  id: string;
  organization: string;
  role_title: string;
  employment_type: string | null;
  start_date: string | null;
  start_date_precision: string | null;
  end_date: string | null;
  end_date_precision: string | null;
  is_current: boolean;
  description: string | null;
  highlights_json: string[] | null;
  sort_order: number;
}

export interface ProfileRevisionGoalRow {
  id: string;
  title: string;
  target_role: string | null;
  target_industry: string | null;
  description: string | null;
  target_date: string | null;
  target_date_precision: string | null;
  target_job_id: string | null;
  sort_order: number;
}

export interface ProfileRevisionDetail extends ProfileRevisionSummary {
  summary: string | null;
  change_summary: string | null;
  content_fingerprint: string;
  education_records: ProfileRevisionEducationRow[];
  work_experience_records: ProfileRevisionWorkRow[];
  career_goals: ProfileRevisionGoalRow[];
  profile_skills: ProfileRevisionSkillRow[];
}

export interface SkillSummary {
  id: string;
  skill_key: string;
  name: string;
  description: string | null;
  category: string;
  aliases: string[];
  origin: "seed" | "user_created";
  status: "active" | "deprecated";
  taxonomy_version?: string;
  created_at?: string;
  updated_at?: string;
}

export interface MappingCandidate {
  skill_id: string;
  skill_key: string;
  name: string;
  matched_field: string;
  matched_value: string;
  matched_values?: string[];
}

export interface MappingRow {
  id: string;
  requirement_id: string;
  requirement_name: string;
  skill_id: string | null;
  skill_key: string | null;
  mapping_status: string;
  match_method: string;
  confidence: string;
  review_status: string;
  candidates?: MappingCandidate[];
  match_basis?: Record<string, unknown>;
  review_note?: string | null;
  reviewed_at?: string | null;
}

export interface MappingSummary {
  matched_count?: number;
  unresolved_count?: number;
  rejected_count?: number;
  ambiguous_count?: number;
  unmapped_count?: number;
  unresolved_requirement_ids?: string[];
  row_counts?: Record<string, number>;
  needs_review_requirement_count?: number;
}

export interface MappingSet {
  id: string;
  analysis_id: string;
  version: number;
  status: "draft" | "active" | "superseded";
  summary?: MappingSummary & Record<string, unknown>;
  created_at: string;
  updated_at: string;
  confirmed_at: string | null;
  rows?: MappingRow[];
}

export interface GapLevelCandidate {
  source: string;
  level: number | null;
}

export interface GapLevelDimension {
  known_level: number | null;
  level_source: string | null;
  required_level: number;
  status: string;
  candidates: GapLevelCandidate[];
}

export interface GapLevelEvaluation {
  theory?: GapLevelDimension;
  practice?: GapLevelDimension;
}

export interface GapEvidenceItem {
  career_skill_evidence_id: string;
  evidence_kind: string;
  evidence_channel?: string;
  support_role: string;
  counts_as_capability_support: boolean;
  support_limit_reason: string | null;
  referenced_fact_validity?: string;
  user_attribution_qualified?: boolean;
  fact_valid_for_support?: boolean;
}

export interface GapEvidenceSummary {
  supporting_count: number;
  total_evidence_count: number;
  sufficient: boolean;
  support_limit_reason_counts?: Record<string, number>;
  evidence_items?: GapEvidenceItem[];
}

export interface GapItemDetail {
  reason_code?: string;
  mapping_resolution_status?: string;
  thresholds?: { theory?: number; practice?: number } | null;
  rule_applicability?: string;
  profile_skill_id?: string | null;
  rule_trace?: string[];
}

export interface GapItem {
  id: string;
  requirement_id: string;
  target_skill_id: string | null;
  item_kind: string;
  requirement_type: string;
  importance: string;
  required_theory_level: number | null;
  required_practice_level: number | null;
  profile_skill_id: string | null;
  mapping_resolution_status: string | null;
  level_evaluation?: GapLevelEvaluation | null;
  evidence_summary?: GapEvidenceSummary | null;
  detail?: GapItemDetail | null;
  rule_version: string;
}

export interface GapRecommendation {
  id: string;
  item_id: string;
  requirement_id: string;
  target_skill_id: string | null;
  recommendation_kind: string;
  reason_code: string;
  priority: string;
  rule_version: string;
}

export interface GapSummary {
  schema_version?: string;
  requirement_count: number;
  matched_requirement_count?: number;
  unresolved_requirement_count?: number;
  rejected_only_count?: number;
  ambiguous_count?: number;
  unmapped_count?: number;
  item_counts?: Record<string, number>;
  item_total?: number;
  recommendation_counts?: Record<string, number>;
  recommendation_total?: number;
  requirements_with_gap_item_count?: number;
  [key: string]: unknown;
}

export interface GapFreshness {
  matches_current_inputs: boolean;
  changed_inputs: string[];
}

export interface GapAnalysisSummary {
  id: string;
  career_profile_revision_id: string;
  jd_analysis_id: string;
  mapping_set_id: string;
  job_revision_id?: string | null;
  version: number;
  status: "draft" | "confirmed" | "superseded";
  rule_version: string;
  requirement_count: number;
  summary: GapSummary;
  created_at: string;
  updated_at: string;
  confirmed_at: string | null;
}

// GET /api/v1/gap-analyses/{id} returns the frozen envelope shape:
// { analysis, summary, items, recommendations, limit, offset, freshness? }.
export interface GapAnalysisDetailResponse {
  analysis: GapAnalysisSummary;
  summary: GapSummary;
  items: GapItem[];
  recommendations: GapRecommendation[];
  limit: number;
  offset: number;
  freshness?: GapFreshness;
}

export interface GapSnapshotRequirement {
  id: string;
  capability_key?: string;
  name: string;
  category?: string;
  requirement_type?: string;
  importance?: string;
  technologies?: string[];
  evidence?: Array<{ source_quote?: string }>;
}

export interface GapSnapshotSkill {
  id: string;
  skill_key?: string;
  name: string;
  category?: string;
}

export interface GapSnapshotResponse {
  input_snapshot_json?: {
    jd?: { requirements?: GapSnapshotRequirement[] };
    mapping?: {
      mapping_set_id?: string;
      catalog_skills_consumed?: GapSnapshotSkill[];
    };
  };
}

export interface GapItemsResponse {
  items: Array<Record<string, unknown>>;
  limit: number;
  offset: number;
  total?: number;
}

export interface GapRecommendationsResponse {
  items: Array<Record<string, unknown>>;
  limit: number;
  offset: number;
  total?: number;
}

export const p3Api = {
  listProfiles: () =>
    apiRequest<P3List<CareerProfileSummary>>("/api/v1/career-profiles?limit=200"),
  createProfile: (body: { title: string }) =>
    apiRequest<CareerProfileSummary>("/api/v1/career-profiles", { method: "POST", body }),
  getProfile: (profileId: string) =>
    apiRequest<Record<string, unknown>>(`/api/v1/career-profiles/${profileId}`),
  updateProfile: (profileId: string, body: Record<string, unknown>) =>
    apiRequest<CareerProfileSummary>(`/api/v1/career-profiles/${profileId}`, {
      method: "PATCH",
      body,
    }),
  listRevisions: (profileId: string) =>
    apiRequest<P3List<ProfileRevisionSummary>>(
      `/api/v1/career-profiles/${profileId}/revisions?limit=200`,
    ),
  createRevision: (profileId: string, body: Record<string, unknown>) =>
    apiRequest<ProfileRevisionDetail>(`/api/v1/career-profiles/${profileId}/revisions`, {
      method: "POST",
      body,
    }),
  getRevision: (revisionId: string) =>
    apiRequest<ProfileRevisionDetail>(`/api/v1/career-profile-revisions/${revisionId}`),
  confirmRevision: (revisionId: string) =>
    apiRequest<ProfileRevisionDetail>(`/api/v1/career-profile-revisions/${revisionId}/confirm`, {
      method: "POST",
      body: {},
    }),

  listSkills: (filters: { query?: string; status?: string; category?: string } = {}) => {
    const params = new URLSearchParams({ limit: "200" });
    if (filters.query) params.set("q", filters.query);
    if (filters.status) params.set("status", filters.status);
    if (filters.category) params.set("category", filters.category);
    return apiRequest<P3List<SkillSummary>>(`/api/v1/skills?${params.toString()}`);
  },
  createSkill: (body: Record<string, unknown>) =>
    apiRequest<SkillSummary>("/api/v1/skills", { method: "POST", body }),
  updateSkill: (skillId: string, body: Record<string, unknown>) =>
    apiRequest<SkillSummary>(`/api/v1/skills/${skillId}`, { method: "PATCH", body }),
  deprecateSkill: (skillId: string) =>
    apiRequest<SkillSummary>(`/api/v1/skills/${skillId}/deprecate`, {
      method: "POST",
      body: {},
    }),
  restoreSkill: (skillId: string) =>
    apiRequest<SkillSummary>(`/api/v1/skills/${skillId}/restore`, { method: "POST", body: {} }),

  listMappingSets: (analysisId: string) =>
    apiRequest<P3List<MappingSet>>(`/api/v1/jd-analyses/${analysisId}/skill-mappings?limit=200`),
  generateMapping: (analysisId: string, body: Record<string, unknown> = {}) =>
    apiRequest<MappingSet>(`/api/v1/jd-analyses/${analysisId}/skill-mappings`, {
      method: "POST",
      body,
    }),
  getMappingSet: (setId: string) =>
    apiRequest<MappingSet>(`/api/v1/skill-mapping-sets/${setId}`),
  reviewMappingRow: (setId: string, rowId: string, body: Record<string, unknown>) =>
    apiRequest<MappingSet & { rows?: MappingRow[] }>(
      `/api/v1/skill-mapping-sets/${setId}/rows/${rowId}/review`,
      { method: "POST", body },
    ),
  confirmMappingSet: (setId: string) =>
    apiRequest<MappingSet>(`/api/v1/skill-mapping-sets/${setId}/confirm`, {
      method: "POST",
      body: {},
    }),

  listGapAnalyses: (filters: { revisionId?: string; jdAnalysisId?: string; status?: string } = {}) => {
    const params = new URLSearchParams({ limit: "200" });
    if (filters.revisionId) params.set("career_profile_revision_id", filters.revisionId);
    if (filters.jdAnalysisId) params.set("jd_analysis_id", filters.jdAnalysisId);
    if (filters.status) params.set("status", filters.status);
    return apiRequest<P3List<GapAnalysisSummary>>(`/api/v1/gap-analyses?${params.toString()}`);
  },
  generateGapAnalysis: (body: { career_profile_revision_id: string; jd_analysis_id: string }) =>
    apiRequest<GapAnalysisSummary>("/api/v1/gap-analyses", { method: "POST", body }),
  getGapAnalysis: (gapId: string, includeFreshness = true) =>
    apiRequest<GapAnalysisDetailResponse>(
      `/api/v1/gap-analyses/${gapId}?include_freshness=${includeFreshness ? "true" : "false"}&limit=200`,
    ),
  confirmGapAnalysis: (gapId: string) =>
    apiRequest<GapAnalysisSummary>(`/api/v1/gap-analyses/${gapId}/confirm`, {
      method: "POST",
      body: {},
    }),
  listGapItems: (gapId: string, filters: { itemKind?: string; includeRejectedHistory?: boolean } = {}) => {
    const params = new URLSearchParams({ limit: "200" });
    if (filters.itemKind) params.set("item_kind", filters.itemKind);
    if (filters.includeRejectedHistory) params.set("include_rejected_history", "true");
    return apiRequest<GapItemsResponse>(`/api/v1/gap-analyses/${gapId}/items?${params.toString()}`);
  },
  listGapRecommendations: (gapId: string, filters: { kind?: string; priority?: string } = {}) => {
    const params = new URLSearchParams({ limit: "200" });
    if (filters.kind) params.set("recommendation_kind", filters.kind);
    if (filters.priority) params.set("priority", filters.priority);
    return apiRequest<GapRecommendationsResponse>(
      `/api/v1/gap-analyses/${gapId}/recommendations?${params.toString()}`,
    );
  },
  getGapSnapshot: (gapId: string) =>
    apiRequest<GapSnapshotResponse>(`/api/v1/gap-analyses/${gapId}/snapshot`),
};

// ---------------------------------------------------------------------------
// MVP Career Pack API (ADR-MVP-002, migration 0010)
// ---------------------------------------------------------------------------

export interface CareerPackProvenanceEntry {
  ref_type: string;
  ref_id: string;
  label: string;
  detail?: string | null;
}

export interface CareerPackEvidenceSummary {
  supporting_count: number;
  total_evidence_count: number;
  sufficient: boolean;
}

export interface CareerPackBlock {
  block_id: string;
  section: string;
  kind: string;
  origin_kind: string;
  title: string;
  generated_content: string;
  content: string;
  provenance: CareerPackProvenanceEntry[];
  evidence_summary: CareerPackEvidenceSummary | null;
  edited: boolean;
  edited_at: string | null;
}

export interface CareerPackSection {
  code: string;
  title: string;
  blocks: CareerPackBlock[];
}

export interface CareerPackSummaryCounts {
  section_count: number;
  block_count: number;
  edited_block_count: number;
  block_kind_counts: Record<string, number>;
  item_kind_counts: Record<string, number>;
}

export interface CareerPackFreshness {
  matches_current_inputs: boolean;
  changed_inputs: string[];
}

export interface CareerPackSummary {
  id: string;
  gap_analysis_id: string;
  career_profile_revision_id: string;
  job_revision_id: string;
  jd_analysis_id: string;
  mapping_set_id: string;
  version: number;
  status: "draft" | "confirmed" | "superseded";
  template_version: string;
  rule_version: string;
  input_fingerprint: string;
  summary: CareerPackSummaryCounts;
  created_at: string;
  updated_at: string;
  confirmed_at: string | null;
}

export interface CareerPackDetail extends CareerPackSummary {
  sections: CareerPackSection[];
  freshness?: CareerPackFreshness;
}

export interface CareerPackBlockEdit {
  block_id: string;
  content: string;
}

export interface CareerPackExportResult {
  filename: string;
  markdown: string;
}

export async function exportCareerPackMarkdown(
  packId: string,
  options: { sourceMode?: "external" | "internal"; includeEvidenceNotes?: boolean } = {},
): Promise<CareerPackExportResult> {
  const params = new URLSearchParams({
    format: "markdown",
    source_mode: options.sourceMode ?? "external",
    include_evidence_notes: options.includeEvidenceNotes ? "true" : "false",
  });
  const response = await fetch(`${API_BASE}/api/v1/career-packs/${packId}/export?${params.toString()}`, {
    cache: "no-store",
    signal: AbortSignal.timeout(30000),
  });
  if (!response.ok) {
    const text = await response.text();
    let parsed: unknown = null;
    try {
      parsed = text ? JSON.parse(text) : null;
    } catch {
      parsed = null;
    }
    throw new ApiError(response.status, (parsed ?? {}) as Partial<ApiErrorBody>);
  }
  const markdown = await response.text();
  const disposition = response.headers.get("content-disposition") ?? "";
  const match = /filename="([^"]+)"/.exec(disposition);
  return { filename: match ? match[1] : `career-pack-${packId.slice(0, 8)}.md`, markdown };
}

export const careerPackApi = {
  listCareerPacks: (
    filters: { gapAnalysisId?: string; status?: "draft" | "confirmed" | "superseded" } = {},
  ) => {
    const params = new URLSearchParams({ limit: "200" });
    if (filters.gapAnalysisId) params.set("gap_analysis_id", filters.gapAnalysisId);
    if (filters.status) params.set("status", filters.status);
    return apiRequest<P3List<CareerPackSummary>>(`/api/v1/career-packs?${params.toString()}`);
  },
  generateCareerPack: (gapAnalysisId: string, idempotencyKey?: string) =>
    apiRequest<CareerPackDetail>("/api/v1/career-packs", {
      method: "POST",
      body: { gap_analysis_id: gapAnalysisId },
      idempotencyKey,
    }),
  getCareerPack: (packId: string, includeFreshness = true) =>
    apiRequest<CareerPackDetail>(
      `/api/v1/career-packs/${packId}?include_freshness=${includeFreshness ? "true" : "false"}`,
    ),
  updateCareerPack: (
    packId: string,
    body: { expected_updated_at: string; edits: CareerPackBlockEdit[] },
  ) =>
    apiRequest<CareerPackDetail>(`/api/v1/career-packs/${packId}`, {
      method: "PATCH",
      body,
    }),
  confirmCareerPack: (packId: string) =>
    apiRequest<CareerPackDetail>(`/api/v1/career-packs/${packId}/confirm`, {
      method: "POST",
      body: {},
    }),
  exportCareerPackMarkdown,
};

// ---------------------------------------------------------------------------
// P3 MVP JD core API (ADR-MVP-001)
// ---------------------------------------------------------------------------

export interface JobRevisionSummary {
  id: string;
  job_id: string;
  version: number;
  content_hash: string;
  metadata: { title?: string | null; company?: string | null; source_url?: string | null };
  created_at: string;
}

export interface JobSummary {
  id: string;
  title: string;
  company: string | null;
  source_url: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  latest_revision: JobRevisionSummary | null;
}

export interface JobRevisionDetail extends JobRevisionSummary {
  job_title: string | null;
  raw_jd: string;
  reused?: boolean;
}

export interface JdRequirementEvidence {
  id: string;
  segment_id: string;
  source_quote: string;
  start_offset: number;
  end_offset: number;
}

export interface JdRequirement {
  id: string;
  capability_key: string;
  name: string;
  category: string;
  description: string | null;
  technologies: string[];
  requirement_type: string;
  requirement_type_source: string;
  importance: string;
  source_type: string;
  reasoning_summary: string | null;
  sort_order: number;
  evidence: JdRequirementEvidence[];
}

export interface JdAnalysisSummary {
  id: string;
  job_revision_id: string;
  job_id: string | null;
  revision_version: number | null;
  version: number;
  status: string;
  origin: string;
  schema_version: string;
  taxonomy_version: string;
  requirement_count: number;
  created_at: string;
  updated_at: string;
  confirmed_at: string | null;
}

export interface JdAnalysisDetail extends JdAnalysisSummary {
  summary: Record<string, unknown> | null;
  unknowns: unknown[] | null;
  provenance: Record<string, unknown> | null;
  requirements: JdRequirement[];
}

export interface RequirementEvidenceInput {
  segment_id?: string;
  source_quote: string;
  start_offset?: number;
  end_offset?: number;
}

export interface RequirementInput {
  name: string;
  capability_key?: string;
  category?: string;
  description?: string;
  technologies?: string[];
  requirement_type?: string;
  requirement_type_source?: string;
  importance?: string;
  source_type?: string;
  reasoning_summary?: string;
  evidence?: RequirementEvidenceInput[];
}

export interface JdAnalysisCreateInput {
  requirements: RequirementInput[];
  unknowns?: string[];
}

export const jdApi = {
  listJobs: () => apiRequest<P3List<JobSummary>>("/api/v1/jobs?limit=200"),
  createJob: (body: {
    title: string;
    company?: string;
    source_url?: string;
    raw_jd?: string;
  }) => apiRequest<JobSummary>("/api/v1/jobs", { method: "POST", body }),
  getJob: (jobId: string) => apiRequest<JobSummary>(`/api/v1/jobs/${jobId}`),
  listRevisions: (jobId: string) =>
    apiRequest<P3List<JobRevisionSummary>>(`/api/v1/jobs/${jobId}/revisions?limit=200`),
  createRevision: (
    jobId: string,
    body: {
      raw_jd: string;
      metadata?: { title?: string; company?: string; source_url?: string };
    },
  ) =>
    apiRequest<JobRevisionDetail>(`/api/v1/jobs/${jobId}/revisions`, { method: "POST", body }),
  getRevision: (revisionId: string) =>
    apiRequest<JobRevisionDetail>(`/api/v1/job-revisions/${revisionId}`),
  listAnalyses: (revisionId: string) =>
    apiRequest<P3List<JdAnalysisSummary>>(
      `/api/v1/job-revisions/${revisionId}/analyses?limit=200`,
    ),
  createAnalysis: (revisionId: string, body: JdAnalysisCreateInput) =>
    apiRequest<JdAnalysisDetail>(`/api/v1/job-revisions/${revisionId}/analyses`, {
      method: "POST",
      body,
    }),
  getAnalysis: (analysisId: string) =>
    apiRequest<JdAnalysisDetail>(`/api/v1/jd-analyses/${analysisId}`),
  confirmAnalysis: (analysisId: string) =>
    apiRequest<JdAnalysisDetail>(`/api/v1/jd-analyses/${analysisId}/confirm`, {
      method: "POST",
      body: {},
    }),
};
