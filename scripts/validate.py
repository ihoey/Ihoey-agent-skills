#!/usr/bin/env python3
"""Zero-dependency validator for the unified Agent Skills repository."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEBAB_CASE_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REL_LINK_RE = re.compile(r"\[[^\]]+\]\((\./[^)#\s]+)")
SECRET_PATTERNS = [
    (re.compile(r"ghp_[A-Za-z0-9]{20,}"), "GitHub personal access token"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "GitHub fine-grained token"),
    (re.compile(r"sk-[A-Za-z0-9]{20,}"), "API secret key (sk-...)"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key ID"),
]
HARDCODED_HOME_RE = re.compile(r"(?:/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+)")
MAX_RECOMMENDED_LINES = 300


def parse_frontmatter(text: str) -> dict[str, str] | None:
    """Extract top-level scalar/folded fields from YAML frontmatter."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None

    data: dict[str, str] = {}
    current_key: str | None = None
    buf: list[str] = []

    def flush() -> None:
        if current_key is not None:
            data[current_key] = " ".join(buf).strip()

    for line in lines[1:end_idx]:
        if re.match(r"^[A-Za-z0-9_-]+\s*:", line):
            flush()
            key, val = line.split(":", 1)
            current_key = key.strip()
            val = val.strip()
            if val in (">-", "|", ">", "|-"):
                buf = []
            else:
                buf = [val.strip("\"'")] if val else []
        elif current_key is not None and (line.startswith(" ") or line.startswith("\t")):
            buf.append(line.strip())
    flush()
    return data


def validate_json_file(path: Path, errors: list[str]) -> dict | None:
    """Validate that a JSON file exists and parses cleanly."""
    if not path.exists():
        errors.append(f"Missing required JSON file: {path.relative_to(ROOT)}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in {path.relative_to(ROOT)}: {exc}")
        return None


def validate_skill_dir(
    skill_dir: Path,
    category: str,
    seen_names: dict[str, Path],
    vendor_sources: dict,
    errors: list[str],
    warnings: list[str],
) -> None:
    """Validate a single skill directory."""
    rel_dir = skill_dir.relative_to(ROOT)
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"{rel_dir}: missing SKILL.md")
        return

    content = skill_md.read_text(encoding="utf-8")
    fm = parse_frontmatter(content)
    if fm is None:
        errors.append(f"{rel_dir}/SKILL.md: missing or unclosed YAML frontmatter (---)")
        return

    name = fm.get("name", "")
    desc = fm.get("description", "")
    if not name:
        errors.append(f"{rel_dir}/SKILL.md: frontmatter missing 'name'")
    if not desc:
        errors.append(f"{rel_dir}/SKILL.md: frontmatter missing 'description'")

    is_template = skill_dir.name == "_template"
    if not is_template and name:
        if not KEBAB_CASE_RE.match(name):
            errors.append(f"{rel_dir}/SKILL.md: 'name' ({name!r}) must be lowercase kebab-case")
        if name != skill_dir.name:
            errors.append(
                f"{rel_dir}/SKILL.md: 'name' ({name!r}) must match directory name ({skill_dir.name!r})"
            )
        if name in seen_names:
            prev = seen_names[name].relative_to(ROOT)
            errors.append(f"Duplicate skill name {name!r}: {rel_dir} conflicts with {prev}")
        else:
            seen_names[name] = skill_dir

    # Check relative links inside SKILL.md
    for match in REL_LINK_RE.finditer(content):
        target = (skill_dir / match.group(1)).resolve()
        if not target.exists():
            errors.append(f"{rel_dir}/SKILL.md: broken relative link {match.group(1)!r}")

    # Check shell script permissions
    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for sh in scripts_dir.glob("*.sh"):
            if not os.access(sh, os.X_OK):
                errors.append(f"{sh.relative_to(ROOT)}: shell script is not executable (chmod +x)")

    # Line count warning
    line_count = len(content.splitlines())
    if line_count > MAX_RECOMMENDED_LINES:
        warnings.append(
            f"{rel_dir}/SKILL.md: {line_count} lines (> {MAX_RECOMMENDED_LINES}); consider splitting into references/"
        )

    # Vendor provenance warning
    if category == "vendor" and skill_dir.name not in vendor_sources:
        warnings.append(
            f"{rel_dir}: not recorded in skills/vendor/SOURCES.json"
        )

    # Security / portability scan
    for pattern, label in SECRET_PATTERNS:
        if pattern.search(content):
            errors.append(f"{rel_dir}/SKILL.md: potential secret detected ({label})")
    if HARDCODED_HOME_RE.search(content):
        warnings.append(f"{rel_dir}/SKILL.md: contains hardcoded user home path; prefer '~/' or relative paths")


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    validate_json_file(ROOT / "skills.json", errors)
    sources_data = validate_json_file(ROOT / "skills/vendor/SOURCES.json", errors) or {}
    vendor_sources = sources_data.get("skills", {}) if isinstance(sources_data, dict) else {}

    seen_names: dict[str, Path] = {}
    skill_count = 0

    for category in ("custom", "vendor"):
        cat_dir = ROOT / "skills" / category
        if not cat_dir.is_dir():
            errors.append(f"Missing category directory: {cat_dir.relative_to(ROOT)}")
            continue
        for entry in sorted(cat_dir.iterdir()):
            if not entry.is_dir() or entry.name.startswith("."):
                continue
            skill_count += 1
            validate_skill_dir(entry, category, seen_names, vendor_sources, errors, warnings)

    for w in warnings:
        print(f"[WARN] {w}")
    for e in errors:
        print(f"[ERROR] {e}", file=sys.stderr)

    print(f"Checked {skill_count} skill directory(ies): {len(errors)} error(s), {len(warnings)} warning(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
