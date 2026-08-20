#!/usr/bin/env python3
"""Run a lightweight structural preflight on a Markdown interpretation report."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Optional


CONCEPTS = {
    "positioning": ("题目定位", "结论先行", "一句话实质"),
    "task_chain": ("任务链", "总任务链"),
    "subproblems": ("小问规格", "逐问拆解", "问题 1", "问题1"),
    "attachments": ("附件审计", "附件和模板审计", "附件数据审计", "数据与附件审计", "数据审计", "材料清点"),
    "constraints": ("约束", "歧义", "假设台账"),
    "models": ("主模型", "模型蓝图", "模型与接口", "模型与跨问接口", "建模路线"),
    "validation": ("验证", "敏感性", "验收"),
    "delivery": ("交付", "结果接口", "论文接口"),
}

EVIDENCE_TAGS = (
    "[题面事实]",
    "[附件事实]",
    "[必要推论]",
    "[主解释]",
    "[可检验假设]",
    "[备选解释]",
    "[待计算]",
    "[原题明确]",
    "[必然推论]",
    "[建议口径]",
    "[待验证假设]",
)

PLACEHOLDER_PATTERNS = (
    r"\{\{[^{}]+\}\}",
    r"【填写[^】]*】",
    r"\[TODO(?::[^\]]*)?\]",
)


def normalize(text: str) -> str:
    return re.sub(r"\s+", "", text).lower()


def contains_any(text: str, terms: tuple[str, ...]) -> bool:
    compact = normalize(text)
    return any(normalize(term) in compact for term in terms)


def markdown_headings(text: str) -> list[tuple[int, int, str]]:
    headings = []
    for match in re.finditer(r"(?m)^(#{1,6})\s+(.+?)\s*$", text):
        headings.append((match.start(), len(match.group(1)), match.group(2)))
    return headings


def heading_contains_any(headings: list[tuple[int, int, str]], terms: tuple[str, ...]) -> bool:
    return any(contains_any(title, terms) for _, _, title in headings)


def subproblem_sections(text: str, headings: list[tuple[int, int, str]]) -> dict[int, str]:
    sections = {}
    for index, (start, level, title) in enumerate(headings):
        match = re.match(r"^(?:问题|q)\s*([1-9]\d*)", title.strip(), flags=re.IGNORECASE)
        if not match:
            continue
        number = int(match.group(1))
        end = len(text)
        for next_start, next_level, _ in headings[index + 1 :]:
            if next_level <= level:
                end = next_start
                break
        sections[number] = text[start:end]
    return sections


def inspect(path: Path, expected_subproblems: Optional[int]) -> dict:
    text = path.read_text(encoding="utf-8")
    headings = markdown_headings(text)
    concept_results = {name: heading_contains_any(headings, terms) for name, terms in CONCEPTS.items()}
    sections = subproblem_sections(text, headings)
    subproblems = sorted(sections)
    placeholders = []
    for pattern in PLACEHOLDER_PATTERNS:
        placeholders.extend(re.findall(pattern, text, flags=re.IGNORECASE))
    tags = [tag for tag in EVIDENCE_TAGS if tag in text]
    errors = []
    warnings = []
    for name, present in concept_results.items():
        if not present:
            errors.append(f"missing concept: {name}")
    if expected_subproblems is not None:
        missing = [number for number in range(1, expected_subproblems + 1) if number not in subproblems]
        if missing:
            errors.append("missing subproblems: " + ", ".join(map(str, missing)))
    required_subproblem_fields = {
        "input": ("输入", "可用输入"),
        "output": ("输出", "待求"),
        "constraints": ("约束",),
        "validation": ("验证", "验收"),
        "delivery": ("交付", "结果表", "文件名", "模板"),
    }
    incomplete_sections = {}
    for number, section in sections.items():
        missing_fields = [
            name for name, terms in required_subproblem_fields.items() if not contains_any(section, terms)
        ]
        if missing_fields:
            incomplete_sections[str(number)] = missing_fields
            errors.append(f"subproblem {number} missing fields: {', '.join(missing_fields)}")
    if placeholders:
        errors.append(f"unfinished placeholders: {len(placeholders)}")
    if len(tags) < 3:
        warnings.append("fewer than three evidence-label types detected")
    if len(text) < 1500:
        warnings.append("report is unusually short for a full interpretation")
    return {
        "file": str(path.resolve()),
        "pass": not errors,
        "concepts": concept_results,
        "detected_subproblems": subproblems,
        "subproblem_field_gaps": incomplete_sections,
        "evidence_tags": tags,
        "placeholder_count": len(placeholders),
        "errors": errors,
        "warnings": warnings + ["structural preflight only; source-grounded semantic review is still required"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="Markdown interpretation report")
    parser.add_argument("--expected-subproblems", type=int)
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args()
    if not args.report.is_file():
        parser.error(f"not a file: {args.report}")
    result = inspect(args.report, args.expected_subproblems)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
