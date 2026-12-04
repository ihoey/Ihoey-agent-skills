#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=false
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    -h|--help)
      echo "Usage: $0 [--dry-run]"
      echo "Register skills for Gemini and link the same skill directories into ~/.agents/skills for Codex."
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 1
      ;;
  esac
done

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_DIR="${HOME}/.gemini/config"
TARGET_FILE="${TARGET_DIR}/skills.json"
CODEX_SKILLS_DIR="${HOME}/.agents/skills"

python3 - "$REPO_ROOT" "$TARGET_FILE" "$CODEX_SKILLS_DIR" "$DRY_RUN" <<'PY'
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

repo_root = Path(sys.argv[1]).resolve()
target_file = Path(sys.argv[2])
codex_skills_dir = Path(sys.argv[3])
dry_run = sys.argv[4] == "true"

home = Path.home().resolve()
def to_portable(p: Path) -> str:
    try:
        rel = p.relative_to(home)
        return f"~/{rel.as_posix()}"
    except ValueError:
        return str(p)

desired_entries = [
    {"path": to_portable(repo_root / "skills" / "custom"), "exclude": ["_template"]},
    {"path": to_portable(repo_root / "skills" / "vendor")},
]

if target_file.exists():
    config = json.loads(target_file.read_text(encoding="utf-8"))
else:
    config = {}

entries = config.setdefault("entries", [])
if not isinstance(entries, list):
    raise SystemExit(f"Expected 'entries' to be a list in {target_file}")
existing_paths = {e.get("path") for e in entries if isinstance(e, dict)}

added = []
for item in desired_entries:
    if item["path"] not in existing_paths:
        entries.append(item)
        added.append(item["path"])

rendered = json.dumps(config, indent=2, ensure_ascii=False) + "\n"

skill_dirs = [
    skill_dir
    for category in ("custom", "vendor")
    for skill_dir in sorted((repo_root / "skills" / category).iterdir())
    if skill_dir.is_dir() and skill_dir.name != "_template" and (skill_dir / "SKILL.md").is_file()
]
links_to_add = []
conflicts = []
for skill_dir in skill_dirs:
    link = codex_skills_dir / skill_dir.name
    if link.is_symlink() and link.resolve() == skill_dir:
        continue
    if link.exists() or link.is_symlink():
        conflicts.append(str(link))
    else:
        links_to_add.append((link, skill_dir))

if conflicts:
    raise SystemExit("Codex skill path already exists; resolve before installing: " + ", ".join(conflicts))

if dry_run:
    print(f"[DRY-RUN] Gemini target: {target_file}")
    print(f"[DRY-RUN] Entries to add: {added if added else 'none (already configured)'}")
    print(f"[DRY-RUN] Codex links to add: {[str(link) for link, _ in links_to_add] or 'none (already linked)'}")
    print("--- Resulting skills.json ---")
    print(rendered, end="")
    sys.exit(0)

if added:
    target_file.parent.mkdir(parents=True, exist_ok=True)
    if target_file.exists():
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = target_file.with_name(f"skills.json.bak.{ts}")
        shutil.copy2(target_file, backup)
        print(f"Backed up existing config to {backup}")
    target_file.write_text(rendered, encoding="utf-8")
    print(f"Updated {target_file} with entries: {added}")
else:
    print(f"No changes needed; {target_file} already contains all entries.")

if links_to_add:
    codex_skills_dir.mkdir(parents=True, exist_ok=True)
    for link, skill_dir in links_to_add:
        link.symlink_to(skill_dir, target_is_directory=True)
        print(f"Linked {link} -> {skill_dir}")
else:
    print(f"No changes needed; Codex skills are already linked in {codex_skills_dir}.")
PY
