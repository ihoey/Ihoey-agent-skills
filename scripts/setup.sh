#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=false
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    -h|--help)
      echo "Usage: $0 [--dry-run]"
      echo "Idempotently register this repository's custom and vendor skill directories in ~/.gemini/config/skills.json."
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

python3 - "$REPO_ROOT" "$TARGET_FILE" "$DRY_RUN" <<'PY'
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

repo_root = Path(sys.argv[1]).resolve()
target_file = Path(sys.argv[2])
dry_run = sys.argv[3] == "true"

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
existing_paths = {e.get("path") for e in entries if isinstance(e, dict)}

added = []
for item in desired_entries:
    if item["path"] not in existing_paths:
        entries.append(item)
        added.append(item["path"])

rendered = json.dumps(config, indent=2, ensure_ascii=False) + "\n"

if dry_run:
    print(f"[DRY-RUN] Target: {target_file}")
    print(f"[DRY-RUN] Entries to add: {added if added else 'none (already configured)'}")
    print("--- Resulting skills.json ---")
    print(rendered, end="")
    sys.exit(0)

target_file.parent.mkdir(parents=True, exist_ok=True)
if target_file.exists() and added:
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = target_file.with_name(f"skills.json.bak.{ts}")
    shutil.copy2(target_file, backup)
    print(f"Backed up existing config to {backup}")

target_file.write_text(rendered, encoding="utf-8")
if added:
    print(f"Updated {target_file} with entries: {added}")
else:
    print(f"No changes needed; {target_file} already contains all entries.")
PY
