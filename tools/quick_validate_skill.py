#!/usr/bin/env python3
"""Validate the repository's Skill metadata and links using the official rules."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml


MAX_SKILL_NAME_LENGTH = 64


def validate_skill(skill_path: Path) -> tuple[bool, str]:
    skill_md = skill_path / "SKILL.md"
    if not skill_md.exists():
        return False, "SKILL.md not found"

    content = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
    if not match:
        return False, "invalid or missing YAML frontmatter"
    try:
        frontmatter = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        return False, f"invalid YAML frontmatter: {exc}"
    if not isinstance(frontmatter, dict):
        return False, "frontmatter must be a mapping"
    if set(frontmatter) != {"name", "description"}:
        return False, "frontmatter must contain only name and description"

    name = frontmatter["name"]
    description = frontmatter["description"]
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        return False, "name must be normalized hyphen-case"
    if len(name) > MAX_SKILL_NAME_LENGTH:
        return False, "name exceeds 64 characters"
    if skill_path.name != name:
        return False, "Skill directory name must match frontmatter name"
    if not isinstance(description, str) or not description.strip() or len(description) > 1024:
        return False, "description must be a non-empty string of at most 1024 characters"
    if "<" in description or ">" in description:
        return False, "description cannot contain angle brackets"

    if len(content.splitlines()) >= 500:
        return False, "SKILL.md must stay below 500 lines"
    if re.search(r"\bTODO\b|\[TODO", content, re.IGNORECASE):
        return False, "SKILL.md contains unresolved TODO"

    for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", content):
        clean = target.split("#", 1)[0]
        if clean and "://" not in clean and not (skill_path / clean).exists():
            return False, f"broken relative link: {target}"

    metadata = skill_path / "agents" / "openai.yaml"
    if not metadata.exists():
        return False, "agents/openai.yaml not found"
    interface = yaml.safe_load(metadata.read_text(encoding="utf-8"))
    prompt = interface.get("interface", {}).get("default_prompt", "")
    if f"${name}" not in prompt:
        return False, "default_prompt must explicitly mention the Skill name"
    return True, "Skill is valid!"


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: quick_validate_skill.py <skill-directory>")
        return 2
    valid, message = validate_skill(Path(sys.argv[1]))
    print(message)
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
