// AUTO-GENERATED from zh-CN.json by scripts/gen-i18n-types.mjs. Do not edit by hand.
// TypeScript widens JSON module values to string, so t() placeholder checking needs literal types.
export type Catalog = {
  "common": {
    "loading": "加载中…";
    "retry": "重试";
    "unknownDate": "未填写";
    "invalidDate": "日期无效";
    "invalidTime": "时间无效";
    "present": "至今";
    "unknownValue": "未知状态";
    "unknownValueWithCode": "未知状态（{code}）";
    "dateRange": "{start} 至 {end}";
    "dateRangeOpen": "{start} 至今";
    "dateRangeEndUnknown": "{start} 至 结束日期未填写";
    "dateRangeStartUnknown": "开始日期未填写 至 {end}";
    "dateRangeStartUnknownOpen": "开始日期未填写 至今";
    "dateRangeBothUnknown": "开始日期未填写 至 结束日期未填写";
    "apiBase": "API：{base}";
    "idLabel": "ID {id}";
    "techStack": "技术栈：{list}";
    "yes": "是";
    "no": "否";
    "notLinked": "未关联";
    "none": "无";
    "numberRange": "{start}-{end}";
    "requestIdLabel": "请求编号：{requestId}";
    "dash": "—";
    "listSeparator": "；";
    "pathSeparator": " / ";
    "refresh": "刷新";
    "view": "查看";
    "confirm": "确认";
    "submit": "提交";
    "submitting": "提交中…";
    "techDetailsLabel": "原始技术信息（未翻译）";
    "versionTag": "v{n}";
    "versionWithLabel": "v{version} · {label}";
  };
  "app": {
    "title": "AI Career Workbench";
    "description": "面向目标岗位的 AI 求职竞争力构建工作台";
    "brandSub": "工程实践档案工作区";
    "navAria": "工作区导航";
    "chooseProject": "当前项目";
    "chooseProjectPlaceholder": "（未选择项目）";
    "archivedSuffix": "（已归档）";
    "active": "进行中";
    "archivedReadonly": "已归档（只读）";
    "refresh": "刷新项目";
    "refreshing": "刷新中…";
    "apiLabel": "API";
    "dbLabel": "数据库";
    "healthChecking": "检查中…";
    "healthOk": "正常";
    "healthError": "异常";
    "selectProjectFirst": "请先在“项目”页创建或选择一个项目，再使用{tab}功能。";
    "tabProjects": "项目";
    "tabRepositories": "代码仓库";
    "tabSnapshots": "仓库快照";
    "tabEvidence": "工程证据";
    "tabAudits": "审计";
    "tabContributions": "贡献声明";
    "tabDossier": "工程档案";
    "tabProfile": "职业画像";
    "tabSkills": "技能目录";
    "tabMapping": "技能映射";
    "tabGap": "差距分析";
    "healthLine": "{label}：{status}";
    "tabJob": "岗位 JD";
  };
  "nav": {
    "projects": "项目";
    "repositories": "代码仓库";
    "snapshots": "仓库快照";
    "evidence": "工程证据";
    "audits": "审计";
    "contributions": "贡献声明";
    "dossier": "工程档案";
    "profile": "职业画像";
    "skills": "技能目录";
    "mapping": "技能映射";
    "gap": "差距分析";
    "job": "岗位 JD";
    "careerPack": "求职材料";
    "resume": "定向简历";
  };
  "units": {
    "byte": "B";
    "kib": "KiB";
    "mib": "MiB";
  };
  "errors": {
    "unknown": "操作失败，请稍后重试。";
    "unknownWithCode": "操作失败（错误码：{code}）。请稍后重试。";
    "httpStatus": "请求失败（HTTP {status}），请稍后重试。";
    "network": "无法连接服务，请检查服务是否已启动后重试。";
    "codes": {
      "validation_error": "提交内容未通过校验，请检查输入后重试。";
      "idempotency_key_invalid": "幂等键格式无效，请检查后重试。";
      "idempotency_conflict": "该请求与已处理的请求冲突，请使用新的幂等键重试。";
      "version_conflict": "数据已被其他操作更新，请刷新后重试。";
      "invalid_state_transition": "当前状态不允许执行此操作。";
      "database_unavailable": "数据库暂时不可用，请稍后重试。";
      "internal_error": "操作失败，请稍后重试。";
      "career_profile_not_found": "职业画像不存在或不可访问。";
      "profile_archived": "职业画像已归档，不能执行此操作。";
      "profile_revision_not_found": "画像修订不存在或不可访问。";
      "profile_revision_superseded": "画像修订已被替代，不能用于新的差距分析。";
      "parent_revision_invalid": "父版本无效，请选择同一画像下较早的已确认版本。";
      "cross_revision_reference": "修订内引用不一致，请检查后重试。";
      "skill_evidence_mismatch": "技能证据与所选评价不匹配，请检查后重试。";
      "duplicate_skill_declaration": "同一技能在画像修订中重复声明。";
      "date_year_out_of_range": "日期年份必须在 1000 至 9999 之间。";
      "date_order_invalid": "结束日期早于开始日期。";
      "skill_not_found": "技能不存在或不可访问。";
      "skill_deprecated": "该技能已废弃，不能用于新的声明或映射。";
      "evidence_not_found": "工程证据不存在或不可访问。";
      "contribution_not_found": "贡献声明不存在或不可访问。";
      "seed_skill_immutable": "受控种子技能不可通过公开接口修改。";
      "catalog_conflict": "技能与现有目录条目冲突，请选择已有技能或修改名称与别名。";
      "catalog_seed_conflict": "技能与受控种子技能冲突，请选择已有技能。";
      "skill_mapping_set_not_found": "技能映射版本不存在或不可访问。";
      "mapping_row_not_found": "技能映射行不存在或不可访问。";
      "analysis_not_found": "岗位分析不存在或不可访问。";
      "analysis_not_confirmed": "岗位分析尚未确认，无法生成技能映射。";
      "analysis_superseded": "岗位分析已被替代，无法用于生成技能映射或差距分析。";
      "catalog_snapshot_stale": "技能目录已变化，请重新生成技能映射。";
      "catalog_integrity_anomaly": "技能目录存在完整性异常，请先修复目录后重新生成技能映射。";
      "mapping_review_incomplete": "技能映射仍有待审核项，无法确认。";
      "mapping_integrity_error": "技能映射数据完整性校验失败，请重新生成。";
      "gap_analysis_not_found": "能力差距分析不存在或不可访问。";
      "analysis_input_not_confirmed": "画像修订或岗位分析尚未确认，无法确认差距分析。";
      "analysis_input_stale": "输入内容已变化，请重新生成差距分析。";
      "mapping_not_ready": "该岗位分析暂无生效的技能映射，请先生成并确认映射。";
      "mapping_catalog_stale": "技能目录已变化，当前映射快照不再适用，请重新生成并确认映射。";
      "analysis_integrity_error": "能力差距分析数据完整性校验失败，请重新生成。";
      "job_not_found": "岗位不存在或不可访问。";
      "revision_not_found": "岗位修订不存在或不可访问。";
      "run_not_found": "分析任务不存在或不可访问。";
      "analysis_in_progress": "该岗位修订已有进行中的分析任务。";
      "invalid_evidence": "引用证据与原文不一致或无法定位。";
      "input_budget_exceeded": "输入内容超出分析预算。";
      "provider_unavailable": "模型服务暂时不可用，请稍后重试。";
      "project_not_found": "项目不存在或不可访问。";
      "repository_not_found": "代码仓库不存在或不可访问。";
      "association_not_found": "项目与代码仓库的关联不存在。";
      "project_archived": "项目已归档，不能执行此操作。";
      "workspace_root_unavailable": "工作区根目录不可用。";
      "path_validation_failed": "本地路径未通过校验。";
      "invalid_patch": "提交的修改内容无效，请检查后重试。";
      "idempotency_key_required": "请求缺少幂等键，请重试。";
      "snapshot_not_found": "仓库快照不存在或不可访问。";
      "audit_not_found": "工程审计不存在或不可访问。";
      "repository_unavailable": "代码仓库当前不可用。";
      "audit_not_confirmable": "当前审计状态不允许确认。";
      "audit_already_confirmed": "工程审计已确认。";
      "commit_invalid": "提交对象无效。";
      "object_corrupt": "仓库对象数据损坏。";
      "commit_not_found": "提交对象不存在。";
      "gitdir_outside_workspace": "Git 目录位于允许的工作区之外。";
      "boundary_unverifiable": "无法确认仓库边界。";
      "repository_not_git": "该目录不是 Git 仓库。";
      "output_limit_exceeded": "Git 输出超出允许上限。";
      "object_limit_exceeded": "仓库对象数量超出允许上限。";
      "stderr_limit_exceeded": "Git 错误输出超出允许上限。";
      "git_timeout": "Git 操作超时。";
      "git_unavailable": "Git 服务暂时不可用。";
      "invalid_verification_status": "证据验证状态无效。";
      "verification_record_required": "该证据需要完整的验证记录。";
      "cross_project_reference": "引用不属于当前项目。";
      "upload_too_large": "上传文件超出大小限制。";
      "upload_storage_full": "上传存储空间不足。";
      "duplicate_evidence_reference": "证据引用重复。";
      "rejected_binary": "不允许上传二进制文件。";
      "rejected_sensitive": "文件包含不允许上传的敏感信息。";
      "upload_commit_uncertain": "上传提交结果尚未确认，请稍后重试。";
      "upload_integrity_failed": "上传文件完整性校验失败。";
      "upload_storage_unavailable": "上传存储暂时不可用。";
      "object_store_outside_workspace": "对象存储位置超出允许的工作区。";
      "config_include_outside_workspace": "Git 配置引用位于允许的工作区之外。";
      "object_sha_invalid": "对象校验值无效。";
      "object_type_invalid": "对象类型无效。";
      "metadata_too_long": "元数据内容超出长度限制。";
      "evidence_source_forbidden": "当前接口不允许使用该证据来源。";
      "job_revision_not_found": "未找到指定的岗位修订，请刷新后重试。";
      "duplicate_capability_key": "岗位要求的能力键重复，请修改要求后重试。";
      "invalid_capability_key": "岗位要求的能力键格式无效，请修改要求后重试。";
      "required_needs_valid_evidence": "必需/优先类要求必须附带可在 JD 原文中逐字找到的证据引用。";
      "required_needs_explicit_type_source": "必需/优先类要求的类型来源必须为“原文明确”。";
      "inferred_missing_reasoning_summary": "能力识别来源为“推断”的要求必须填写推断摘要。";
      "inferred_type_source_requires_unspecified": "类型来源为“推断”时，要求类型只能为“未指定”。";
      "gap_analysis_not_confirmed": "差距分析尚未确认，无法生成求职材料。";
      "gap_analysis_superseded": "差距分析已被更新的确认版本替代。";
      "gap_analysis_stale": "差距分析输入已变化，请重新生成并确认。";
      "career_pack_not_found": "求职材料不存在或不在当前用户范围。";
      "career_pack_not_confirmed": "求职材料草稿尚未确认，确认后才能导出。";
      "career_pack_superseded": "该求职材料版本已被新的确认版本替代。";
      "career_pack_stale": "求职材料输入已变化，请重新生成并确认。";
      "career_pack_integrity_error": "求职材料完整性校验失败，无法读取。";
      "resume_not_found": "未找到该简历。";
      "resume_not_confirmed": "简历尚未确认，不能导出或打印。";
      "resume_superseded": "该简历版本已被替代，不能导出或打印。";
      "resume_stale": "简历输入已变化，请重新生成并确认新版本。";
      "resume_integrity_error": "简历数据完整性校验失败。";
      "practice_not_found": "未找到该面试练习记录。";
      "practice_already_exists": "该题目已有练习记录。";
      "practice_integrity_error": "面试练习记录完整性校验失败。";
    };
    "timeout": "请求超时，请检查网络或服务状态后重试。";
    "unexpected": "发生意外错误，请稍后重试。";
  };
  "enums": {
    "projectStatus": readonly ({
        "value": "active";
        "label": "进行中";
      } | {
        "value": "archived";
        "label": "已归档";
      })[];
    "availabilityStatus": readonly ({
        "value": "available";
        "label": "可用";
      } | {
        "value": "unavailable";
        "label": "不可用";
      })[];
    "snapshotStatus": readonly ({
        "value": "available";
        "label": "可用";
      } | {
        "value": "unavailable";
        "label": "不可用";
      } | {
        "value": "integrity_failed";
        "label": "完整性失败";
      })[];
    "integrityStatus": readonly ({
        "value": "pending";
        "label": "待验证";
      } | {
        "value": "verified";
        "label": "已验证";
      } | {
        "value": "failed";
        "label": "验证失败";
      })[];
    "contentInspectionStatus": readonly ({
        "value": "not_inspected";
        "label": "未检查";
      } | {
        "value": "inspected";
        "label": "已检查";
      } | {
        "value": "too_large";
        "label": "文件过大";
      } | {
        "value": "rejected_binary";
        "label": "二进制文件已拒绝";
      } | {
        "value": "rejected_sensitive";
        "label": "敏感信息已拒绝";
      } | {
        "value": "rejected_encoding";
        "label": "编码不受支持";
      })[];
    "evidenceSourceType": readonly ({
        "value": "git_metadata";
        "label": "Git 元数据";
      } | {
        "value": "user_uploaded";
        "label": "用户上传";
      } | {
        "value": "user_declared";
        "label": "用户声明";
      } | {
        "value": "agent_reported";
        "label": "Agent 报告";
      } | {
        "value": "system_verified";
        "label": "系统验证";
      })[];
    "evidenceType": readonly ({
        "value": "design";
        "label": "设计";
      } | {
        "value": "implementation";
        "label": "实现";
      } | {
        "value": "test";
        "label": "测试";
      } | {
        "value": "issue";
        "label": "问题";
      } | {
        "value": "decision";
        "label": "决策";
      } | {
        "value": "review";
        "label": "评审";
      } | {
        "value": "contribution";
        "label": "贡献";
      } | {
        "value": "release";
        "label": "发布";
      } | {
        "value": "other";
        "label": "其他";
      })[];
    "verificationStatus": readonly ({
        "value": "unverified";
        "label": "未验证";
      } | {
        "value": "source_checked";
        "label": "来源已核对";
      } | {
        "value": "system_verified";
        "label": "系统验证";
      } | {
        "value": "rejected";
        "label": "已拒绝";
      } | {
        "value": "stale";
        "label": "已过期";
      })[];
    "auditStatus": readonly ({
        "value": "draft";
        "label": "草稿";
      } | {
        "value": "generating";
        "label": "生成中";
      } | {
        "value": "review_required";
        "label": "待审阅（未确认）";
      } | {
        "value": "confirmed";
        "label": "已确认";
      } | {
        "value": "failed";
        "label": "生成失败";
      } | {
        "value": "superseded";
        "label": "已被替代";
      })[];
    "auditLinkRole": readonly ({
        "value": "supports";
        "label": "支持";
      } | {
        "value": "contradicts";
        "label": "反证";
      } | {
        "value": "context";
        "label": "背景";
      })[];
    "aiAssistanceLevel": readonly ({
        "value": "none";
        "label": "无";
      } | {
        "value": "limited";
        "label": "有限";
      } | {
        "value": "substantial";
        "label": "较多";
      } | {
        "value": "dominant";
        "label": "主导";
      })[];
    "careerProfileStatus": readonly ({
        "value": "active";
        "label": "使用中";
      } | {
        "value": "archived";
        "label": "已归档";
      })[];
    "profileRevisionStatus": readonly ({
        "value": "draft";
        "label": "草稿";
      } | {
        "value": "confirmed";
        "label": "已确认";
      } | {
        "value": "superseded";
        "label": "已被替代";
      })[];
    "skillOrigin": readonly ({
        "value": "seed";
        "label": "受控种子";
      } | {
        "value": "user_created";
        "label": "用户自建";
      })[];
    "skillStatus": readonly ({
        "value": "active";
        "label": "可用";
      } | {
        "value": "deprecated";
        "label": "已废弃";
      })[];
    "assessmentOrigin": readonly ({
        "value": "self_declared";
        "label": "用户自评";
      } | {
        "value": "rule_based";
        "label": "规则评价";
      } | {
        "value": "manual_review";
        "label": "人工复核";
      })[];
    "supportRole": readonly ({
        "value": "primary";
        "label": "主要支撑";
      } | {
        "value": "supporting";
        "label": "辅助支撑";
      } | {
        "value": "context";
        "label": "仅背景";
      })[];
    "evidenceChannel": readonly ({
        "value": "user_declaration";
        "label": "用户自述";
      } | {
        "value": "user_provided_material";
        "label": "用户提供材料";
      } | {
        "value": "user_project_contribution";
        "label": "用户项目贡献";
      } | {
        "value": "engineering_record";
        "label": "工程记录";
      })[];
    "p2SourceType": readonly ({
        "value": "git_metadata";
        "label": "仓库元数据";
      } | {
        "value": "user_uploaded";
        "label": "用户上传";
      } | {
        "value": "user_declared";
        "label": "用户声明";
      } | {
        "value": "agent_reported";
        "label": "Agent 报告";
      } | {
        "value": "system_verified";
        "label": "系统验证";
      })[];
    "referencedFactValidity": readonly ({
        "value": "valid";
        "label": "有效";
      } | {
        "value": "unverified";
        "label": "未验证";
      } | {
        "value": "rejected";
        "label": "已拒绝";
      } | {
        "value": "stale";
        "label": "已过期";
      } | {
        "value": "not_applicable";
        "label": "不适用";
      } | {
        "value": "unknown";
        "label": "未知";
      })[];
    "attributionBasis": readonly ({
        "value": "self_declaration";
        "label": "用户自述";
      } | {
        "value": "profile_record";
        "label": "画像经历记录";
      } | {
        "value": "external_material";
        "label": "外部材料";
      } | {
        "value": "project_contribution_declaration";
        "label": "用户贡献声明";
      } | {
        "value": "user_uploaded";
        "label": "用户上传";
      } | {
        "value": "user_declared";
        "label": "用户声明";
      } | {
        "value": "git_metadata_repository_fact_only";
        "label": "仅仓库事实";
      } | {
        "value": "system_verified_fact_only";
        "label": "仅工程事实验证";
      } | {
        "value": "agent_reported_not_user_attribution";
        "label": "Agent 报告不证明用户归属";
      } | {
        "value": "unknown_source_not_attributed";
        "label": "来源未知无法归属";
      })[];
    "supportLimitReason": readonly ({
        "value": "context_only";
        "label": "仅背景";
      } | {
        "value": "agent_reported_not_user_attribution";
        "label": "Agent 报告不证明用户归属";
      } | {
        "value": "git_metadata_no_user_attribution";
        "label": "仓库事实不证明用户归属";
      } | {
        "value": "system_verified_fact_only";
        "label": "仅证明工程事实";
      } | {
        "value": "unknown_source_not_attributed";
        "label": "来源未知无法归属";
      } | {
        "value": "evidence_rejected";
        "label": "证据已拒绝";
      } | {
        "value": "evidence_stale";
        "label": "证据已过期";
      } | {
        "value": "unknown_fact_validity";
        "label": "事实验证状态未知";
      })[];
    "dateOrderStatus": readonly ({
        "value": "definite_valid";
        "label": "顺序确定";
      } | {
        "value": "indeterminate";
        "label": "精度不足无法确定";
      } | {
        "value": "open_ended";
        "label": "至今";
      } | {
        "value": "not_comparable";
        "label": "无法比较";
      })[];
    "dateOrderReason": readonly ({
        "value": "missing_start";
        "label": "开始日期未填写";
      } | {
        "value": "end_unknown";
        "label": "结束日期未填写";
      } | {
        "value": "current_no_end";
        "label": "至今";
      } | {
        "value": "precision_overlap";
        "label": "精度重叠";
      })[];
    "mappingSetStatus": readonly ({
        "value": "draft";
        "label": "草稿";
      } | {
        "value": "active";
        "label": "生效中";
      } | {
        "value": "superseded";
        "label": "已被替代";
      })[];
    "mappingStatus": readonly ({
        "value": "mapped";
        "label": "已映射";
      } | {
        "value": "unmapped";
        "label": "未映射";
      } | {
        "value": "ambiguous";
        "label": "待审核候选";
      })[];
    "mappingMatchMethod": readonly ({
        "value": "exact_key";
        "label": "键精确匹配";
      } | {
        "value": "exact_name";
        "label": "名称精确匹配";
      } | {
        "value": "exact_alias";
        "label": "别名精确匹配";
      } | {
        "value": "normalized_name";
        "label": "规范化名称匹配";
      } | {
        "value": "normalized_alias";
        "label": "规范化别名匹配";
      } | {
        "value": "technology_candidate";
        "label": "技术标签候选";
      } | {
        "value": "manual_selection";
        "label": "人工选择";
      } | {
        "value": "none";
        "label": "无";
      })[];
    "mappingConfidence": readonly ({
        "value": "high";
        "label": "高";
      } | {
        "value": "medium";
        "label": "中";
      } | {
        "value": "low";
        "label": "低";
      })[];
    "mappingReviewStatus": readonly ({
        "value": "not_required";
        "label": "无需审核";
      } | {
        "value": "needs_review";
        "label": "待审核";
      } | {
        "value": "approved";
        "label": "已通过";
      } | {
        "value": "rejected";
        "label": "已驳回";
      })[];
    "mappingResolutionStatus": readonly ({
        "value": "matched";
        "label": "已匹配";
      } | {
        "value": "rejected_only";
        "label": "仅驳回记录";
      } | {
        "value": "ambiguous";
        "label": "候选未决";
      } | {
        "value": "unmapped";
        "label": "未映射";
      })[];
    "gapAnalysisStatus": readonly ({
        "value": "draft";
        "label": "草稿";
      } | {
        "value": "confirmed";
        "label": "已确认";
      } | {
        "value": "superseded";
        "label": "已被替代";
      })[];
    "gapItemKind": readonly ({
        "value": "no_gap";
        "label": "无明显差距";
      } | {
        "value": "skill_gap";
        "label": "技能差距";
      } | {
        "value": "evidence_gap";
        "label": "证据差距";
      } | {
        "value": "info_unknown";
        "label": "信息未知";
      } | {
        "value": "requirement_unresolved";
        "label": "岗位要求未映射";
      })[];
    "recommendationKind": readonly ({
        "value": "develop_skill_and_evidence";
        "label": "提升技能并补充证据";
      } | {
        "value": "provide_supporting_evidence";
        "label": "补充支撑证据";
      } | {
        "value": "declare_or_assess_skill";
        "label": "补充技能声明或评价";
      } | {
        "value": "complete_skill_mapping";
        "label": "补充岗位要求映射";
      })[];
    "gapPriority": readonly ({
        "value": "high";
        "label": "高";
      } | {
        "value": "medium";
        "label": "中";
      } | {
        "value": "low";
        "label": "低";
      })[];
    "levelStatus": readonly ({
        "value": "met";
        "label": "达到";
      } | {
        "value": "below";
        "label": "低于";
      } | {
        "value": "unknown";
        "label": "未知";
      })[];
    "requirementType": readonly ({
        "value": "required";
        "label": "必需";
      } | {
        "value": "preferred";
        "label": "优先";
      } | {
        "value": "unspecified";
        "label": "未指定";
      })[];
    "requirementImportance": readonly ({
        "value": "critical";
        "label": "关键";
      } | {
        "value": "high";
        "label": "高";
      } | {
        "value": "medium";
        "label": "中";
      } | {
        "value": "low";
        "label": "低";
      } | {
        "value": "unknown";
        "label": "未知";
      })[];
    "levelSource": readonly ({
        "value": "manual_review";
        "label": "人工复核";
      } | {
        "value": "rule_based";
        "label": "规则评价";
      } | {
        "value": "self_declared";
        "label": "用户自评";
      } | {
        "value": "self_assessed";
        "label": "自我评估";
      })[];
    "evidenceKind": readonly ({
        "value": "engineering_evidence";
        "label": "工程证据";
      } | {
        "value": "project_contribution";
        "label": "项目贡献";
      } | {
        "value": "self_declaration";
        "label": "自我声明";
      } | {
        "value": "education_record";
        "label": "教育经历";
      } | {
        "value": "work_experience_record";
        "label": "工作经历";
      } | {
        "value": "external_material";
        "label": "外部材料";
      })[];
    "profileReferenceKind": readonly ({
        "value": "immutable_revision";
        "label": "不可变修订";
      })[];
    "gapRuleApplicability": readonly ({
        "value": "hard";
        "label": "硬性";
      } | {
        "value": "soft";
        "label": "优先";
      } | {
        "value": "informational";
        "label": "参考";
      })[];
    "repositoryLayoutStatus": readonly ({
        "value": "ok";
        "label": "布局正常";
      } | {
        "value": "repository_not_git";
        "label": "非 Git 仓库";
      } | {
        "value": "gitdir_outside_workspace";
        "label": "Git 目录超出工作区";
      } | {
        "value": "object_store_outside_workspace";
        "label": "对象库超出工作区";
      } | {
        "value": "config_include_outside_workspace";
        "label": "Git 配置引用超出工作区";
      } | {
        "value": "boundary_unverifiable";
        "label": "边界无法核验";
      } | {
        "value": "git_unavailable";
        "label": "Git 不可用";
      })[];
    "repositoryAvailabilityStatus": readonly ({
        "value": "available";
        "label": "可用";
      } | {
        "value": "unavailable";
        "label": "不可用";
      })[];
    "proficiencyLevel": readonly ({
        "value": "novice";
        "label": "初学";
      } | {
        "value": "advanced_beginner";
        "label": "进阶新手";
      } | {
        "value": "competent";
        "label": "胜任";
      } | {
        "value": "proficient";
        "label": "熟练";
      } | {
        "value": "expert";
        "label": "专家";
      })[];
    "verificationMarker": readonly ({
        "value": "evidence_linked";
        "label": "已关联证据";
      } | {
        "value": "user_declared";
        "label": "用户声明";
      } | {
        "value": "needs_review";
        "label": "待审阅";
      } | {
        "value": "unverified";
        "label": "未验证";
      })[];
    "skillCategory": readonly ({
        "value": "programming";
        "label": "编程语言";
      } | {
        "value": "llm_application";
        "label": "大模型应用";
      } | {
        "value": "agent_engineering";
        "label": "Agent 工程";
      } | {
        "value": "retrieval";
        "label": "检索增强";
      } | {
        "value": "backend";
        "label": "后端开发";
      } | {
        "value": "data_engineering";
        "label": "数据工程";
      } | {
        "value": "infrastructure";
        "label": "基础设施";
      } | {
        "value": "quality_assurance";
        "label": "质量保障";
      } | {
        "value": "observability";
        "label": "可观测性";
      } | {
        "value": "system_design";
        "label": "系统设计";
      } | {
        "value": "professional";
        "label": "职业素养";
      } | {
        "value": "other";
        "label": "其他";
      })[];
    "jobStatus": readonly ({
        "value": "active";
        "label": "招聘中";
      } | {
        "value": "archived";
        "label": "已归档";
      })[];
    "jdAnalysisStatus": readonly ({
        "value": "draft";
        "label": "草稿";
      } | {
        "value": "confirmed";
        "label": "已确认";
      } | {
        "value": "superseded";
        "label": "已被替代";
      })[];
    "jdAnalysisOrigin": readonly ({
        "value": "manual";
        "label": "人工整理";
      } | {
        "value": "llm";
        "label": "模型生成";
      })[];
    "requirementTypeSource": readonly ({
        "value": "explicit";
        "label": "原文明确";
      } | {
        "value": "inferred";
        "label": "推断";
      })[];
    "violationCode": readonly ({
        "value": "inferred_missing_reasoning_summary";
        "label": "推断类要求缺少推断摘要";
      } | {
        "value": "required_needs_explicit_type_source";
        "label": "必需/优先类要求必须为原文明确";
      } | {
        "value": "required_needs_valid_evidence";
        "label": "必需/优先类要求缺少合法原文证据";
      } | {
        "value": "inferred_type_source_requires_unspecified";
        "label": "推断类型来源要求类型为未指定";
      } | {
        "value": "invalid_evidence";
        "label": "证据引用无法在原文中逐字定位";
      } | {
        "value": "duplicate_capability_key";
        "label": "能力键重复";
      } | {
        "value": "invalid_capability_key";
        "label": "能力键无效";
      })[];
    "gapKindUser": readonly ({
        "value": "no_gap";
        "label": "满足当前要求（非系统验证）";
      } | {
        "value": "skill_gap";
        "label": "技能等级不足";
      } | {
        "value": "evidence_gap";
        "label": "证据不足";
      } | {
        "value": "info_unknown";
        "label": "能力信息待补充";
      } | {
        "value": "requirement_unresolved";
        "label": "岗位要求尚未映射";
      })[];
    "gapKindAction": readonly ({
        "value": "no_gap";
        "label": "无需新增行动（按既有规则）";
      } | {
        "value": "skill_gap";
        "label": "提升对应能力并补充证据";
      } | {
        "value": "evidence_gap";
        "label": "补充相关、可归属的支持材料";
      } | {
        "value": "info_unknown";
        "label": "声明或评估理论或实践水平";
      } | {
        "value": "requirement_unresolved";
        "label": "返回映射审核，不是技能缺失";
      })[];
    "freshnessInput": readonly ({
        "value": "profile_revision_status";
        "label": "画像修订状态";
      } | {
        "value": "jd_analysis_status";
        "label": "岗位分析状态";
      } | {
        "value": "mapping_version";
        "label": "映射集版本";
      } | {
        "value": "catalog_snapshot_hash";
        "label": "技能目录快照";
      } | {
        "value": "p2_reference_states";
        "label": "证据引用状态";
      } | {
        "value": "jd_analysis_content_digest";
        "label": "岗位分析内容摘要";
      } | {
        "value": "rule_version";
        "label": "差距规则版本";
      } | {
        "value": "gap_consumer_version";
        "label": "消费版本";
      } | {
        "value": "gap_analysis_status";
        "label": "差距分析状态";
      } | {
        "value": "gap_content_digest";
        "label": "差距分析内容摘要";
      } | {
        "value": "catalog_snapshot";
        "label": "技能目录快照";
      } | {
        "value": "template_version";
        "label": "材料模板版本";
      } | {
        "value": "pack_rule_version";
        "label": "材料规则版本";
      } | {
        "value": "career_pack_status";
        "label": "求职材料状态";
      } | {
        "value": "career_pack_fingerprint";
        "label": "求职材料输入指纹";
      } | {
        "value": "career_pack_content_digest";
        "label": "求职材料内容摘要";
      } | {
        "value": "career_pack_freshness";
        "label": "求职材料新鲜度";
      } | {
        "value": "resume_rule_version";
        "label": "简历规则版本";
      })[];
    "careerPackStatus": readonly ({
        "value": "draft";
        "label": "草稿";
      } | {
        "value": "confirmed";
        "label": "已确认";
      } | {
        "value": "superseded";
        "label": "已被替代";
      })[];
    "careerPackBlockKind": readonly ({
        "value": "existing_claim";
        "label": "已有声明/引用";
      } | {
        "value": "suggestion";
        "label": "建议";
      } | {
        "value": "pending";
        "label": "待补充";
      } | {
        "value": "generic_example";
        "label": "通用示例（非你的经历）";
      } | {
        "value": "user_edited";
        "label": "用户编辑（未经验证）";
      })[];
    "resumeStatus": readonly ({
        "value": "draft";
        "label": "草稿";
      } | {
        "value": "confirmed";
        "label": "已确认";
      } | {
        "value": "superseded";
        "label": "已被替代";
      })[];
    "practiceStatus": readonly ({
        "value": "practiced";
        "label": "已练习";
      } | {
        "value": "needs_improvement";
        "label": "待完善";
      })[];
  };
  "projects": {
    "createTitle": "新建项目";
    "createDescription": "每个项目是一个工程实践档案容器；归档后只读，可显式重新激活。";
    "nameLabel": "项目名称 (必填)";
    "namePlaceholder": "例如：求职竞争力工作台";
    "nameRequired": "项目名称不能为空";
    "goalLabel": "目标";
    "goalPlaceholder": "一句话目标";
    "descriptionLabel": "描述";
    "descriptionPlaceholder": "可选描述";
    "techStackLabel": "技术栈";
    "techStackHint": "逗号分隔，例如 TypeScript, FastAPI, PostgreSQL";
    "techStackPlaceholder": "TypeScript, FastAPI";
    "submit": "创建项目";
    "submitting": "提交中…";
    "listTitle": "项目列表 ({count})";
    "listDescription": "选择项目后，在顶部导航进入代码仓库、仓库快照、工程证据、审计、贡献声明与工程档案。";
    "empty": "还没有项目。请先在左侧创建第一个项目。";
    "active": "进行中";
    "archived": "已归档";
    "archivedOption": "已归档";
    "selected": "当前项目";
    "select": "选择";
    "archive": "归档";
    "reactivate": "重新激活";
    "created": "创建 {time}";
    "updated": "更新 {time}";
    "id": "ID {id}";
  };
  "repositories": {
    "discoverTitle": "发现与登记本地仓库";
    "discoverDescription": "发现为只读扫描固定工作区根目录；登记是显式动作，绝不执行仓库代码。";
    "processing": "处理中…";
    "scanWorkspace": "扫描工作区";
    "pathLabel": "仓库路径（固定工作区根目录内，绝对路径或相对路径）";
    "pathPlaceholder": "demo";
    "nameLabel": "显示名称（可选，缺省为目录名）";
    "namePlaceholder": "可选";
    "register": "登记仓库";
    "registerAction": "登记";
    "registered": "已登记仓库：{name}";
    "candidates": "候选 {count} 个";
    "truncated": "截断：{value}";
    "scanComplete": "扫描完整：{value}";
    "scanErrors": "遍历错误：{count}";
    "noCandidates": "工作区内未发现 Git 仓库候选。";
    "relativePath": "相对路径";
    "name": "名称";
    "layoutStatus": "布局状态";
    "actions": "操作";
    "linkedTitle": "当前项目关联仓库 ({count})";
    "linkedDescription": "一个仓库可被多个项目共享；解除关联只删除关联行，不删除仓库、快照或证据历史。";
    "chooseRepo": "选择要关联的仓库";
    "chooseRepoPlaceholder": "选择已登记仓库…";
    "linkButton": "关联到当前项目";
    "linkRequired": "请选择要关联的已登记仓库";
    "linked": "已关联仓库到当前项目";
    "unlinked": "已解除关联（仓库与历史快照、证据不会被删除）";
    "emptyLinked": "尚未关联任何仓库。请先从上方关联或登记。";
    "available": "本地可用";
    "unavailable": "不可用";
    "unlink": "解除关联";
    "allTitle": "全部已登记仓库 ({count})";
    "emptyAll": "暂无已登记仓库。";
    "normalizedPath": "规范化路径";
    "availability": "可用状态";
    "optionLabel": "{name} · {sha}";
  };
  "snapshots": {
    "title": "仓库快照";
    "importPanelTitle": "导入 Commit 元数据快照";
    "importPanelDescription": "只读读取 Commit/Tree/File 元数据并落库；不读取或持久化 Blob 内容，绝不执行仓库代码。";
    "selectRepoAria": "选择仓库";
    "selectRepoPlaceholder": "选择已关联仓库…";
    "commitShaLabel": "完整 Commit SHA";
    "commitShaPlaceholder": "40 或 64 位小写十六进制";
    "importing": "导入中…";
    "importButton": "导入快照";
    "emptyRepos": "当前项目尚未关联仓库。请先在“代码仓库”页登记并关联仓库。";
    "repoRequired": "请先选择已关联的仓库";
    "commitShaRequired": "请输入完整 Commit SHA（40 或 64 位小写十六进制）";
    "imported": "已导入 Commit {sha}（状态：{status}）";
    "historyTitle": "快照历史 ({count})";
    "historyDescription": "同一 (仓库, Commit SHA) 重复导入复用既有记录，只更新验证事实，不覆盖原始元数据。";
    "empty": "还没有快照。请先导入一个完整 Commit SHA。";
    "colCommitSha": "Commit SHA";
    "colStatus": "状态";
    "colIntegrity": "完整性";
    "colFileCount": "条目数";
    "colMetadataSize": "元数据大小";
    "colImportedAt": "导入时间";
    "colCreatedAt": "创建时间";
    "colActions": "操作";
    "detailTitle": "快照详情 · {sha}";
    "detailDescription": "元数据快照：记录 Commit 身份、Tree 条目与大小/哈希；不持久化 Blob 内容。";
    "treeSha": "Tree SHA";
    "parentCommits": "父 Commit";
    "rootCommit": "（根提交）";
    "personLine": "{name} <{email}> · {timestamp} ({tz})";
    "authorLabel": "作者";
    "committerLabel": "提交者";
    "importerVersion": "导入器版本";
    "lastVerifiedAt": "最后验证时间";
    "encoding": "编码";
    "commitMessageLabel": "Commit Message";
    "filesTitle": "文件元数据（{count} 条，按原始路径字节序）";
    "filesHint": "仅元数据；不展示 Blob 内容，大文件内容不读取";
    "colPath": "路径";
    "colMode": "模式";
    "colObjectType": "对象类型";
    "colObjectSha": "对象 SHA";
    "colSize": "大小";
    "colFlags": "标志";
    "colInspectionStatus": "内容检查状态";
    "flagSymlink": "符号链接（symlink）";
    "flagSubmodule": "子模块（submodule）";
  };
  "evidence": {
    "title": "工程证据";
    "note": "来源可信度分区不合并：Git 元数据 / 系统验证 / Agent 报告 / 用户声明 / 用户上传分别展示，各自保留 verification_status；公开入口只创建 user_declared 与 user_uploaded。";
    "declareTitle": "登记用户声明证据";
    "declareDescription": "调用项目证据创建接口：服务端固定 source_type=user_declared、verification_status=unverified。";
    "evidenceTypeLabel": "证据类型";
    "titleLabel": "标题 (1..300)";
    "descriptionLabel": "描述（可选）";
    "sourceRefLabel": "定位引用 source_reference";
    "sourceRefPlaceholder": "docs/design.md 或 issue #123";
    "repoLabel": "关联仓库（可选，必须已关联本项目）";
    "repoNone": "不关联仓库";
    "locatorLabel": "locator_json（JSON 对象，可选）";
    "locatorHint": "服务端保留键（storage_id/display_filename/size_bytes/content_hash/agent_* 等）不可出现";
    "declareButton": "登记声明证据";
    "uploadTitle": "上传真实材料";
    "uploadDescription": "multipart 上传：≤10 MiB；服务端计算 SHA-256 并存入受控上传目录，仅返回元数据，不展示文件内容。";
    "fileLabel": "文件（必填，单文件 ≤10 MiB）";
    "uploadTitleLabel": "标题 (1..300)";
    "uploadDescriptionLabel": "描述（可选）";
    "uploadLocatorLabel": "locator_json（可选 JSON 对象字符串）";
    "uploading": "上传中…";
    "uploadButton": "上传并登记证据";
    "listTitle": "证据列表 ({count})";
    "listDescription": "只读展示；Evidence 禁止物理删除，历史保留。";
    "filterSourceAria": "按来源过滤";
    "allSources": "全部来源";
    "filterTypeAria": "按类型过滤";
    "allTypes": "全部类型";
    "empty": "暂无符合条件的证据。";
    "sourceRefValue": "来源引用：{value}";
    "createdBy": "created_by：{value}";
    "created": "创建：{time}";
    "optionWithCode": "{label} ({value})";
    "noLocator": "（空）";
    "locatorFile": "文件：";
    "locatorStorageId": "存储标识：";
    "locatorContentSha": "内容 SHA-256：";
    "locatorSummary": "locator_json（{count} 键，仅元数据）";
    "errorTitleAndRefRequired": "标题与 source_reference 不能为空";
    "errorLocatorObject": "locator_json 必须是 JSON 对象";
    "errorFileRequired": "请选择要上传的文件";
    "errorUploadTitleRequired": "上传证据标题不能为空";
    "declaredNotice": "已创建用户声明证据（source_type=user_declared, verification_status=unverified）";
    "uploadedNotice": "已上传并入库（服务端存储，source_type=user_uploaded, unverified）";
    "locatorFileSize": "（{size}）";
  };
  "audits": {
    "title": "审计";
    "createTitle": "生成 Fixture/Rule 审计版本";
    "createDescription": "确定性、离线、无真实 LLM；生成异常会持久化 failed 版本并返回 201。Provider: Fixture/Rule。";
    "selectEvidenceLabel": "选择纳入输入清单的 Evidence（{count} 已选）";
    "noEvidence": "当前项目还没有证据；可先创建空证据清单的审计。";
    "parentLabel": "父审计版本（可选，用于新版本）";
    "parentNone": "无（新起点）";
    "parentOption": "v{version} · {status}";
    "generating": "生成中…";
    "createButton": "生成审计版本";
    "historyTitle": "审计版本历史 ({count})";
    "historyDescription": "未确认（review_required）版本明确标记为未确认；只有 confirmed 版本才作为工程档案中最新确认档案。";
    "empty": "还没有审计版本。";
    "colVersion": "版本";
    "colStatus": "状态";
    "colProvider": "Provider";
    "colFingerprint": "指纹";
    "colCreatedAt": "创建时间";
    "colConfirmedAt": "确认时间";
    "colActions": "操作";
    "detailTitle": "审计详情 · v{version}";
    "detailDescription": "Provider：Fixture/Rule（{name} / {version} / {template}）";
    "unconfirmedNotice": "未确认：当前状态为 {status}，仅用于审阅，不是最终确认档案。";
    "confirmedNotice": "用户已确认（confirmed）。确认语义 = 用户接受档案内容，≠ 系统独立证明全部陈述为真实。";
    "providerName": "Fixture/Rule";
    "fingerprintLabel": "input_fingerprint：";
    "generatedAtLabel": "generated_at：{time}";
    "confirmedAtLabel": "confirmed_at：{time}";
    "createdNotice": "已创建 v{version}（待审阅；未确认前不是最终档案）";
    "generatedFailedNotice": "Fixture 生成异常：已持久化 failed 版本（可追溯），未产生输出";
    "confirmedNoticeToast": "已确认 v{version}：output_json 未被修改；确认表示接受内容，不等于系统证明全部陈述为真";
    "noOutput": "该审计版本没有输出内容（status={status}）。";
    "noClaimItems": "（无结论项）";
    "linkEvidenceLabel": "关联证据：{value}";
    "missingInfoLabel": "缺失信息：{value}";
    "linksSummary": "evidence_links（{count} 条链接）";
    "unverifiedTitle": "未验证/待审阅结论（{count}）";
    "colClaimKey": "claim_key";
    "colEvidenceId": "evidence_id";
    "colLinkRole": "link_role";
    "sectionProjectOverview": "项目概览";
    "sectionGoals": "目标";
    "sectionArchitectureSummary": "架构摘要";
    "sectionImplementationSummary": "实现摘要";
    "sectionEngineeringDecisions": "工程决策";
    "sectionTestingSummary": "测试摘要";
    "sectionIssuesAndResolutions": "问题与解决";
    "sectionContributionSummary": "贡献摘要";
    "sectionLimitations": "局限";
    "sectionRisks": "风险";
    "claimReason": "{key}：{reason}";
    "evidenceOption": "[{type}] {title}";
  };
  "contributions": {
    "title": "贡献声明";
    "note": "贡献声明一律为 user_declared 语义；不根据 Git Author、Commit 数量或行数自动计算贡献百分比。";
    "createTitle": "新建贡献声明版本";
    "createDescription": "每次提交创建新版本（Project 内版本号 max+1），保留历史；关联证据必须全部属于本项目。";
    "areaLabel": "责任领域 (1..200)";
    "areaPlaceholder": "例如：后端 API 与数据模型";
    "areaRequired": "责任领域不能为空";
    "aiLabel": "AI 辅助程度";
    "proficiencyLabel": "自评熟练度（可选）";
    "undeclaredOption": "（未声明）";
    "parentLabel": "父声明版本（可选）";
    "parentNone": "无（v1 起点）";
    "tasksLabel": "声明任务（每行一条）";
    "decisionsLabel": "设计决策（每行一条）";
    "implementationLabel": "实现工作（每行一条）";
    "testingLabel": "测试工作（每行一条）";
    "reviewsLabel": "评审工作（每行一条）";
    "notesLabel": "备注（可选）";
    "relatedLabel": "关联证据（≤200，禁止重复；{count} 已选）";
    "noEvidence": "当前项目暂无证据可关联。";
    "createButton": "创建贡献声明";
    "historyTitle": "贡献声明历史 ({count})";
    "empty": "还没有贡献声明。";
    "userDeclared": "用户声明";
    "aiAssistanceBadge": "AI 辅助：{value}";
    "proficiencyBadge": "熟练度：{value}";
    "claimId": "声明 ID {id}";
    "parentVersionLabel": "父版本：{value}";
    "created": "创建：{time}";
    "tasks": "任务";
    "designDecisions": "设计决策";
    "implementation": "实现";
    "testing": "测试";
    "reviews": "评审";
    "relatedEvidence": "关联证据：{value}";
    "createdNotice": "已创建贡献声明 v{version}（user_declared 语义；不计算贡献百分比、不产生 system_verified 标记）";
  };
  "dossier": {
    "title": "工程档案";
    "loading": "正在加载工程档案…";
    "note": "可信度分区展示且不合并：Git 元数据 / 系统验证 / Agent 报告 / 用户声明 / 用户上传；Fixture 输出 (fixture_output) 与用户确认 (user_confirmation) 分开展示。未确认审计不会显示为最终确认档案。";
    "truncationSummary": "响应已按确定性策略 {policy} 截断（{parts}）。截断分区不代表数据为空；各分区截断状态在下方分别标示，total_count 与来源计数仍为真实全量值。";
    "projectPanelTitle": "工程实践档案";
    "projectPanelDescription": "项目：{name} · 状态：{status}";
    "projectId": "项目 ID";
    "goal": "目标";
    "description": "描述";
    "techStack": "技术栈";
    "createdAt": "创建时间";
    "updatedAt": "更新时间";
    "repositoriesTitle": "关联仓库 ({count})";
    "repositoriesTitleTruncated": "关联仓库 ({count}，已截断)";
    "repositoriesDescription": "链接信息与仓库元数据；解除关联不破坏共享历史。";
    "repositoriesDescriptionTruncated": "关联仓库列表已按确定性排序截断显示（聚合硬上限或体积预算）；解除关联不破坏共享历史。";
    "repositoriesTruncatedNotice": "关联仓库列表已截断：仅展示排序后的前 {count} 条，不代表未关联其他仓库（truncation.repositories=true）。";
    "repositoriesEmptyTruncated": "关联仓库列表已被截断移除（truncation.repositories=true）。";
    "repositoriesEmpty": "尚未关联仓库。";
    "colRepo": "仓库";
    "colNormalizedPath": "规范化路径";
    "colAvailability": "可用状态";
    "colLinkedAt": "关联时间";
    "snapshotsTitle": "快照摘要（每仓库最新 20 条）";
    "snapshotsDescription": "显示 Commit SHA 与 Snapshot 时间；仅元数据，不读取 Blob 内容。";
    "snapshotsTruncatedNotice": "快照摘要已按 P1 规则截断（truncation.snapshots=true）；各仓库 total_count 仍为真实全量值。";
    "snapshotsEmpty": "暂无快照。";
    "totalCount": "total_count：{count}";
    "pageShown": "本页显示：{count}";
    "pageShownOfTotal": "本页显示：{shown} / {total}";
    "groupSnapshotsTruncated": "（该仓库快照摘要已被截断；total_count 为真实值）";
    "groupNoSnapshots": "（该仓库暂无快照）";
    "colCommitSha": "Commit SHA";
    "colStatus": "状态";
    "colIntegrity": "完整性";
    "colEntries": "条目";
    "colMetadataSize": "元数据大小";
    "colImportedAt": "导入时间";
    "colSnapshotCreatedAt": "Snapshot 创建时间";
    "evidenceTitle": "证据分区（total_count {count}）";
    "evidenceDescription": "最新 200 条 + 按来源计数 + 分页引用；不同来源/验证状态不合并。";
    "evidenceTruncatedNotice": "证据列表已按 P4 规则截断（truncation.evidence=true）；total_count 与来源计数仍为真实全量值。";
    "paginationRef": "分页引用：{endpoint} · limit={limit} · offset={offset}";
    "evidenceEmpty": "暂无证据。";
    "sourceRef": "来源引用：{value}";
    "created": "创建：{time}";
    "createdBy": "created_by：{value}";
    "contentHash": "content_hash：";
    "auditTitle": "审计分区（最新 confirmed + 历史摘要）";
    "auditDescription": "fixture_output（Fixture/Rule 确定性输出）与 user_confirmation（用户确认状态）分开呈现。";
    "latestConfirmedTitle": "最新确认档案 v{version}";
    "confirmed": "已确认";
    "fixtureBadge": "Fixture/Rule · {name}";
    "confirmedAt": "确认时间：{time}";
    "providerLine": "Provider {name} / {version} / 模板 {template} · 指纹 {fingerprint}";
    "userConfirmNote": "用户确认仅表示接受档案内容，不等于系统独立证明全部陈述为真实；Fixture 输出非真实 LLM 生成。";
    "auditTruncatedNotice": "最新确认档案因响应体积预算截断而未包含（truncation.audit=true），不代表没有已确认审计；完整档案可通过审计详情接口获取。";
    "noConfirmedAudit": "尚无已确认审计档案。未确认的 review_required / failed / superseded 版本不会显示为最终确认档案。";
    "auditHistoryTitle": "审计历史摘要（{count}）";
    "auditHistoryTitleTruncated": "审计历史摘要（{count}） · 已截断";
    "auditHistoryTruncatedNote": "审计历史摘要已按 P2/P3 规则截断或清空（truncation.audit=true），不代表没有历史版本。";
    "historyAllTruncated": "历史摘要已全部被截断移除";
    "historyEmpty": "无历史版本";
    "colVersion": "版本";
    "colCreatedAt": "创建时间";
    "contributionsTitle": "贡献声明分区（最新完整声明 + 历史摘要）";
    "contributionsDescription": "用户声明的贡献归属；不计算贡献百分比，不合并到系统验证证据。";
    "contributionsTruncatedNotice": "最新贡献声明因响应体积预算截断而未包含（truncation.contributions=true），不代表没有贡献声明；历史摘要仍按真实记录展示。";
    "contributionsEmpty": "尚无贡献声明。";
    "contributionsHistoryTitle": "贡献历史摘要（{count}）";
    "contributionsHistoryTitleTruncated": "贡献历史摘要（{count}） · 已截断";
    "colResponsibilityArea": "责任领域";
    "userDeclared": "用户声明";
    "aiAssistanceBadge": "AI 辅助：{value}";
    "proficiencyBadge": "自评熟练度：{value}";
    "tasks": "任务";
    "designDecisions": "设计决策";
    "implementation": "实现";
    "testing": "测试";
    "reviews": "评审";
    "partitions": {
      "snapshots": "快照";
      "evidence": "证据";
      "audit": "审计";
      "contributions": "贡献声明";
      "repositories": "关联仓库";
    };
    "sourceCount": "{source}：{count}";
  };
  "profile": {
    "title": "职业画像";
    "createTitle": "新建职业画像";
    "createDescription": "职业画像（Career Profile）是求职能力档案的容器；每个画像维护独立修订历史。";
    "titleLabel": "画像标题";
    "titlePlaceholder": "例如：后端开发求职画像";
    "titleRequired": "画像标题不能为空";
    "createButton": "创建画像";
    "listTitle": "画像列表 ({count})";
    "empty": "还没有职业画像。请先创建。";
    "selected": "当前画像";
    "select": "选择";
    "created": "创建 {time}";
    "updated": "更新 {time}";
    "revisionsTitle": "画像修订 ({count})";
    "revisionsDescription": "修订为不可变内容快照；确认后的修订可作为岗位差距分析的输入。";
    "revisionsEmpty": "该画像还没有修订。";
    "createRevisionTitle": "新建画像修订";
    "createRevisionDescription": "填写修订元数据；教育、工作、目标与技能声明可先留空数组，后续修订补充。";
    "parentRevisionLabel": "父修订（可选）";
    "parentRevisionNone": "无（新修订链起点）";
    "headlineLabel": "标题概述（可选）";
    "summaryLabel": "摘要（可选）";
    "changeSummaryLabel": "变更摘要（可选）";
    "educationLabel": "教育经历（JSON 数组，可选）";
    "workLabel": "工作经历（JSON 数组，可选）";
    "goalsLabel": "职业目标（JSON 数组，可选）";
    "skillsLabel": "画像技能（JSON 数组，可选）";
    "createRevisionButton": "创建修订";
    "revisionCreated": "已创建修订 v{version}（草稿）";
    "revisionDetailTitle": "修订详情 · v{version}";
    "revisionDetailDescription": "修订内容以服务端返回为准；技术字段以原始值展示。";
    "fingerprintLabel": "内容指纹：{value}";
    "countsLabel": "记录数：教育 {education} · 工作 {work} · 目标 {goals} · 技能 {skills}";
    "confirmRevision": "确认修订";
    "revisionConfirmed": "已确认修订 v{version}";
    "confirmRequired": "仅草稿状态的修订可以确认";
    "errorJsonArray": "JSON 数组格式不正确：{field}";
    "techContentLabel": "修订内容（原始技术信息）";
    "viewRevision": "查看修订";
    "skills": {
      "title": "技能目录（Skill Catalog）";
      "description": "受控技能目录是岗位要求映射的唯一技能词表；种子技能不可修改键名。";
      "filterQueryLabel": "关键词";
      "filterQueryPlaceholder": "按名称、键或别名搜索";
      "filterStatusLabel": "状态";
      "filterAllStatus": "全部状态";
      "filterCategoryLabel": "分类";
      "filterAllCategory": "全部分类";
      "searchButton": "查询";
      "createTitle": "新建用户技能";
      "keyLabel": "技能键（skill_key）";
      "keyPlaceholder": "例如：python";
      "nameLabel": "技能名称";
      "descriptionLabel": "描述（可选）";
      "categoryLabel": "分类";
      "aliasesLabel": "别名（逗号分隔，可选）";
      "createButton": "创建技能";
      "created": "已创建技能：{name}";
      "listTitle": "技能列表 ({count})";
      "empty": "没有符合条件的技能。";
      "editTitle": "编辑技能";
      "editButton": "保存修改";
      "updated": "已更新技能：{name}";
      "deprecate": "废弃";
      "restore": "恢复";
      "deprecated": "已废弃技能：{name}";
      "restored": "已恢复技能：{name}";
      "keyRequired": "技能键不能为空";
      "nameRequired": "技能名称不能为空";
      "selectToEdit": "选择要编辑的技能";
      "aliasesHint": "多个别名用英文逗号分隔";
      "cancel": "取消";
    };
    "mapping": {
      "title": "岗位要求技能映射";
      "description": "依据受控技能目录将岗位分析要求映射到技能；人工审核选中项后确认映射集。";
      "analysisIdLabel": "JD 分析编号（jd_analysis_id）";
      "analysisIdPlaceholder": "输入已确认的岗位分析 UUID";
      "analysisIdRequired": "请输入 JD 分析编号";
      "generateButton": "生成映射";
      "generating": "生成中…";
      "generated": "已生成映射集 v{version}";
      "listTitle": "映射集版本 ({count})";
      "listEmpty": "暂无映射集。";
      "detailTitle": "映射集详情 · v{version}";
      "rowsTitle": "映射行（{count}）";
      "rowsEmpty": "映射集没有映射行。";
      "colRequirement": "岗位要求";
      "colStatus": "状态";
      "colMethod": "匹配方式";
      "colConfidence": "置信度";
      "colReview": "审核状态";
      "colSkill": "技能";
      "colActions": "操作";
      "reviewNoteLabel": "审核备注（可选）";
      "skillIdLabel": "技能编号（选择时必填）";
      "approveButton": "通过";
      "rejectButton": "驳回";
      "selectButton": "选定技能";
      "confirmSet": "确认映射集";
      "confirmed": "已确认映射集 v{version}";
      "reviewed": "已记录审核结果";
      "skillIdRequired": "选择技能时必须填写技能编号";
      "viewRows": "查看映射集";
      "versionOption": "v{version} · {status}";
      "candidatesLabel": "候选技能（原始技术信息）";
      "requirementIdLabel": "要求编号：{value}";
    };
    "editor": {
      "title": "画像修订编辑器";
      "description": "选择或新建职业画像，填写简介与技能声明（理论/实践自评 0–4，留空表示未填写），添加用户自述证据，保存为草稿修订并确认。";
      "baseLabel": "基于修订（可选，用于回填并保留其余子行）";
      "baseNone": "从空白开始";
      "baseHint": "选择已有修订后点击“回填到编辑器”；未编辑的教育、工作、目标子行会在保存时原样保留。";
      "baseLoad": "回填到编辑器";
      "baseLoading": "回填中…";
      "baseLoaded": "已回填修订 v{version} 的内容";
      "carriedRows": "将保留：教育经历 {edu} 条、工作或实习经历 {work} 条、职业目标 {goal} 条。";
      "carriedNone": "没有教育、工作或目标子行。";
      "skillsTitle": "技能声明";
      "skillsHint": "技能来自受控技能目录中的可用技能；每个技能可填写理论/实践自评和用户自述证据。";
      "skillSearchLabel": "搜索可用技能";
      "skillSearchPlaceholder": "按名称、键或别名搜索";
      "skillSearchButton": "搜索";
      "skillResultsTitle": "可用技能（{count}）";
      "skillAdd": "添加";
      "skillAdded": "已添加技能：{name}";
      "skillDuplicate": "该技能已在当前修订中";
      "declaredTitle": "已声明的技能（{count}）";
      "declaredEmpty": "还没有技能声明，先在上方搜索并添加可用技能。";
      "theoryLabel": "理论自评";
      "practiceLabel": "实践自评";
      "levelUnset": "未填写";
      "levelOption": "{level} 级";
      "declarationNoteLabel": "技能声明说明（可选）";
      "declarationNotePlaceholder": "可选：补充该技能的总体说明";
      "evidenceTitle": "用户自述证据";
      "evidenceHint": "以下内容为用户本人声明，不代表系统验证了用户能力。";
      "evidenceEmpty": "暂无用户自述证据。";
      "evidenceNoteLabel": "自述内容（必填）";
      "evidenceNotePlaceholder": "例如：在校课程与个人项目中长期使用 Python 完成数据分析作业。";
      "evidenceRoleLabel": "支撑角色";
      "evidenceAdd": "添加用户自述";
      "evidenceNoteRequired": "请填写自述内容";
      "evidenceKeptTitle": "保留的历史证据引用（{count}）";
      "evidenceKeptHint": "该技能来自历史修订的其他证据引用会原样保留。";
      "removeSkill": "移除技能";
      "removeEvidence": "移除自述";
      "saveDraft": "保存画像修订草稿";
      "savingDraft": "保存中…";
      "draftSaved": "已保存画像修订草稿 v{version}";
      "confirmDraft": "确认当前画像修订";
      "confirmedDraft": "已确认画像修订 v{version}";
      "useForGap": "设为差距分析画像修订";
      "usedForGap": "当前差距分析画像修订：v{version}";
      "useForGapNeedConfirm": "只有已确认的画像修订才能用于差距分析";
      "useForGapHint": "确认修订后，可将其设为差距分析使用的画像修订。";
      "needProfile": "请先选择或新建职业画像";
      "advancedTitle": "高级：教育经历 / 工作经历 / 职业目标（JSON，可选）";
      "advancedHint": "不编辑时保持回填内容原样保留。";
      "educationLabel": "教育经历（education_records）";
      "workLabel": "工作或实习经历（work_experience_records）";
      "goalsLabel": "职业目标（career_goals）";
      "errorJsonArray": "字段 {field} 需要是合法的 JSON 数组。";
      "confirmOnlyDraft": "只有草稿状态的修订可以确认。";
    };
  };
  "gap": {
    "title": "差距分析";
    "createTitle": "生成差距分析";
    "createDescription": "差距分析基于已确认的职业画像修订与已确认的岗位分析、生效映射集；输入变化后需重新生成。";
    "revisionIdLabel": "画像修订编号（career_profile_revision_id）";
    "revisionIdPlaceholder": "输入已确认的画像修订 UUID";
    "jdAnalysisIdLabel": "JD 分析编号（jd_analysis_id）";
    "jdAnalysisIdPlaceholder": "输入已确认的岗位分析 UUID";
    "revisionIdRequired": "请输入画像修订编号";
    "jdAnalysisIdRequired": "请输入 JD 分析编号";
    "generateButton": "生成差距分析";
    "generating": "生成中…";
    "generated": "已生成差距分析 v{version}";
    "listTitle": "差距分析列表 ({count})";
    "empty": "暂无差距分析。";
    "detailTitle": "差距分析详情 · v{version}";
    "summaryTitle": "摘要（原始技术信息）";
    "freshnessTitle": "输入新鲜度（freshness，原始技术信息）";
    "itemsTitle": "差距项（{count}）";
    "itemsEmpty": "没有差距项。";
    "recommendationsTitle": "建议（{count}）";
    "recommendationsEmpty": "没有建议。";
    "snapshotButton": "加载输入快照";
    "snapshotLoading": "加载中…";
    "snapshotTitle": "输入快照（原始技术信息）";
    "confirmButton": "确认差距分析";
    "confirmed": "已确认差距分析 v{version}";
    "confirmRequired": "仅草稿状态的差距分析可以确认";
    "viewAnalysis": "查看详情";
    "selectAnalysis": "选择";
    "ruleVersionLabel": "规则版本：{value}";
    "requirementCountLabel": "岗位要求数：{count}";
    "itemKindLabel": "项目类型";
    "priorityLabel": "优先级";
    "levelStatusLabel": "等级状态";
    "applicabilityLabel": "规则适用性";
    "recommendationKindLabel": "建议类型";
    "requirementRefLabel": "岗位要求编号：{value}";
    "itemDetailLabel": "差距项详情（原始技术信息）";
    "recommendationDetailLabel": "建议详情（原始技术信息）";
    "requiredLabel": "必需性：{value}";
    "importanceLabel": "重要度：{value}";
    "includeRejectedLabel": "包含已驳回历史";
    "selectedRevisionLabel": "当前画像修订：{value}";
    "ruleVersionColumn": "规则版本";
    "viewDescription": "基于已确认的职业画像修订、已确认的岗位分析与生效的技能映射集生成；只读展示五类结论、证据与建议。";
    "contextTitle": "当前输入对象";
    "missingRevision": "尚未选择已确认的画像修订，请先在“职业画像”页确认一份修订并设为差距分析画像修订。";
    "missingAnalysis": "尚未选择已确认的岗位分析，请先在“岗位 JD”页确认一份岗位分析。";
    "revisionNotConfirmed": "当前画像修订尚未确认（状态：{status}），请先在“职业画像”页确认。";
    "analysisNotConfirmed": "当前岗位分析尚未确认（状态：{status}），请先在“岗位 JD”页确认。";
    "goProfile": "去职业画像页";
    "goJob": "去岗位 JD 页";
    "profileRevisionValue": "画像修订：v{version} · {status}";
    "analysisValue": "岗位分析：v{version} · {status}";
    "jobTitleValue": "岗位：{title}";
    "mappingNotReadyHint": "当前岗位分析还没有生效的技能映射集，请先在“技能映射”页生成并确认映射集。";
    "goMapping": "去技能映射页";
    "historyTitle": "历史差距分析（{count}）";
    "historyItem": "v{version} · {status} · {createdAt}";
    "detailStatusLabel": "状态：{status}";
    "freshnessOk": "输入与当前数据一致。";
    "freshnessStale": "上游输入已变化，当前结果可能过期，请重新生成差距分析。";
    "freshnessChangedTitle": "已变化的输入：";
    "freshnessRegenerate": "重新生成差距分析";
    "freshnessStaleConfirmHint": "过期草稿无法确认，请重新生成后再确认。";
    "overviewTitle": "总体摘要";
    "statRequirementTotal": "岗位要求数：{count}";
    "statMatched": "已匹配要求：{count}";
    "statUnresolved": "未解决要求：{count}";
    "statItemTotal": "差距项总数：{count}";
    "statRecTotal": "建议总数：{count}";
    "statKindCount": "{kind}：{count}";
    "groupCount": "{count} 项";
    "groupEmpty": "本类暂无条目。";
    "itemRequirement": "岗位要求：{name}";
    "itemMeta": "类型：{type} · 重要度：{importance}";
    "itemTargetSkill": "目标技能：{skill}";
    "unmappedSkill": "未映射（不生成技能级结论）";
    "itemTheory": "理论：当前 {current} / 阈值 {required} · {status}";
    "itemPractice": "实践：当前 {current} / 阈值 {required} · {status}";
    "levelUnknown": "未知";
    "evidenceTitle": "证据摘要";
    "evidenceSupporting": "计为能力支撑的证据：{supporting} / {total}";
    "evidenceSufficient": "证据是否充分：{value}";
    "evidenceEmpty": "没有证据记录。";
    "evidenceLine": "类型：{kind} · 角色：{role} · 计为支撑：{support}";
    "evidenceAxisValidity": "事实有效性：{value}";
    "evidenceAxisAttribution": "用户归属：{value}";
    "evidenceLimitReason": "支撑限制原因：{reason}";
    "evidenceNoLimit": "无支撑限制";
    "attributionQualified": "已归属用户";
    "attributionNotQualified": "未证明用户归属";
    "yes": "是";
    "no": "否";
    "itemJson": "差距项技术详情";
    "actionTitle": "行动建议（{count}）";
    "actionRequirement": "对应岗位要求：{name}";
    "actionPriority": "优先级：{priority}";
    "actionKind": "建议类型：{kind}";
    "confirming": "确认中…";
    "confirmSuccess": "已确认差距分析 v{version}";
    "mappingSetValue": "映射集：v{version}";
    "snapshotEmpty": "暂无输入快照。";
    "refreshList": "刷新列表";
    "kindsTitle": "五类结论";
    "goCareerPack": "查看/生成求职材料";
    "goCareerPackHint": "差距分析确认且输入未过期后，可生成求职材料。";
  };
  "job": {
    "title": "岗位与 JD 原文";
    "description": "新建目标岗位，粘贴 JD 原文保存为不可变修订，再把要求整理成结构化清单并确认分析。";
    "createTitle": "新建目标岗位";
    "createDescription": "先填写岗位名称，可同时粘贴 JD 原文；创建后在下方继续维护修订与要求。";
    "titleLabel": "岗位名称";
    "titlePlaceholder": "例如：合成后端开发工程师（演示）";
    "companyLabel": "公司（可选）";
    "companyPlaceholder": "例如：合成示例公司";
    "sourceUrlLabel": "来源链接（可选）";
    "sourceUrlPlaceholder": "https://example.com/job/123";
    "rawJdLabel": "JD 原文（可选）";
    "rawJdPlaceholder": "粘贴 JD 原文，系统按原样保存，不做改写。";
    "createButton": "创建岗位";
    "creating": "创建中…";
    "created": "已创建岗位：{title}";
    "titleRequired": "请输入岗位名称";
    "listTitle": "岗位列表（{count}）";
    "listEmpty": "还没有岗位，先新建一个目标岗位。";
    "select": "选择";
    "selected": "当前岗位";
    "noRevision": "尚未保存 JD 原文";
    "revisionVersionTag": "第 {version} 版修订";
    "currentJob": "当前岗位：{title}";
    "noJobSelected": "尚未选择岗位。请先在岗位列表中选择或新建一个岗位。";
    "revisionTitle": "JD 原文修订";
    "revisionDescription": "原文保存为不可变修订；内容与最新修订相同会复用，内容变化才生成新版本。";
    "revisionMetaTitleLabel": "本版岗位名称（可选，留空沿用）";
    "revisionMetaCompanyLabel": "本版公司（可选，留空沿用）";
    "revisionRawJdLabel": "JD 原文";
    "revisionRawJdPlaceholder": "粘贴本版 JD 原文";
    "saveRevision": "保存 JD 修订";
    "savingRevision": "保存中…";
    "revisionSaved": "已保存 JD 修订 v{version}";
    "revisionReused": "原文与最新修订一致，已复用现有修订 v{version}";
    "rawJdRequired": "请填写 JD 原文";
    "revisionListTitle": "修订历史（{count}）";
    "revisionListEmpty": "还没有修订。";
    "viewRevision": "查看原文";
    "revisionDetailTitle": "JD 原文 · 第 {version} 版";
    "revisionDetailEmpty": "选择一个修订查看已保存的 JD 原文。";
    "contentHash": "内容指纹：{value}";
    "analysisTitle": "岗位要求整理";
    "analysisDescription": "把 JD 原文拆成结构化要求。必需或优先类要求必须选择“原文明确”并附上能在原文中逐字找到的证据引用；能力识别来源为推断时必须填写推断摘要。";
    "analysisNeedRevision": "请先为当前岗位保存一版 JD 原文修订。";
    "analysisNeedTitle": "请先填写每条要求的名称";
    "analysisHint": "共 {count} 条要求；每行选择类型、类型来源、重要度与分类，并可添加原文证据引用。";
    "addRequirement": "添加要求";
    "removeRequirement": "删除";
    "moveUp": "上移";
    "moveDown": "下移";
    "reqTitle": "要求 {index}";
    "reqNameLabel": "要求名称";
    "reqNamePlaceholder": "例如：Python 编程";
    "reqKeyLabel": "能力键（可选，留空按名称自动生成）";
    "reqKeyPlaceholder": "留空由服务端按名称生成";
    "reqCategoryLabel": "能力分类";
    "reqTypeLabel": "要求类型";
    "reqTypeSourceLabel": "类型来源";
    "reqImportanceLabel": "重要度";
    "reqSourceTypeLabel": "能力识别来源";
    "reqTechLabel": "技术标签（英文逗号分隔，可选）";
    "reqTechPlaceholder": "例如：PostgreSQL, SQL";
    "reqDescLabel": "说明（可选）";
    "reqReasoningLabel": "推断摘要（能力识别来源为推断时必填）";
    "reqReasoningPlaceholder": "说明为何从原文推断出该能力";
    "reqEvidenceLabel": "原文证据引用";
    "reqEvidencePlaceholder": "与 JD 原文逐字一致的原句";
    "reqEvidencePickLabel": "从原文选取片段";
    "reqEvidencePickPlaceholder": "选择原文片段填入引用";
    "reqEvidenceAdd": "添加引用";
    "reqEvidenceRemove": "移除";
    "reqEvidenceEmpty": "暂无证据引用";
    "reqEvidenceTag": "证据 {index}";
    "reqEvidenceQuote": "证据原句：{quote}";
    "reqEmpty": "还没有要求行，点击“添加要求”开始整理。";
    "requirementsRequired": "至少需要一条要求";
    "reqNameRequired": "请填写每条要求的名称";
    "inferredTypeHint": "类型来源为“推断”时，要求类型自动保持“未指定”。";
    "submitAnalysis": "保存要求分析草稿";
    "submittingAnalysis": "保存中…";
    "analysisSaved": "已保存岗位分析草稿 v{version}";
    "analysisListTitle": "岗位分析版本（{count}）";
    "analysisListEmpty": "还没有岗位分析。整理要求后点击“保存要求分析草稿”。";
    "analysisTag": "分析 v{version}";
    "analysisVersionLabel": "岗位分析 v{version}";
    "requirementCount": "要求数量：{count}";
    "confirmAnalysis": "确认岗位分析";
    "confirming": "确认中…";
    "analysisConfirmed": "已确认岗位分析 v{version}";
    "confirmOnlyDraft": "只有草稿状态的岗位分析可以确认";
    "viewAnalysis": "查看分析";
    "analysisDetailTitle": "岗位分析 v{version}";
    "analysisDetailEmpty": "选择一个岗位分析查看已保存要求。";
    "savedRequirementsTitle": "已保存的要求（{count}）";
    "savedEvidenceCount": "证据引用 {count} 条";
    "savedEvidenceQuote": "证据：{quote}";
    "goMapping": "用此分析去审核技能映射";
    "goMappingHint": "确认后的岗位分析可用于生成技能映射；草稿状态暂不可用。";
    "selectedAnalysis": "当前分析：v{version} · {status}";
    "violationsTitle": "校验未通过（{count} 项）";
    "revisionChangedHint": "保存新修订后，请重新创建并确认岗位分析；旧分析作为历史保留。";
    "listJobsErrorHint": "岗位列表加载失败，请点击重试。";
    "colHash": "内容指纹";
    "colRequirementCount": "要求数";
  };
  "mapping": {
    "title": "技能映射审核";
    "description": "基于已确认的岗位分析生成技能映射草稿，逐行审核或人工指定技能，确认生效后供差距分析使用。";
    "contextTitle": "当前岗位分析";
    "noAnalysis": "尚未选择已确认的岗位分析。请先在“岗位 JD”页保存并确认一份岗位分析。";
    "goJob": "去岗位 JD 页";
    "analysisVersion": "岗位分析 v{version}";
    "analysisStatus": "状态：{status}";
    "jobTitleLabel": "岗位：{title}";
    "analysisNotConfirmed": "当前岗位分析尚未确认（状态：{status}），请先在“岗位 JD”页确认后再生成技能映射。";
    "generateTitle": "生成映射草稿";
    "generateHint": "服务端按受控技能目录的既有规则进行确定性匹配；候选与待审核行不会自动通过。";
    "generateButton": "生成技能映射集";
    "generating": "生成中…";
    "generated": "已生成技能映射集 v{version}";
    "setsTitle": "映射集版本（{count}）";
    "setsEmpty": "还没有映射集，点击“生成技能映射集”开始。";
    "versionOption": "v{version} · {status}";
    "viewSet": "查看";
    "selectedSetTitle": "映射集 v{version}";
    "readonlyActive": "映射集已生效，仅可查看。";
    "readonlySuperseded": "映射集已被替代，仅可查看历史。";
    "draftHint": "草稿状态可审核；所有待审核行处理完才能确认生效。";
    "summaryTitle": "映射统计";
    "requirementStatsTitle": "按岗位要求统计（共 {count} 条）";
    "rowStatsTitle": "按映射行统计（共 {count} 行）";
    "statMatched": "已匹配：{count}";
    "statUnresolved": "未解决：{count}";
    "statAmbiguous": "候选未决：{count}";
    "statUnmapped": "未映射：{count}";
    "statMappedEffective": "有效映射行：{count}";
    "statMappedRejected": "已驳回映射行：{count}";
    "statAmbiguousRows": "候选未决行：{count}";
    "statRejectedRows": "已驳回行：{count}";
    "statUnmappedRows": "未映射行：{count}";
    "statNeedsReview": "待审核行：{count}";
    "statNeedsReviewReqs": "仍需审核的要求：{count}";
    "rowsTitle": "要求映射行（{count}）";
    "rowsEmpty": "该映射集没有映射行。";
    "colRequirement": "岗位要求";
    "colStatus": "映射状态";
    "colSkill": "目标技能";
    "colConfidence": "置信度";
    "colReview": "审核状态";
    "colBasis": "映射依据";
    "colActions": "操作";
    "skillNone": "未映射";
    "candidatesTitle": "候选技能";
    "candidatesEmpty": "没有候选技能，可人工选择目录技能。";
    "candidatePick": "选择此技能";
    "approve": "通过";
    "reject": "驳回";
    "reviewNoteLabel": "审核备注（可选）";
    "reviewNotePlaceholder": "可选：填写审核说明";
    "selectSkillTitle": "人工指定技能";
    "skillSearchLabel": "搜索可用技能";
    "skillSearchPlaceholder": "按名称、键或别名搜索";
    "skillSearchButton": "搜索";
    "skillSelectLabel": "选择技能";
    "skillSelectPlaceholder": "（请选择可用技能）";
    "selectButton": "指定所选技能";
    "skillRequired": "请先选择技能";
    "reviewed": "已更新审核结果";
    "confirmButton": "确认映射集为生效";
    "confirming": "确认中…";
    "confirmed": "映射集 v{version} 已生效";
    "confirmOnlyDraft": "只有草稿状态的映射集可以确认";
    "incompleteHint": "仍有待审核行，请先处理所有“待审核”行再确认。";
    "staleHint": "技能目录已变化，当前草稿不可用，请重新生成新的映射集。";
    "readonlyHint": "只有草稿状态的映射集可以审核或确认。";
    "goGap": "用生效映射去生成差距分析";
    "goGapHint": "确认映射集为生效后，可进入差距分析。";
    "needActiveMapping": "请先确认映射集为生效，再进入差距分析。";
    "working": "处理中…";
    "basisNone": "无";
    "candidateCount": "候选技能 {count} 个";
    "skillsLoadFailed": "可用技能列表加载失败，请点击搜索重试。";
    "confidenceValue": "置信度：{value}";
    "basisValue": "映射依据：{value}";
  };
  "careerPack": {
    "title": "求职材料（Career Pack）";
    "description": "根据已确认的差距分析，确定性整理简历定向建议、JD 关键词、面试准备与提升计划；生成内容不代表已核实事实。";
    "contextTitle": "当前求职上下文";
    "selectedGapLabel": "差距分析：{value}";
    "selectedRevisionLabel": "画像修订：{value}";
    "selectedAnalysisLabel": "岗位分析：{value}";
    "jobTitleValue": "岗位：{title}";
    "missingGap": "尚未选择差距分析。请先到「差距分析」生成并确认一份差距分析。";
    "missingRevision": "未选择画像修订，请先在「职业画像」确认修订。";
    "missingAnalysis": "未选择岗位分析，请先在「岗位 JD」确认分析。";
    "gapStatusValue": "差距分析 v{version} · {status}";
    "revisionStatusValue": "画像修订 v{version} · {status}";
    "analysisStatusValue": "岗位分析 v{version} · {status}";
    "gapDraftWarning": "当前差距分析状态为「{status}」，只有已确认且未过期的差距分析才能生成求职材料。";
    "gapStaleWarning": "上游输入已变化，当前差距分析已过期；请先在「差距分析」重新生成并确认。";
    "gapFreshnessOk": "差距分析已确认且输入与当前一致，可生成求职材料。";
    "goGap": "前往差距分析";
    "goProfile": "前往职业画像";
    "goMapping": "前往技能映射";
    "goJob": "前往岗位 JD";
    "generateButton": "生成求职材料草稿";
    "generating": "生成中…";
    "regenerateButton": "重新生成新草稿";
    "generated": "已生成求职材料 v{version}（草稿）";
    "refreshList": "刷新列表";
    "listTitle": "版本记录（{count}）";
    "allPacksTitle": "历史求职材料（当前画像与岗位分析）：{count} 份";
    "allPacksHint": "未选择有效差距分析；以下保留当前画像与岗位分析下的历史材料，可只读审阅版本、状态与过期原因。请从「差距分析」重新生成并确认新版本后再生成新材料。";
    "historyEmpty": "还没有求职材料。确认差距分析后点击「生成求职材料草稿」。";
    "historyHint": "新草稿不会覆盖已确认版本；确认新版本后，旧版本变为历史只读。";
    "viewVersion": "查看";
    "detailTitle": "求职材料 v{version}";
    "ruleVersionLabel": "规则版本：{value}";
    "templateVersionLabel": "模板版本：{value}";
    "fingerprintLabel": "输入指纹：{value}";
    "createdAtLabel": "生成时间：{value}";
    "confirmedAtLabel": "确认时间：{value}";
    "countsLabel": "共 {sections} 个区段 · {blocks} 个要点";
    "editedCountLabel": "已编辑 {count} 个要点";
    "itemKindCount": "{kind}：{count}";
    "freshnessOk": "输入与当前一致，材料仍为最新。";
    "staleTitle": "输入已变化，当前材料已过期（原快照内容保留，不会被自动覆盖）。";
    "changedInputsTitle": "变化项：";
    "staleConfirmHint": "过期草稿不能确认；请重新生成新草稿后再确认。";
    "staleExportHint": "过期材料不可导出；请重新生成并确认新草稿。";
    "historyReadonly": "这是历史版本，只读；如需修改请重新生成新草稿。";
    "draftHint": "草稿可编辑；确认后不可原地修改，需要修改时请重新生成新草稿。";
    "confirmedHint": "已确认版本只读；确认新版本后，本版本保留为历史快照。";
    "blockEditedNotice": "本要点已被你编辑（用户编辑，未经验证），请自行核实；原始生成内容与来源引用已保留。";
    "generatedContentLabel": "查看原始生成内容";
    "provenanceTitle": "来源摘要：";
    "provenanceDetailTitle": "展开来源与证据说明";
    "provenanceDetailLine": "{label}：{detail}";
    "evidenceSummaryLabel": "证据摘要：可计入支撑 {supporting} 条 / 共 {total} 条；是否充足：{sufficient}";
    "editAria": "编辑要点：{title}";
    "saveButton": "保存编辑";
    "saving": "保存中…";
    "saved": "已保存，服务端版本 v{version}";
    "saveNoChanges": "没有修改内容";
    "unsavedBadge": "未保存";
    "unsavedBeforeConfirm": "请先保存编辑，再确认。";
    "discardEdits": "放弃修改";
    "confirmButton": "确认求职材料";
    "confirming": "确认中…";
    "confirmSuccess": "已确认求职材料 v{version}，现可导出 Markdown。";
    "exportTitle": "导出 Markdown";
    "exportDescription": "仅导出当前已保存且已确认的最新版本；导出前请审阅内容，系统不会自动发送给招聘方。";
    "exportModeLabel": "导出模式";
    "exportModeExternal": "外发版（最小披露：无内部 ID、原始 JD 全文或证据原文）";
    "exportModeInternal": "内部预览（含内部引用编号与证据原文，请勿直接外发）";
    "includeEvidenceNotes": "附加证据原文摘录（用户自述/材料摘录，未验证）";
    "exportButton": "生成并下载 Markdown";
    "exporting": "导出中…";
    "exportSuccess": "已生成 Markdown：{filename}（预览与下载内容一致）";
    "exportPreviewTitle": "导出内容预览（UTF-8）";
    "errorGapNotConfirmed": "差距分析尚未确认，无法生成求职材料。请先在「差距分析」确认。";
    "errorGapStale": "差距分析输入已变化，请重新生成并确认差距分析。";
    "errorGapSuperseded": "差距分析已被更新的确认版本替代，请使用最新已确认的差距分析。";
    "errorGapNotFound": "差距分析不存在或不在当前用户范围。";
    "errorPackStale": "求职材料输入已变化，请重新生成新草稿并确认。";
    "errorPackSuperseded": "该版本已被新确认版本替代，请查看最新版本。";
    "errorPackNotConfirmed": "草稿尚未确认，确认后才能导出。";
    "errorIntegrity": "数据完整性校验失败，无法读取该求职材料。";
    "errorVersionConflict": "内容已被其他请求修改（版本冲突），已刷新为最新服务端内容，请重新编辑。";
    "errorInvalidState": "当前状态不允许该操作，已刷新为最新状态。";
    "errorIdempotencyConflict": "重复提交的幂等键与原请求不一致，请重试。";
    "errorValidation": "提交内容未通过校验（例如内容为空、过长或要点不存在），请检查后重试。";
    "unsavedConfirm": "当前有未保存的编辑，切换版本将丢失这些编辑。确定继续吗？";
    "sectionTitle": "{index}. {title}";
    "boundaryNote": "求职准备材料，非投递简历；投递请使用「定向简历」。";
    "makeResumeTitle": "制作定向简历";
    "makeResumeDescription": "从这份已确认且最新的 Career Pack 出发，由你自行选择要公开的真实信息，形成对外投递简历。";
    "makeResumeButton": "制作定向简历";
  };
  "resume": {
    "title": "定向简历";
    "description": "描述";
    "boundaryNote": "Career Pack 是个人求职准备材料（非投递简历）；投递请使用这里的定向简历。";
    "contextTitle": "当前求职材料（Career Pack）";
    "noPackTitle": "尚未选择已确认的求职材料";
    "noPackHint": "请先在「求职材料」中生成并确认 Career Pack，再点击「制作定向简历」。";
    "allResumesTitle": "工作区中的简历";
    "allResumesHint": "未指定 Career Pack；以下为当前工作区全部简历版本。";
    "goCareerPack": "前往求职材料";
    "packLabel": "来源材料：v{version}（{status}）";
    "targetRoleLabel": "目标岗位：{title}";
    "packNotReady": "当前求职材料不是已确认状态，无法生成或确认简历。";
    "packStale": "求职材料输入已变化，请回到「求职材料」重新生成并确认新版本。";
    "generateButton": "生成新简历草稿";
    "generating": "生成中…";
    "generated": "已生成简历草稿 v{version}。";
    "refresh": "刷新";
    "listTitle": "简历版本（{count}）";
    "historyHint": "同一 Career Pack 下每次生成新草稿或确认新版本都会保留历史版本。";
    "historyEmpty": "该 Career Pack 还没有简历草稿。";
    "viewVersion": "查看";
    "detailTitle": "简历 v{version}";
    "statusDraftHint": "草稿可自由选择、编辑；确认后只读，如需修改请生成新草稿版本。";
    "statusConfirmedHint": "已确认版本只读；导出的 Markdown 与打印 PDF 均来自服务端已确认且最新的简历。";
    "statusSupersededHint": "历史版本只读，已被更新的确认版本替代，不能导出。";
    "freshOk": "简历输入与当前材料一致，可确认与导出。";
    "staleTitle": "简历输入已变化，当前版本已过期";
    "changedInputsTitle": "变化项：";
    "staleConfirmHint": "过期草稿不能确认，请重新生成新的简历草稿。";
    "staleExportHint": "过期简历不能导出或打印，请重新生成并确认新版本。";
    "readonlyStale": "此版本为历史记录，只能查看。";
    "materialsTitle": "内部素材选择（不会直接出现在对外简历）";
    "materialsDescription": "只展示可追溯到你的画像声明、工作经历或自述证据的候选，以及不能写入简历的缺口提醒；必须由你逐项选择。";
    "skillCandidates": "可引用技能";
    "skillCandidatesEmpty": "画像中暂无可用技能声明。";
    "skillsSelected": "已选入";
    "selectSkill": "选入技能";
    "experienceCandidates": "可引用经历 / 证据";
    "experienceCandidatesEmpty": "画像中暂无工作经历或可用证据。";
    "selectExperience": "选入经历";
    "educationCandidates": "可引用教育经历";
    "educationCandidatesEmpty": "画像中暂无教育经历。";
    "selectEducation": "选入教育经历";
    "summaryHints": "源摘要参考";
    "summaryHintsEmpty": "暂无可用摘要参考。";
    "useAsSummary": "填入个人摘要";
    "blockedTitle": "不能写入简历的缺口项";
    "blockedEmpty": "无。";
    "originExistingClaim": "画像已声明（用户自评）";
    "originUserEditedUnverified": "Career Pack 编辑内容（未经验证）";
    "originProfileDeclared": "画像声明（用户自评）";
    "originProfileEvidence": "画像证据（用户自述，未经验证）";
    "originProfileWork": "工作 / 经历档案";
    "originProfileEducation": "教育档案";
    "originUserDeclared": "本人自述（未验证）";
    "originLabel": "来源：{value}";
    "supportingEvidence": "可计入支撑证据：{count} 条";
    "theoryLevel": "理论自评：{value}";
    "practiceLevel": "实践自评：{value}";
    "levelUnrated": "未填写";
    "jdAlignment": "JD 对应：{requirement}（{kind}）";
    "jdAlignmentNone": "非 JD 对应项";
    "editorTitle": "简历内容（对外投递）";
    "editorReadonly": "已确认或历史版本只读。";
    "basicsTitle": "基本信息（自愿填写并确认可对外公开）";
    "fullName": "姓名";
    "email": "邮箱";
    "phone": "电话";
    "location": "所在城市";
    "links": "链接（作品集 / GitHub 等，最多 5 条）";
    "linkPlaceholder": "https://…";
    "addLink": "添加链接";
    "removeLink": "移除";
    "linkEmpty": "暂未添加链接";
    "targetRole": "目标岗位";
    "headline": "一句话标题";
    "summary": "个人摘要";
    "summaryPlaceholder": "用你自己的话概括与目标岗位相关的真实优势，不要编造经历或数字。";
    "skillsTitle": "技能";
    "skillsEmpty": "尚未选入技能。可从内部素材选入，或添加本人自述技能。";
    "skillName": "技能名称";
    "skillNamePlaceholder": "例如：Python 数据分析";
    "addSelfSkill": "添加自述技能";
    "addSelfSkillMissing": "请先填写技能名称。";
    "experiencesTitle": "经历与项目";
    "experiencesEmpty": "尚未选入经历。可从内部素材选入，或添加本人自述经历。";
    "addSelfExperience": "添加本人自述经历";
    "selfExperienceTitle": "本人自述经历（未验证）";
    "org": "公司 / 组织 / 项目名称";
    "roleTitle": "角色 / 职位";
    "startDate": "开始时间";
    "endDate": "结束时间";
    "datePlaceholder": "如 2024-01";
    "current": "至今";
    "highlights": "要点";
    "highlightPlaceholder": "一条可核实的要点";
    "addHighlight": "添加要点";
    "removeItem": "移除";
    "moveUp": "上移";
    "moveDown": "下移";
    "educationTitle": "教育经历";
    "educationEmpty": "尚未选入教育经历。可从内部素材选入，或添加本人自述教育经历。";
    "addSelfEducation": "添加本人自述教育经历";
    "institution": "学校 / 机构";
    "degree": "学历 / 学位";
    "field": "专业";
    "selfDeclaredTag": "本人自述（未验证）";
    "kindWork": "工作";
    "kindProject": "项目 / 证据";
    "kindSelfDeclared": "本人自述";
    "userDeclaredNotice": "简历中包含你本人自述的内容（未经验证，系统不会把自述当作已验证事实）：{items}";
    "userDeclaredNone": "当前内容均来自你已选择的画像声明 / 档案，或尚未填写。";
    "previewTitle": "外发预览（仅包含已选择的内容）";
    "previewNote": "预览只展示对外投递内容，不包含来源引用、缺口分析、面试练习或内部诊断。";
    "previewEmpty": "简历内容尚未填写。";
    "previewTarget": "目标岗位：{value}";
    "previewSummary": "个人概述";
    "previewSkills": "技能";
    "previewExperiences": "经历";
    "previewEducation": "教育经历";
    "saveButton": "保存简历";
    "saving": "保存中…";
    "saved": "已保存（v{version}）。";
    "saveNoChanges": "没有未保存的修改。";
    "discard": "放弃修改";
    "dirtyBadge": "未保存";
    "unsavedBeforeConfirm": "有未保存的修改，保存后才能确认。";
    "unsavedConfirm": "有未保存的修改，确定要离开吗？";
    "confirmButton": "确认简历";
    "confirming": "确认中…";
    "confirmSuccess": "已确认简历 v{version}，可导出 Markdown 或打印为 PDF。";
    "confirmChecklistTitle": "确认前请核对";
    "confirmChecklistBody": "确认后本版本只读。请确认对外信息确为本人真实信息；本人自述内容未经验证，请自行负责其真实性。";
    "userDeclaredListTitle": "本人自述内容：";
    "exportTitle": "导出与打印";
    "exportDescription": "Markdown 由服务端重新校验已确认且最新的简历后生成；打印请使用浏览器「打印 / 另存为 PDF」。";
    "exportButton": "下载 Markdown";
    "exporting": "导出中…";
    "exportSuccess": "已导出 {filename}";
    "exportPreviewTitle": "Markdown 预览";
    "printButton": "打开 A4 打印视图";
    "printOpened": "已打开打印视图；如被浏览器拦截，请允许弹窗后重试。";
    "errorStale": "简历已过期：上游材料有变化，请重新生成新草稿并确认。";
    "errorNotConfirmed": "草稿尚未确认，不能导出或打印。";
    "errorSuperseded": "该版本已被替代，请查看最新的确认版本。";
    "errorNotFound": "未找到该简历，可能不属于当前工作区。";
    "errorPackNotConfirmed": "求职材料尚未确认，请先在「求职材料」中确认。";
    "errorPackStale": "求职材料输入已变化，请回到「求职材料」重新生成并确认。";
    "errorPackSuperseded": "求职材料已被替代。";
    "errorVersionConflict": "简历已被其他操作更新，已为你加载最新版本，请重新检查修改。";
    "errorValidation": "内容不符合要求（如来源不可引用、字段过长或缺少必填项），请检查后重试。";
    "errorInvalidState": "当前状态不允许该操作。";
    "errorIntegrity": "简历数据完整性校验失败。";
    "errorIdempotencyConflict": "重复提交冲突，请刷新后重试。";
    "reasonNotSupported": "画像声明未获 Career Pack 确认支持";
    "rangeBoth": "{start} – {end}";
    "rangeOpen": "{start} – 至今";
    "rangeCurrent": "至今";
  };
  "interview": {
    "title": "面试问答练习（私有）";
    "description": "这里的回答与笔记仅自己可见，不会写入外发简历；请只记录真实经历，不要编造。";
    "staleNotice": "该 Career Pack 已过期或已被替代，历史练习仅可查看。";
    "noQuestions": "该求职材料暂无面试准备题目。";
    "frameworkHint": "通用回答框架仅为模板，请用自己的真实经历替换。";
    "practiceStatusNone": "未练习";
    "startPractice": "开始练习";
    "editPractice": "编辑练习";
    "statusLabel": "练习状态";
    "statusPracticed": "已练习";
    "statusNeedsImprovement": "待完善";
    "starLegend": "STAR 分项（选填，至少填写一项或写自由回答）";
    "situation": "情境（Situation）";
    "task": "任务（Task）";
    "action": "行动（Action）";
    "result": "结果（Result）";
    "freeText": "自由回答";
    "notes": "私人待补充笔记（仅自己可见，不计为已完成回答）";
    "saveButton": "保存练习";
    "saving": "保存中…";
    "saved": "练习已保存。";
    "cancel": "取消";
    "blankAnswer": "请至少填写 STAR 的一项或自由回答（只写笔记不算完成回答）。";
    "recordStale": "旧岗位版本记录";
    "packVersionLabel": "来自 Career Pack v{version}";
    "updatedAtLabel": "最近保存：{value}";
    "refresh": "刷新练习记录";
    "errorAlreadyExists": "该题目已有练习记录，已为你加载最新版本。";
    "errorPracticeStale": "求职材料已变化，暂不能修改练习记录。";
    "errorPracticeSuperseded": "求职材料已被替代，该练习仅可查看。";
    "errorValidation": "回答内容不符合要求，请检查长度或内容。";
    "errorVersionConflict": "练习记录已被其他操作更新，已加载最新版本。";
    "errorGeneric": "操作失败，请重试。";
    "ownerNote": "练习记录按当前工作区隔离保存，其他用户无法访问。";
  };
  "print": {
    "pageTitle": "定向简历打印视图";
    "loading": "正在加载已确认的简历…";
    "printButton": "打印 / 另存为 PDF";
    "reload": "重新检查并加载";
    "missingId": "缺少简历标识，请从工作台的定向简历页面打开打印视图。";
    "backHint": "此页面只包含对外投递内容，不包含工作台导航、内部诊断或面试练习。";
    "manualHint": "在浏览器打印对话框中选择「另存为 PDF」，纸张 A4。";
    "selfDeclared": "本人自述";
    "experiences": "经历";
    "education": "教育经历";
    "skills": "技能";
    "summary": "个人概述";
    "target": "目标岗位：{value}";
    "present": "至今";
  };
};
