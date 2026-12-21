"""Career Pack Markdown renderer (MVP CP-05).

Default `source_mode="external"` is a minimal-disclosure export: readable
source labels only, no internal UUIDs, no owner identifiers, no raw JD text and
no evidence note text. `source_mode="internal"` adds block ids and internal
reference ids for the owner's own preview; `include_evidence_notes=True`
additionally appends the user's evidence excerpts.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from app.domain.career_pack.content import BLOCK_KIND_LABELS

_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MD_SPECIAL_RE = re.compile(r"([\\`*_{}\[\]()<>#|])")


def _clean(text: object) -> str:
    """Strip control characters that could corrupt Markdown output."""
    return _CTRL_RE.sub("", "" if text is None else str(text))


def _md_inline(text: object) -> str:
    """Single-line Markdown-safe label for headings / metadata lines."""
    one_line = re.sub(r"\s+", " ", _clean(text)).strip()
    return _MD_SPECIAL_RE.sub(r"\\\1", one_line)


STATUS_LABELS: dict[str, str] = {
    "draft": "草稿",
    "confirmed": "已确认",
    "superseded": "已被新版本替代",
}

_NOTICE = (
    "本材料由职业画像（用户自述与自评）、JD 结构化要求、技能映射与差距分析确定性整理而成，"
    "未经外部验证，不代表真实能力认证。对外使用前请逐条核实真实性、准确性与可披露性；"
    "通用模板与建议部分请替换为你的真实经历，不要编造项目、成果、年限或数值。"
)


def _fmt_dt(value: datetime | None) -> str:
    if value is None:
        return "未确认"
    return value.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


def _source_line(block: dict[str, Any], *, internal: bool, include_evidence_notes: bool) -> str:
    provenance: list[dict[str, Any]] = block.get("provenance") or []
    readable: list[str] = []
    refs: list[str] = []
    notes: list[str] = []
    for entry in provenance:
        ref_type = str(entry.get("ref_type"))
        if ref_type == "profile_evidence":
            if include_evidence_notes and entry.get("detail"):
                notes.append(str(entry["detail"]))
            readable.append(str(entry.get("label") or "用户证据"))
            if internal:
                refs.append(f"{ref_type}={entry.get('ref_id')}")
            continue
        label = str(entry.get("label") or "").strip()
        if label:
            readable.append(label)
        if internal:
            refs.append(f"{ref_type}={entry.get('ref_id')}")
    # De-duplicate readable labels while preserving order.
    seen: set[str] = set()
    ordered: list[str] = []
    for label in readable:
        if label not in seen:
            seen.add(label)
            ordered.append(label)
    lines: list[str] = []
    if ordered:
        lines.append("> 来源摘要：" + "；".join(ordered) + "。")
    if internal:
        lines.append(f"> 内部引用（勿外发）：block_id={block.get('block_id')}；" + "；".join(refs))
    for note in notes:
        lines.append(f"> 证据原文（用户自述/材料摘录，未验证）：{note}")
    return "\n".join(lines)


def render_markdown(
    *,
    pack: dict[str, Any],
    sections_doc: dict[str, Any],
    source_mode: str = "external",
    include_evidence_notes: bool = False,
) -> str:
    internal = source_mode == "internal"
    lines: list[str] = []
    lines.append(f"# 求职材料包（Career Pack） v{pack['version']}")
    lines.append("")
    job_title = _md_inline(pack.get("job_title") or "")
    if job_title:
        lines.append(f"> 目标岗位：{job_title}")
        lines.append("")
    status_label = STATUS_LABELS.get(str(pack["status"]), str(pack["status"]))
    lines.append(f"> 状态：{status_label}（确认时间：{_fmt_dt(pack.get('confirmed_at'))}）")
    lines.append(
        f"> 模板版本：{pack['template_version']}；规则版本：{pack['rule_version']}；"
        f"输入指纹：{pack['input_fingerprint']}"
    )
    lines.append(f"> 生成时间：{_fmt_dt(pack.get('created_at'))}")
    lines.append(
        "> 导出模式："
        + ("内部预览（含内部引用 ID，请勿直接外发）" if internal else "外发版（最小披露）")
        + f"；证据原文：{'包含' if include_evidence_notes else '不包含'}"
    )
    lines.append("")
    lines.append(f"> 注意事项：{_NOTICE}")
    lines.append("")
    sections = sections_doc.get("sections") or []
    for s_idx, section in enumerate(sections, start=1):
        lines.append(f"## {s_idx}. {_md_inline(section['title'])}")
        lines.append("")
        blocks = section.get("blocks") or []
        for b_idx, block in enumerate(blocks, start=1):
            kind_label = BLOCK_KIND_LABELS.get(str(block["kind"]), str(block["kind"]))
            lines.append(f"### {s_idx}.{b_idx} {_md_inline(block['title'])}（{kind_label}）")
            lines.append("")
            lines.append(_clean(block["content"]).strip())
            lines.append("")
            if block.get("edited"):
                lines.append("> 说明：本要点已被用户编辑，未经系统或外部验证，请自行核实。")
            source = _source_line(
                block, internal=internal, include_evidence_notes=include_evidence_notes
            )
            if source:
                lines.append(source)
            lines.append("")
    lines.append("---")
    lines.append("")
    if internal:
        lines.append(
            "*导出说明：本文件仅包含当前已确认版本，含内部引用 ID/证据原文，"
            "仅供本人核对，请勿直接外发。*"
        )
    else:
        lines.append(
            "*导出说明：本文件仅包含当前已确认版本；默认外发版不包含原始 JD 全文、原始证据原文、"
            "内部 UUID、owner 标识或密钥。*"
        )
    lines.append("")
    return "\n".join(lines)
