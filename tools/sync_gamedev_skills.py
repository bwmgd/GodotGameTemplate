#!/usr/bin/env python3
"""Sync the curated subset of awesome-gamedev-agent-skills into GodotGameTemplate plugins."""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

UPSTREAM_REPO = "gamedev-skills/awesome-gamedev-agent-skills"
DEFAULT_REF = "v3.0.1"

LOCAL_NOTE_START = "<!-- local-install-note:start -->"
LOCAL_NOTE_END = "<!-- local-install-note:end -->"
LOCAL_INSTALL_NOTE = f"""{LOCAL_NOTE_START}
## Local install (GodotGameTemplate)
Only these skills are installed: Godot (GDScript only; `godot-csharp` is not installed), all disciplines (plus `game-ux-ui-design` in `gamedev-knowledge` for shipped-grade visual game UI design, single-anchor reference iteration, and anti-generic `game-ui-tells` critique) and genres, and the workflows `game-jam`, `itch-publish`, `steam-publish`. Skills for other engines, `godot-csharp`, `game-loop`, `web-game-playtest`, `prototype-fast`, and `game-docs` are NOT installed: never try to load them; if a request needs them, use `gamedev-core` workflows and `godot-verify` instead (or explain the gap). Paths such as `skills/godot/` below refer to the upstream layout; find skills by name. Project process (brief, task cards, build loop, release) is owned by the `gamedev-core` skills, and `project.yaml`'s `engine.version` (or the locally installed Godot 4.x binary) always takes precedence over upstream version mentions.
{LOCAL_NOTE_END}"""

WORKFLOW_ALLOWLIST = ("game-jam", "itch-publish", "steam-publish")
GODOT_EXCLUDES = {"godot-csharp"}


def load_lock(lock_path: Path) -> dict | None:
    if not lock_path.is_file():
        return None
    return json.loads(lock_path.read_text(encoding="utf-8"))


def parse_frontmatter(skill_md: Path) -> tuple[str, str]:
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", text, re.DOTALL)
    if not match:
        raise ValueError(f"Missing YAML frontmatter in {skill_md}")
    fm = match.group(1)

    name_match = re.search(r"(?m)^name:\s*['\"]?([^'\"\r\n#]+?)['\"]?\s*$", fm)
    if not name_match:
        raise ValueError(f"Missing 'name' in frontmatter of {skill_md}")
    name = name_match.group(1).strip()

    desc_match = re.search(r"(?m)^description:\s*(.+)$", fm)
    if not desc_match:
        raise ValueError(f"Missing 'description' in frontmatter of {skill_md}")
    desc_val = desc_match.group(1).strip()
    if desc_val in (">", ">-", "|", "|-"):
        # Multi-line YAML description: ensure at least one non-empty indented line follows.
        after = fm[desc_match.end():]
        lines = []
        for line in after.splitlines():
            if not line.strip():
                continue
            if re.match(r"^[a-zA-Z0-9_-]+:", line):
                break
            lines.append(line.strip())
        if not lines:
            raise ValueError(f"Empty multi-line 'description' in {skill_md}")
    elif not desc_val or desc_val in ('""', "''"):
        raise ValueError(f"Empty 'description' in {skill_md}")

    return name, desc_val


def validate_skill_dir(skill_dir: Path) -> str:
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        raise ValueError(f"Missing SKILL.md in {skill_dir}")
    name, _ = parse_frontmatter(skill_md)
    if name != skill_dir.name:
        raise ValueError(
            f"Frontmatter name '{name}' does not match directory '{skill_dir.name}' in {skill_md}"
        )
    return name


def patch_router_skill(router_skill_md: Path) -> None:
    text = router_skill_md.read_text(encoding="utf-8")
    note_pattern = re.compile(
        re.escape(LOCAL_NOTE_START) + r".*?" + re.escape(LOCAL_NOTE_END) + r"(?:\r?\n)*",
        re.DOTALL,
    )
    text = note_pattern.sub("", text)

    fm_match = re.match(r"\A(---\r?\n.*?\r?\n---\r?\n)", text, re.DOTALL)
    if not fm_match:
        raise ValueError(f"Cannot patch router frontmatter in {router_skill_md}")
    fm_block = fm_match.group(1)
    rest = text[len(fm_block):].lstrip("\r\n")
    patched = f"{fm_block}\n{LOCAL_INSTALL_NOTE}\n\n{rest}"
    router_skill_md.write_text(patched, encoding="utf-8", newline="\n")


def download_and_extract(ref: str, tmp_dir: Path) -> Path:
    url = f"https://codeload.github.com/{UPSTREAM_REPO}/tar.gz/refs/tags/{ref}"
    tar_path = tmp_dir / "upstream.tar.gz"
    req = urllib.request.Request(url, headers={"User-Agent": "GodotGameTemplate-Sync/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp, tar_path.open("wb") as out:
        shutil.copyfileobj(resp, out)

    with tarfile.open(tar_path, "r:gz") as tf:
        dest_resolved = tmp_dir.resolve()
        for member in tf.getmembers():
            target = (tmp_dir / member.name).resolve()
            if target != dest_resolved and dest_resolved not in target.parents:
                raise RuntimeError(f"Unsafe tar member path: {member.name}")
        tf.extractall(tmp_dir)

    roots = [p for p in tmp_dir.iterdir() if p.is_dir()]
    if len(roots) != 1:
        raise RuntimeError(f"Expected 1 extracted root folder, found {len(roots)}: {roots}")
    return roots[0]


def stage_skills(upstream_root: Path, stage_root: Path) -> dict[str, list[Path]]:
    staged: dict[str, list[Path]] = {
        "gamedev-knowledge": [],
        "gamedev-godot": [],
    }

    # 1. gamedev-knowledge
    know_stage = stage_root / "gamedev-knowledge"
    know_stage.mkdir(parents=True, exist_ok=True)

    # router (only SKILL.md + references/)
    router_src = upstream_root / "router"
    router_dst = know_stage / "router"
    router_dst.mkdir(parents=True, exist_ok=True)
    if not (router_src / "SKILL.md").is_file():
        raise FileNotFoundError(f"Upstream router/SKILL.md not found in {upstream_root}")
    shutil.copy2(router_src / "SKILL.md", router_dst / "SKILL.md")
    if (router_src / "references").is_dir():
        shutil.copytree(router_src / "references", router_dst / "references")
    patch_router_skill(router_dst / "SKILL.md")
    validate_skill_dir(router_dst)
    staged["gamedev-knowledge"].append(router_dst)

    for cat in ("disciplines", "genres"):
        cat_dir = upstream_root / "skills" / cat
        if not cat_dir.is_dir():
            raise FileNotFoundError(f"Missing upstream category dir: {cat_dir}")
        for entry in sorted(cat_dir.iterdir()):
            if entry.is_dir():
                dst = know_stage / entry.name
                shutil.copytree(entry, dst)
                validate_skill_dir(dst)
                staged["gamedev-knowledge"].append(dst)

    wf_dir = upstream_root / "skills" / "workflows"
    for wf_name in WORKFLOW_ALLOWLIST:
        src = wf_dir / wf_name
        if not src.is_dir():
            raise FileNotFoundError(f"Missing upstream workflow dir: {src}")
        dst = know_stage / wf_name
        shutil.copytree(src, dst)
        validate_skill_dir(dst)
        staged["gamedev-knowledge"].append(dst)

    # 2. gamedev-godot (exclude godot-csharp)
    godot_stage = stage_root / "gamedev-godot"
    godot_stage.mkdir(parents=True, exist_ok=True)
    godot_src = upstream_root / "skills" / "godot"
    if not godot_src.is_dir():
        raise FileNotFoundError(f"Missing upstream godot dir: {godot_src}")
    for entry in sorted(godot_src.iterdir()):
        if entry.is_dir() and entry.name not in GODOT_EXCLUDES:
            dst = godot_stage / entry.name
            shutil.copytree(entry, dst)
            validate_skill_dir(dst)
            staged["gamedev-godot"].append(dst)

    return staged


def apply_changes(
    repo_root: Path,
    upstream_root: Path,
    staged: dict[str, list[Path]],
    prev_lock: dict | None,
    ref: str,
) -> dict[str, int]:
    plugins_root = repo_root / ".agents" / "plugins"
    prev_skills = (prev_lock or {}).get("skills", {})
    counts: dict[str, int] = {}
    new_skills_map: dict[str, list[str]] = {}

    license_file = upstream_root / "LICENSE"
    notice_file = upstream_root / "NOTICE"
    if not license_file.is_file() or not notice_file.is_file():
        raise FileNotFoundError("Upstream LICENSE or NOTICE file missing")

    for plugin_name, skill_dirs in staged.items():
        plugin_dir = plugins_root / plugin_name
        skills_dir = plugin_dir / "skills"
        skills_dir.mkdir(parents=True, exist_ok=True)

        # Remove only previously vendored skill folders listed in the lock file.
        for old_name in prev_skills.get(plugin_name, []):
            old_path = skills_dir / old_name
            if old_path.exists():
                shutil.rmtree(old_path)

        names: list[str] = []
        for src_dir in skill_dirs:
            dst_dir = skills_dir / src_dir.name
            if dst_dir.exists():
                shutil.rmtree(dst_dir)
            shutil.copytree(src_dir, dst_dir)
            names.append(src_dir.name)

        names.sort()
        new_skills_map[plugin_name] = names
        counts[plugin_name] = len(names)

        # Preserve LICENSE & NOTICE
        lic_dst = plugin_dir / "vendor-licenses" / "awesome-gamedev-agent-skills"
        lic_dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(license_file, lic_dst / "LICENSE")
        shutil.copy2(notice_file, lic_dst / "NOTICE")

    lock_path = repo_root / "tools" / "gamedev-skills.lock.json"
    if (
        prev_lock
        and prev_lock.get("repo") == UPSTREAM_REPO
        and prev_lock.get("ref") == ref
        and prev_lock.get("skills") == new_skills_map
        and prev_lock.get("synced_at")
    ):
        synced_at = prev_lock["synced_at"]
    else:
        synced_at = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    lock_data = {
        "repo": UPSTREAM_REPO,
        "ref": ref,
        "synced_at": synced_at,
        "skills": new_skills_map,
    }
    lock_path.write_text(
        json.dumps(lock_data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return counts


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    lock_path = repo_root / "tools" / "gamedev-skills.lock.json"
    prev_lock = load_lock(lock_path)
    default_ref = (prev_lock or {}).get("ref") or DEFAULT_REF

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default=default_ref, help=f"Upstream git tag (default: {default_ref})")
    parser.add_argument("--dry-run", action="store_true", help="Download and validate without modifying workspace")
    args = parser.parse_args()

    cache_root = os.environ.get("GAMEDEV_CACHE_DIR", "").strip()
    temp_base: str | None = None
    if cache_root:
        cache_tmp = Path(cache_root) / "tmp"
        cache_tmp.mkdir(parents=True, exist_ok=True)
        temp_base = str(cache_tmp)

    with tempfile.TemporaryDirectory(prefix="gamedev-sync-", dir=temp_base) as tmp:
        tmp_path = Path(tmp)
        extract_dir = tmp_path / "extract"
        stage_dir = tmp_path / "stage"
        extract_dir.mkdir()
        stage_dir.mkdir()

        print(f"Downloading {UPSTREAM_REPO}@{args.ref}...")
        upstream_root = download_and_extract(args.ref, extract_dir)
        staged = stage_skills(upstream_root, stage_dir)

        if args.dry_run:
            print("Dry run validation passed:")
            for plugin_name, dirs in staged.items():
                print(f"  {plugin_name}: {len(dirs)} skills")
            return 0

        counts = apply_changes(repo_root, upstream_root, staged, prev_lock, args.ref)
        print(f"Synced {UPSTREAM_REPO}@{args.ref}:")
        total = 0
        for plugin_name, count in counts.items():
            total += count
            print(f"  {plugin_name}: {count} skills")
        print(f"  total vendored: {total} skills")
    return 0


if __name__ == "__main__":
    sys.exit(main())
