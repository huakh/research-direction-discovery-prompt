#!/usr/bin/env python3
"""Check that the standalone prompt and installable Skill share core protocol semantics."""

from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROMPT = ROOT / "prompts" / "research-direction-discovery.zh-CN.md"
SKILL = ROOT / "skills" / "research-frontier-discovery"
REFERENCES = SKILL / "references"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def uppercase_tokens(text: str) -> set[str]:
    return set(re.findall(r"(?<![A-Za-z0-9_])[A-Z][A-Z0-9_]{2,}(?![A-Za-z0-9_])", text))


def main() -> int:
    errors: list[str] = []
    prompt_text = read(PROMPT)
    skill_text = read(SKILL / "SKILL.md")
    reference_files = sorted(REFERENCES.glob("*.md"))
    reference_text = "\n".join(read(path) for path in reference_files)

    required_references = {
        "innovation-guardrails.md",
        "workflow.md",
        "evidence-and-search.md",
        "verdicts-and-gates.md",
        "roles-and-degradation.md",
        "artifact-contracts.md",
    }
    found_references = {path.name for path in reference_files}
    missing_references = required_references - found_references
    if missing_references:
        errors.append(f"missing references: {sorted(missing_references)}")

    for name in required_references:
        if f"references/{name}" not in skill_text:
            errors.append(f"SKILL.md does not link {name}")

    prompt_tokens = uppercase_tokens(prompt_text)
    protocol_tokens = uppercase_tokens(reference_text)
    missing_tokens = sorted(prompt_tokens - protocol_tokens)
    if missing_tokens:
        errors.append(f"prompt enums missing from references: {missing_tokens}")

    core_markers = {
        "有限占位原则": "有限占位",
        "粒度守恒原则": "粒度守恒",
        "前沿下钻原则": "前沿下钻",
        "six-layer model": "Direction → Problem → Claim → Mechanism → Setting → Evidence boundary",
        "checkpoint A": "检查点 A",
        "checkpoint B": "检查点 B",
        "checkpoint C": "检查点 C",
        "checkpoint D": "检查点 D",
        "five-axis gate": "OCCUPANCY / RESOLUTION / FRONTIER VALUE / CONTRIBUTION / FEASIBLE",
        "deep-check budget": "最多 6 个",
        "continuation global budget": "全局最多 4 个",
        "lineage depth": "最大深度为 1",
        "no proven novelty": "PROVEN NOVEL",
        "direction closure": "DIRECTION_CLOSED_WITHIN_SCOPE",
    }
    combined = skill_text + "\n" + reference_text
    for label, marker in core_markers.items():
        if marker not in prompt_text:
            errors.append(f"standalone prompt missing core marker: {label}")
        if marker not in combined:
            errors.append(f"Skill protocol missing core marker: {label}")

    stage_count_prompt = len(re.findall(r"^## 阶段[一二三四五六七]", prompt_text, re.MULTILINE))
    stage_count_skill = len(
        re.findall(r"^### (?:检查点 D 与)?阶段[一二三四五六七]", reference_text, re.MULTILINE)
    )
    if stage_count_prompt != 7 or stage_count_skill != 7:
        errors.append(
            f"expected seven stages in both surfaces; prompt={stage_count_prompt}, skill={stage_count_skill}"
        )

    if re.search(r"\bTODO\b|\[TODO", skill_text + reference_text, re.IGNORECASE):
        errors.append("unresolved TODO in Skill package")

    if errors:
        print("Protocol parity check failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(
        "Protocol parity check passed: "
        f"{len(prompt_tokens)} prompt enums covered, 7 stages matched, "
        f"{len(required_references)} references linked."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
