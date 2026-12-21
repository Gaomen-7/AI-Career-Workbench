"""Deterministic Career Pack content builder (MVP CP-03).

Pure functions: no database access, no LLM, no external calls. Every block is
derived from the confirmed gap analysis items/recommendations plus the
profile claims and evidenced references captured in that analysis. Blocks never
invent projects, achievements, years or metrics; generic interview templates
are explicitly labelled as generic examples.
"""

from __future__ import annotations

from typing import Any

from app.domain.career_pack.enums import (
    BLOCK_KIND_LABELS,
    GENERATED_BLOCK_KINDS,
    MAX_BLOCK_CONTENT_LENGTH,
    MAX_BLOCK_TITLE_LENGTH,
    SECTION_BLOCK_PREFIX,
    SECTION_ORDER,
    SECTION_TITLES,
    BlockKind,
    CareerPackStatus,
    SectionCode,
)

REQUIREMENT_TYPE_LABELS: dict[str, str] = {
    "required": "必需",
    "preferred": "优先",
    "unspecified": "未说明",
}
IMPORTANCE_LABELS: dict[str, str] = {
    "critical": "关键",
    "high": "高",
    "medium": "中",
    "low": "低",
    "unknown": "未说明",
}
LEVEL_SOURCE_LABELS: dict[str, str] = {
    "manual_review": "人工评估",
    "rule_based": "规则评估",
    "self_declared": "自评声明",
    "self_assessed": "画像自评",
}
ITEM_KIND_LABELS: dict[str, str] = {
    "no_gap": "已有能力支撑",
    "skill_gap": "能力差距",
    "evidence_gap": "证据不足",
    "info_unknown": "信息待补充",
    "requirement_unresolved": "要求未映射",
}
RESOLUTION_LABELS: dict[str, str] = {
    "matched": "已匹配",
    "rejected_only": "仅有被拒绝的候选映射",
    "ambiguous": "存在多个候选（歧义）",
    "unmapped": "未匹配",
}
RECOMMENDATION_LABELS: dict[str, str] = {
    "develop_skill_and_evidence": "制定学习与实践计划",
    "provide_supporting_evidence": "补充可归属证据",
    "declare_or_assess_skill": "补充技能声明与自评",
    "complete_skill_mapping": "先补齐技能映射",
}
PRIORITY_LABELS: dict[str, str] = {"high": "高", "medium": "中", "low": "低"}
EVIDENCE_KIND_LABELS: dict[str, str] = {
    "self_declaration": "用户自述",
    "external_material": "外部材料",
    "engineering_evidence": "工程证据（引用）",
    "project_contribution": "项目贡献（引用）",
}
SNIPPET_LIMIT = 120


def _clip(text: str | None, limit: int = SNIPPET_LIMIT) -> str:
    if not text:
        return ""
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    return flat[: limit - 1].rstrip() + "…"


def _levels_phrase(item: dict[str, Any]) -> str:
    levels = item.get("level_evaluation") or {}
    theory = levels.get("theory") or {}
    practice = levels.get("practice") or {}
    req_t = item.get("required_theory_level")
    req_p = item.get("required_practice_level")
    t_known = theory.get("known_level")
    p_known = practice.get("known_level")
    t_src = LEVEL_SOURCE_LABELS.get(str(theory.get("level_source") or ""), "来源未记录")
    p_src = LEVEL_SOURCE_LABELS.get(str(practice.get("level_source") or ""), "来源未记录")
    t_text = f"{t_known}（{t_src}）" if t_known is not None else "未知"
    p_text = f"{p_known}（{p_src}）" if p_known is not None else "未知"
    return f"理论 {t_text} / 要求 {req_t}，实践 {p_text} / 要求 {req_p}"


def _known_levels_short(item: dict[str, Any]) -> tuple[str, str]:
    levels = item.get("level_evaluation") or {}
    theory = levels.get("theory") or {}
    practice = levels.get("practice") or {}
    t = theory.get("known_level")
    p = practice.get("known_level")
    return (str(t) if t is not None else "未知", str(p) if p is not None else "未知")


def _evidence_counts(item: dict[str, Any]) -> tuple[int, int, bool]:
    summary = item.get("evidence_summary") or {}
    supporting = int(summary.get("supporting_count") or 0)
    total = int(summary.get("total_evidence_count") or 0)
    sufficient = bool(summary.get("sufficient")) if summary else False
    return supporting, total, sufficient


def _evidence_summary_dto(item: dict[str, Any]) -> dict[str, Any] | None:
    if not item.get("evidence_summary"):
        return None
    supporting, total, sufficient = _evidence_counts(item)
    return {
        "supporting_count": supporting,
        "total_evidence_count": total,
        "sufficient": sufficient,
    }


def _evidence_phrase(item: dict[str, Any]) -> str:
    supporting, total, _ = _evidence_counts(item)
    return f"可计入支撑的证据 {supporting} 条（共 {total} 条）"


def _req_phrase(req: dict[str, Any]) -> str:
    req_type = REQUIREMENT_TYPE_LABELS.get(str(req.get("requirement_type")), "未说明")
    importance = IMPORTANCE_LABELS.get(str(req.get("importance")), "未说明")
    return f"「{req['name']}」（{req_type}，重要性：{importance}）"


def _skill_name(skill: dict[str, Any] | None) -> str:
    return str(skill["name"]) if skill is not None else "未映射技能"


def _base_provenance(
    *,
    gap_analysis_id: str,
    gap_version: int,
    item: dict[str, Any],
    req: dict[str, Any],
    skill: dict[str, Any] | None,
    profile_skill: dict[str, Any] | None,
    rec: dict[str, Any] | None,
    supporting_evidence: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = [
        {
            "ref_type": "gap_analysis",
            "ref_id": gap_analysis_id,
            "label": f"差距分析 v{gap_version}",
        },
        {
            "ref_type": "gap_item",
            "ref_id": str(item["id"]),
            "label": f"差距条目：{ITEM_KIND_LABELS.get(str(item.get('item_kind')), '差距条目')}",
        },
        {
            "ref_type": "requirement",
            "ref_id": str(req["id"]),
            "label": f"JD 要求「{req['name']}」",
        },
    ]
    if skill is not None:
        entries.append(
            {
                "ref_type": "skill",
                "ref_id": str(skill["id"]),
                "label": f"技能「{skill['name']}」",
            }
        )
    if profile_skill is not None:
        entries.append(
            {
                "ref_type": "profile_skill",
                "ref_id": str(profile_skill["id"]),
                "label": f"画像技能声明「{_skill_name(skill)}」（用户自评，未经验证）",
            }
        )
    if rec is not None:
        entries.append(
            {
                "ref_type": "gap_recommendation",
                "ref_id": str(rec["id"]),
                "label": (
                    "差距建议："
                    f"{RECOMMENDATION_LABELS.get(str(rec.get('recommendation_kind')), '建议')}"
                    f"（优先级：{PRIORITY_LABELS.get(str(rec.get('priority')), '未说明')}）"
                ),
            }
        )
    for ev in supporting_evidence:
        kind = str(ev.get("evidence_kind") or "")
        note = str(ev.get("note") or ev.get("source_reference") or "").strip()
        detail = None
        if note:
            snippet = _clip(note)
            if kind == "self_declaration":
                detail = f"用户自述：{snippet}"
            elif kind == "external_material":
                detail = f"外部材料引用：{snippet}"
        entries.append(
            {
                "ref_type": "profile_evidence",
                "ref_id": str(ev["id"]),
                "label": f"{EVIDENCE_KIND_LABELS.get(kind, '用户证据')}（可计入支撑）",
                "detail": detail,
            }
        )
    return entries


def _snippet_phrase(item: dict[str, Any], supporting_evidence: list[dict[str, Any]]) -> str:
    for ev in supporting_evidence:
        kind = str(ev.get("evidence_kind") or "")
        note = str(ev.get("note") or ev.get("source_reference") or "").strip()
        if not note:
            continue
        snippet = _clip(note)
        if kind == "self_declaration":
            return (
                f"可引用的用户自述：「{snippet}」（用户自述，未经验证；请确认真实且可对外披露）。"
            )
        if kind == "external_material":
            return f"可引用的外部材料：「{snippet}」（请自行核实材料真实性与可披露性）。"
    return ""


# ---------------------------------------------------------------------------
# Section builders: each returns (title, kind, content) for one gap item.
# ---------------------------------------------------------------------------


def _resume_focus_block(
    *,
    item: dict[str, Any],
    req: dict[str, Any],
    skill: dict[str, Any] | None,
    supporting_evidence: list[dict[str, Any]],
) -> tuple[str, str, str]:
    kind = str(item["item_kind"])
    name = _skill_name(skill)
    req_phrase = _req_phrase(req)
    detail = item.get("detail") or {}
    reason_code = str(detail.get("reason_code") or "")

    if kind == "no_gap":
        t, p = _known_levels_short(item)
        content = (
            f"可考虑在简历中突出技能「{name}」，对应 JD 要求{req_phrase}。"
            f"画像依据：{_levels_phrase(item)}（用户自评/规则评估，非系统验证）；"
            f"{_evidence_phrase(item)}。"
        )
        snippet = _snippet_phrase(item, supporting_evidence)
        if snippet:
            content += snippet
        else:
            content += "写入简历前请补充真实、可核实的项目或成果细节，勿夸大自评等级。"
        return (f"可突出：{name}", BlockKind.EXISTING_CLAIM.value, content)

    if kind == "skill_gap":
        content = (
            f"暂不建议在简历中把「{name}」写为已掌握；JD 要求{req_phrase}要求"
            f"理论 {item.get('required_theory_level')} / "
            f"实践 {item.get('required_practice_level')}，"
            f"你的自评现状为{_levels_phrase(item)}。可先按「技能与证据提升计划」补足后，"
            "再更新简历与求职材料。"
        )
        return (f"暂缓主张：{name}（能力差距）", BlockKind.SUGGESTION.value, content)

    if kind == "evidence_gap":
        canonical = (
            f"你已声明「{name}」，自评{_levels_phrase(item)}，达到该要求门槛，"
            f"但当前{_evidence_phrase(item)}，尚未达到“有至少 1 条可计入支撑证据”的标准。"
            "建议先补充真实、可归属的经历描述或证明材料（项目、课程实践、实习/工作等），"
            "再写入简历；不要使用无法归属或无法核实的材料。"
        )
        return (f"待补证据：{name}", BlockKind.PENDING.value, canonical)

    if kind == "info_unknown":
        if reason_code == "info_unknown_level_missing":
            content = (
                f"你的画像已声明「{name}」，但理论/实践自评等级缺失，"
                f"尚无法判断是否满足 JD 要求{req_phrase}（要求理论 "
                f"{item.get('required_theory_level')} / "
                f"实践 {item.get('required_practice_level')}）。请先在职业画像中补充自评；"
                "信息待补充不等同于能力不足。"
            )
            return (f"待补充自评：{name}", BlockKind.PENDING.value, content)
        content = (
            f"你的画像中尚未声明「{name}」，无法判断是否满足 JD 要求{req_phrase}"
            f"（要求理论 {item.get('required_theory_level')} / "
            f"实践 {item.get('required_practice_level')}）。"
            "请先补充技能声明与自评；信息待补充不等同于能力不足，未确认前不要写入简历。"
        )
        return (f"待补充信息：{name}", BlockKind.PENDING.value, content)

    # requirement_unresolved
    resolution = RESOLUTION_LABELS.get(str(item.get("mapping_resolution_status")), "未匹配")
    content = (
        f"JD 要求{req_phrase}尚未映射到技能目录（映射状态：{resolution}），"
        "因此无法评估你是否具备对应能力。请先回到「技能映射」完成并确认映射，"
        "再重新生成差距分析与求职材料；在此之前不要臆测该要求对应的技能。"
    )
    return (f"待补充映射：{req['name']}", BlockKind.PENDING.value, content)


def _jd_keywords_block(
    *, item: dict[str, Any], req: dict[str, Any], skill: dict[str, Any] | None
) -> tuple[str, str, str]:
    kind = str(item["item_kind"])
    name = _skill_name(skill)
    detail = item.get("detail") or {}
    reason_code = str(detail.get("reason_code") or "")
    supporting, total, _ = _evidence_counts(item)
    title = f"关键词：{req['name']}" + (f" / {name}" if skill is not None else "")

    if kind == "no_gap":
        content = (
            f"覆盖情况：已声明且自评达标（{_levels_phrase(item)}）；"
            f"可计入支撑的证据 {supporting} 条（共 {total} 条）。"
        )
        return (title, BlockKind.EXISTING_CLAIM.value, content)
    if kind == "skill_gap":
        content = (
            f"覆盖情况：能力不足（{_levels_phrase(item)}）；"
            f"可计入支撑的证据 {supporting} 条（共 {total} 条）。"
        )
        return (title, BlockKind.SUGGESTION.value, content)
    if kind == "evidence_gap":
        content = (
            f"覆盖情况：已声明且自评达标（{_levels_phrase(item)}），但证据不足——"
            f"可计入支撑的证据 {supporting} 条（共 {total} 条）。"
        )
        return (title, BlockKind.PENDING.value, content)
    if kind == "info_unknown":
        reason_text = (
            "已声明但缺少自评等级"
            if reason_code == "info_unknown_level_missing"
            else "画像尚未声明该技能"
        )
        content = (
            f"覆盖情况：信息待补充（{reason_text}）；"
            f"要求理论 {item.get('required_theory_level')} / "
            f"实践 {item.get('required_practice_level')}。"
            "未知不等同于不具备。"
        )
        return (title, BlockKind.PENDING.value, content)
    resolution = RESOLUTION_LABELS.get(str(item.get("mapping_resolution_status")), "未匹配")
    content = f"覆盖情况：要求未映射到技能目录（{resolution}），暂无法评估覆盖。"
    return (title, BlockKind.PENDING.value, content)


def _interview_prep_block(
    *, item: dict[str, Any], req: dict[str, Any], skill: dict[str, Any] | None
) -> tuple[str, str, str]:
    kind = str(item["item_kind"])
    name = _skill_name(skill)
    detail = item.get("detail") or {}
    reason_code = str(detail.get("reason_code") or "")
    techs = [str(t) for t in (req.get("technologies") or []) if str(t).strip()]
    tech_text = "、".join(techs[:6]) if techs else "该要求描述中的关键能力"
    description = _clip(str(req.get("description") or ""), 100)
    title = f"面试准备：{req['name']}"
    parts: list[str] = []

    if kind == "no_gap":
        parts.append(
            f"面试问题示例：请结合真实经历说明你如何运用「{name}」满足「{req['name']}」相关工作要求？"
        )
        parts.append(
            f"准备要点：你已声明「{name}」（{_levels_phrase(item)}，用户自评/规则评估，非系统验证），"
            f"{_evidence_phrase(item)}。请准备 1 个真实案例，讲清你的具体职责、做法、结果与复盘；"
            "如自评等级与实际不符，请在面试中如实说明。"
        )
    elif kind == "skill_gap":
        parts.append(
            f"面试问题示例：针对「{req['name']}」，请说明你对该技能的理解、当前水平与补强计划？"
        )
        parts.append(
            f"准备要点：当前{_levels_phrase(item)}，低于岗位门槛。面试前可围绕 {tech_text} "
            "完成一个小练习并记录过程；回答时如实说明当前水平与具体学习/实践计划，不要夸大。"
        )
    elif kind == "evidence_gap":
        parts.append(f"面试问题示例：请举一个体现你「{name}」能力的真实项目或实践案例？")
        parts.append(
            f"准备要点：{_levels_phrase(item)}，但{_evidence_phrase(item)}。"
            "请准备一个可归属到你本人的真实案例（背景、你的职责、如何使用该技能、产出与不足），"
            "勿使用无法核实或不属于你的材料。"
        )
    elif kind == "info_unknown":
        reason_text = (
            "画像已声明但缺少自评等级"
            if reason_code == "info_unknown_level_missing"
            else "画像尚未声明该技能"
        )
        parts.append(f"面试问题示例：你是否具备「{req['name']}」要求的经验？请结合真实经历说明。")
        parts.append(
            f"准备要点：当前信息待补充（{reason_text}），未知不等同于不具备。"
            "请先完成技能声明与自评；面试中按真实情况回答，不要假设自己已掌握。"
        )
    else:
        resolution = RESOLUTION_LABELS.get(str(item.get("mapping_resolution_status")), "未匹配")
        parts.append(f"面试问题示例：你如何理解并满足「{req['name']}」这一岗位要求？")
        parts.append(
            f"准备要点：该要求尚未映射到技能目录（{resolution}）。请先完成技能映射确认，"
            "再据此准备真实案例；在此之前不要臆测对应技能。"
        )

    parts.append(
        "通用回答框架（仅为通用模板，必须替换为你自己的真实经历，不得照搬或编造）：\n"
        f"1. 背景：简述与「{req['name']}」相关的真实场景"
        + (f"（可围绕：{description}）" if description else "")
        + "。\n"
        "2. 你的做法：说明你本人承担的具体职责、使用的技能/工具与关键步骤。\n"
        "3. 结果：给出真实可核实的结果或产出（不确定的数字不要编造）。\n"
        "4. 复盘：说明不足、改进与下一步学习计划。"
    )
    return (title, BlockKind.GENERIC_EXAMPLE.value, "\n".join(parts))


def _improvement_plan_block(
    *,
    item: dict[str, Any],
    req: dict[str, Any],
    skill: dict[str, Any] | None,
    rec: dict[str, Any] | None,
) -> tuple[str, str, str]:
    kind = str(item["item_kind"])
    name = _skill_name(skill)
    req_phrase = _req_phrase(req)
    detail = item.get("detail") or {}
    reason_code = str(detail.get("reason_code") or "")
    priority = PRIORITY_LABELS.get(str(rec.get("priority")), "未说明") if rec else "未说明"
    supporting, total, _ = _evidence_counts(item)
    techs = [str(t) for t in (req.get("technologies") or []) if str(t).strip()]
    tech_text = "、".join(techs[:6]) if techs else "岗位相关技术栈"
    description = _clip(str(req.get("description") or ""), 100)
    title = f"提升计划：{name if skill is not None else req['name']}"

    if kind == "no_gap":
        content = (
            "建议（保持优势）：\n"
            f"1. 为「{name}」整理 1 个可对外展示的真实案例或证据，确认可归属到本人。\n"
            f"2. 核实现有证据与自评是否仍准确（{_levels_phrase(item)}；"
            f"{_evidence_phrase(item)}）。\n"
            "3. 如实际水平或证据有变化，请更新职业画像并重新生成差距分析与求职材料。"
        )
        return (title, BlockKind.SUGGESTION.value, content)

    if kind == "skill_gap":
        content = (
            f"优先级：{priority}\n"
            f"1. 对照 JD 要求{req_phrase}，学习知识要点"
            + (f"：{description}" if description else "")
            + "。\n"
            f"2. 围绕 {tech_text} 完成一个小而完整的实践练习，记录过程与产出。\n"
            "3. 将真实、可归属的经历补充为证据，并更新画像中的技能声明与自评等级。\n"
            f"4. 完成条件：自评达到要求（理论 {item.get('required_theory_level')} / "
            f"实践 {item.get('required_practice_level')}）且有可计入支撑的证据；"
            "随后重新生成差距分析与求职材料。\n"
            f"（当前：{_levels_phrase(item)}；{_evidence_phrase(item)}。）"
        )
        return (title, BlockKind.SUGGESTION.value, content)

    if kind == "evidence_gap":
        content = (
            f"优先级：{priority}\n"
            f"1. 为「{name}」补充真实、可归属的证据（项目贡献、实习/工作、课程实践或外部材料），"
            "写清你的具体职责与产出。\n"
            "2. 确保证据支持角色为「主要支撑」，且内容真实、可归属到本人。\n"
            "3. 更新职业画像并重新生成差距分析与求职材料。\n"
            f"完成条件：至少 1 条可计入支撑的证据（当前 {supporting} 条，共 {total} 条）。"
        )
        return (title, BlockKind.SUGGESTION.value, content)

    if kind == "info_unknown":
        if reason_code == "info_unknown_level_missing":
            step = f"1. 在职业画像中为「{name}」补充理论/实践自评等级（当前缺少自评等级）。"
        else:
            step = f"1. 在职业画像中新增技能声明「{name}」并填写理论/实践自评等级。"
        content = (
            f"优先级：{priority}\n"
            f"{step}\n"
            "2. 如有真实经历，请同时补充对应证据；信息未知不等同于能力不足。\n"
            "3. 确认职业画像后重新生成差距分析与求职材料。\n"
            "完成条件：画像中该技能具备有效自评并已确认。"
        )
        return (title, BlockKind.SUGGESTION.value, content)

    resolution = RESOLUTION_LABELS.get(str(item.get("mapping_resolution_status")), "未匹配")
    content = (
        f"优先级：{priority}\n"
        f"1. 回到「技能映射」，为 JD 要求{req_phrase}确认对应技能（当前状态：{resolution}）。\n"
        "2. 如技能目录中没有合适技能，可先创建用户技能，再重新生成并确认映射。\n"
        "3. 重新生成并确认差距分析后，再回到本页生成求职材料。"
    )
    return (title, BlockKind.SUGGESTION.value, content)


def _block(
    *,
    block_id: str,
    section: str,
    title: str,
    kind: str,
    content: str,
    provenance: list[dict[str, Any]],
    evidence_summary: dict[str, Any] | None,
) -> dict[str, Any]:
    title = _clip(title, MAX_BLOCK_TITLE_LENGTH)
    if len(content) > MAX_BLOCK_CONTENT_LENGTH:
        content = content[:MAX_BLOCK_CONTENT_LENGTH]
    if not content.strip():
        raise ValueError("generated block content is blank")
    if kind not in GENERATED_BLOCK_KINDS:
        raise ValueError("generated block kind invalid")
    return {
        "block_id": block_id,
        "section": section,
        "kind": kind,
        "origin_kind": kind,
        "title": title,
        "generated_content": content,
        "content": content,
        "provenance": provenance,
        "evidence_summary": evidence_summary,
        "edited": False,
        "edited_at": None,
    }


def build_sections(context: dict[str, Any]) -> dict[str, Any]:
    """Build the deterministic sections document for a Career Pack.

    `context` keys:
      gap_analysis_id, gap_version,
      requirements: {id: {...}}, skills: {id: {...}},
      items: [ordered gap item dicts],
      recommendations: {item_id: {...}},
      profile_skills: {profile_skill_id: {...}},
      supporting_evidence: {item_id: [evidence dicts with counts_as_capability_support]},
    """
    gap_analysis_id = str(context["gap_analysis_id"])
    gap_version = int(context["gap_version"])
    requirements: dict[str, dict[str, Any]] = context["requirements"]
    skills: dict[str, dict[str, Any]] = context["skills"]
    items: list[dict[str, Any]] = context["items"]
    recommendations: dict[str, dict[str, Any]] = context["recommendations"]
    profile_skills: dict[str, dict[str, Any]] = context["profile_skills"]
    supporting_by_item: dict[str, list[dict[str, Any]]] = context["supporting_evidence"]

    if not items:
        raise ValueError("gap analysis has no items")

    section_blocks: dict[str, list[dict[str, Any]]] = {code: [] for code in SECTION_ORDER}
    item_kind_counts: dict[str, int] = {}
    per_item_kind_counts: list[dict[str, Any]] = []

    for idx, item in enumerate(items, start=1):
        req = requirements.get(str(item["requirement_id"]))
        if req is None:
            raise ValueError("gap item references a missing requirement")
        skill = skills.get(str(item["target_skill_id"])) if item.get("target_skill_id") else None
        profile_skill = (
            profile_skills.get(str(item["profile_skill_id"]))
            if item.get("profile_skill_id")
            else None
        )
        rec = recommendations.get(str(item["id"]))
        supporting = supporting_by_item.get(str(item["id"]), [])
        item_kind = str(item["item_kind"])
        item_kind_counts[item_kind] = item_kind_counts.get(item_kind, 0) + 1
        if item_kind != "no_gap" and rec is None:
            raise ValueError("gap item is missing its recommendation")

        provenance = _base_provenance(
            gap_analysis_id=gap_analysis_id,
            gap_version=gap_version,
            item=item,
            req=req,
            skill=skill,
            profile_skill=profile_skill,
            rec=rec,
            supporting_evidence=supporting,
        )
        ev_summary = _evidence_summary_dto(item)

        rf_title, rf_kind, rf_content = _resume_focus_block(
            item=item, req=req, skill=skill, supporting_evidence=supporting
        )
        kw_title, kw_kind, kw_content = _jd_keywords_block(item=item, req=req, skill=skill)
        ip_title, ip_kind, ip_content = _interview_prep_block(item=item, req=req, skill=skill)
        pl_title, pl_kind, pl_content = _improvement_plan_block(
            item=item, req=req, skill=skill, rec=rec
        )

        builders = (
            (SectionCode.RESUME_FOCUS.value, rf_title, rf_kind, rf_content),
            (SectionCode.JD_KEYWORDS.value, kw_title, kw_kind, kw_content),
            (SectionCode.INTERVIEW_PREP.value, ip_title, ip_kind, ip_content),
            (SectionCode.IMPROVEMENT_PLAN.value, pl_title, pl_kind, pl_content),
        )
        for section, title, kind, content in builders:
            block_id = f"{SECTION_BLOCK_PREFIX[section]}-{idx:03d}"
            section_blocks[section].append(
                _block(
                    block_id=block_id,
                    section=section,
                    title=title,
                    kind=kind,
                    content=content,
                    provenance=provenance,
                    evidence_summary=ev_summary,
                )
            )
        per_item_kind_counts.append({"block_index": idx, "item_kind": item_kind})

    sections = [
        {
            "code": code,
            "title": SECTION_TITLES[code],
            "blocks": section_blocks[code],
        }
        for code in SECTION_ORDER
    ]
    return {
        "schema_version": context["sections_schema_version"],
        "item_kind_counts": item_kind_counts,
        "sections": sections,
    }


def block_kind_label(kind: str) -> str:
    return BLOCK_KIND_LABELS.get(kind, kind)


__all__ = [
    "build_sections",
    "block_kind_label",
    "BLOCK_KIND_LABELS",
    "IMPORTANCE_LABELS",
    "ITEM_KIND_LABELS",
    "PRIORITY_LABELS",
    "RECOMMENDATION_LABELS",
    "REQUIREMENT_TYPE_LABELS",
    "RESOLUTION_LABELS",
    "CareerPackStatus",
]
