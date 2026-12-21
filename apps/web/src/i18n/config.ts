export const LOCALE = "zh-CN" as const;

export const TOP_LEVEL_NAMESPACES = [
  "common",
  "app",
  "nav",
  "projects",
  "repositories",
  "snapshots",
  "evidence",
  "audits",
  "contributions",
  "dossier",
  "profile",
  "gap",
  "careerPack",
  "resume",
  "interview",
  "print",
  "job",
  "mapping",
  "errors",
  "enums",
  "units",
];

export const CJK_PATTERN = /[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]/u;
export const PLACEHOLDER_PATTERN = /\{([A-Za-z0-9_]+)\}/g;
export const SAFE_CODE_PATTERN = /^[a-z0-9][a-z0-9_.-]{0,39}$/;
export const SAFE_ERROR_CODE_PATTERN = /^[a-z][a-z0-9_]{0,63}$/;
export const SAFE_REQUEST_ID_PATTERN = /^[A-Za-z0-9_.:-]{1,128}$/;
export const DATE_PATTERN = /^(\d{4})-(\d{2})-(\d{2})$/;
export const INSTANT_PATTERN =
  /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})$/;

export const RAW_ENUM_FIELDS = new Set([
  "status",
  "source_type",
  "evidence_type",
  "verification_status",
  "snapshot_status",
  "integrity_status",
  "availability_status",
  "link_role",
  "ai_assistance_level",
  "item_kind",
  "recommendation_kind",
  "priority",
  "requirement_type",
  "importance",
  "mapping_status",
  "match_method",
  "confidence",
  "review_status",
  "resolution_status",
  "origin",
  "assessment_origin",
  "evidence_kind",
  "support_role",
  "evidence_channel",
  "p2_source_type",
  "referenced_fact_validity",
  "attribution_basis",
  "support_limit_reason",
  "level_source",
  "level_status",
  "date_order_status",
  "date_order_reason",
]);

export const APPROVED_EXPORTS = new Set([
  "t",
  "enumLabel",
  "enumOptions",
  "formatApiError",
  "formatCalendarDate",
  "formatDateRange",
  "formatInstant",
  "formatUnixSeconds",
  "formatBytes",
  "formatNumber",
  "hasMessage",
]);
