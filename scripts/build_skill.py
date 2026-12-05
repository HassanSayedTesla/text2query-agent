"""Build the marketplace ZIP for the MongoDB Query Assistant skill."""

from __future__ import annotations

import argparse
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skill" / "mongodb_query_assistant"
DEFAULT_OUTPUT = ROOT / "dist" / "mongodb_query_assistant.zip"

MAX_SCRIPT_BYTES = 20 * 1024
EXCLUDED_DIRS = {"__pycache__", ".git", ".pytest_cache", ".ruff_cache"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}
EXCLUDED_NAMES = {".DS_Store"}


def _frontmatter(skill_md: Path) -> dict[str, str]:
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        raise SystemExit(f"{skill_md} is missing YAML frontmatter.")
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        key, separator, value = line.partition(":")
        if separator and value.strip():
            fields[key.strip()] = value.strip()
    return fields


def _files() -> list[Path]:
    files: list[Path] = []
    for path in sorted(SKILL_DIR.rglob("*")):
        if not path.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if path.suffix in EXCLUDED_SUFFIXES or path.name in EXCLUDED_NAMES:
            continue
        files.append(path)
    return files


def build(output: Path) -> Path:
    skill_md = SKILL_DIR / "SKILL.md"
    if not skill_md.is_file():
        raise SystemExit(f"Missing {skill_md}")

    fields = _frontmatter(skill_md)
    for required in ("name", "description"):
        if required not in fields:
            raise SystemExit(f"SKILL.md frontmatter is missing '{required}'.")

    files = _files()
    for path in files:
        if path.suffix == ".py" and path.stat().st_size > MAX_SCRIPT_BYTES:
            raise SystemExit(f"{path} is larger than 20 KB; split it up.")

    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, Path(SKILL_DIR.name) / path.relative_to(SKILL_DIR))
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    output = build(args.output)
    size = output.stat().st_size
    print(f"Built {output} ({size / 1024:.1f} KiB, {len(_files())} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
