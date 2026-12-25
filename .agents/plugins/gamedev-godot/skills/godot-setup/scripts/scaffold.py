#!/usr/bin/env python3
"""Scaffold a multi-platform Godot 4.x GDScript project from project.yaml."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

EMPTY_SUBDIRS = (
    "src/core",
    "src/gameplay",
    "src/ui",
    "src/platform",
    "scenes",
    "assets/sprites",
    "assets/ui",
    "assets/audio",
    "assets/fonts",
    "assets/models",
    "tests",
    "tests/capture",
)

TOUCH_PRIMARY_PLATFORMS = {"", "android", "ios", "wechat", "douyin", "tiktok"}


def _read_yaml_scalar(text: str, key_path: list[str], default: str = "") -> str:
    # Simple indentation-aware lookup avoiding third-party PyYAML dependency.
    lines = text.splitlines()
    idx = 0
    min_indent = -1
    for depth, key in enumerate(key_path):
        found = False
        while idx < len(lines):
            raw = lines[idx]
            stripped = raw.split("#", 1)[0].rstrip()
            if not stripped.strip():
                idx += 1
                continue
            indent = len(raw) - len(raw.lstrip(" "))
            if depth > 0 and indent <= min_indent:
                return default
            m = re.match(rf"^\s*{re.escape(key)}:\s*(.*)$", stripped)
            if m:
                val = m.group(1).strip().strip('"').strip("'")
                if depth == len(key_path) - 1:
                    return val if val else default
                min_indent = indent
                idx += 1
                found = True
                break
            idx += 1
        if not found:
            return default
    return default


def _detect_godot_minor_version() -> str:
    candidates: list[str] = []
    for env_key in ("GODOT_CONSOLE_BIN", "GODOT_BIN"):
        val = os.environ.get(env_key, "").strip()
        if val:
            candidates.append(val)
    for name in ("godot", "godot4"):
        found = shutil.which(name)
        if found:
            candidates.append(found)

    for exe in candidates:
        try:
            out = subprocess.check_output(
                [exe, "--version"], text=True, stderr=subprocess.STDOUT, timeout=10
            ).strip()
            m = re.match(r"^(\d+\.\d+)", out)
            if m:
                return m.group(1)
        except Exception:
            continue
    return "4.4"


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug or "mygame"


def _package_segment(value: str) -> str:
    seg = re.sub(r"[^a-z0-9]", "", value.lower())
    if not seg or not seg[0].isalpha():
        seg = "g" + seg
    return seg


def render_templates(template_dir: Path, target_dir: Path, subs: dict[str, str]) -> None:
    for src in sorted(template_dir.rglob("*")):
        rel = src.relative_to(template_dir)
        dst = target_dir / (".gitignore" if rel.name == "gitignore.template" else rel)
        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        content = src.read_text(encoding="utf-8")
        for k, v in subs.items():
            content = content.replace(f"{{{{{k}}}}}", v)
        dst.write_text(content, encoding="utf-8", newline="\n")


def main() -> int:
    skill_dir = Path(__file__).resolve().parent.parent
    template_dir = skill_dir / "resources" / "template"
    repo_root = skill_dir.parents[4]  # .agents/plugins/gamedev-godot/skills/godot-setup -> repo root

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-yaml", default=str(repo_root / "project.yaml"))
    parser.add_argument("--target", default=str(repo_root / "game"))
    parser.add_argument("--name", default="")
    parser.add_argument("--studio-id", default="")
    parser.add_argument("--renderer", choices=("compatibility", "mobile", "forward_plus", ""), default="")
    parser.add_argument("--dimension", choices=("2d", "3d", ""), default="")
    parser.add_argument("--orientation", choices=("portrait", "landscape", ""), default="")
    parser.add_argument("--width", type=int, default=0)
    parser.add_argument("--height", type=int, default=0)
    parser.add_argument("--primary-platform", default="")
    parser.add_argument("--godot-version", default="")
    parser.add_argument("--force", action="store_true", help="Overwrite existing game/project.godot")
    args = parser.parse_args()

    yaml_text = ""
    py_path = Path(args.project_yaml)
    if py_path.is_file():
        yaml_text = py_path.read_text(encoding="utf-8")

    game_name = args.name or _read_yaml_scalar(yaml_text, ["project", "name"], "MyGame")
    studio_id = args.studio_id or _read_yaml_scalar(yaml_text, ["project", "studio_id"], "indie")
    renderer_choice = args.renderer or _read_yaml_scalar(
        yaml_text, ["engine", "godot", "renderer"], "compatibility"
    )
    dimension = (
        args.dimension or _read_yaml_scalar(yaml_text, ["engine", "godot", "dimension"], "2d")
    ).lower()
    if dimension not in ("2d", "3d"):
        dimension = "2d"
    primary_platform = (
        args.primary_platform or _read_yaml_scalar(yaml_text, ["platforms", "primary"], "")
    ).lower()

    raw_ver = args.godot_version or _read_yaml_scalar(yaml_text, ["engine", "version"], "auto")
    if not raw_ver or raw_ver.lower() == "auto":
        godot_ver = _detect_godot_minor_version()
    else:
        godot_ver = raw_ver

    orientation = (
        args.orientation or _read_yaml_scalar(yaml_text, ["display", "orientation"], "portrait")
    ).lower()
    if orientation not in ("portrait", "landscape"):
        orientation = "portrait"

    target_dir = Path(args.target)
    if (target_dir / "project.godot").exists() and not args.force:
        print(
            f"Refusing to overwrite existing project at {target_dir / 'project.godot'}. "
            "Pass --force to overwrite.",
            file=sys.stderr,
        )
        return 1

    slug = _slugify(game_name)
    pkg = f"com.{_package_segment(studio_id)}.{_package_segment(slug)}"

    if renderer_choice == "forward_plus":
        renderer_method = "forward_plus"
        renderer_feature = "Forward Plus"
    elif renderer_choice == "mobile":
        renderer_method = "mobile"
        renderer_feature = "Mobile"
    else:
        renderer_method = "gl_compatibility"
        renderer_feature = "GL Compatibility"

    if orientation == "landscape":
        vw, vh, orient_int = 1280, 720, "0"
    else:
        vw, vh, orient_int = 720, 1280, "1"

    yaml_w = _read_yaml_scalar(yaml_text, ["display", "width"], "0")
    yaml_h = _read_yaml_scalar(yaml_text, ["display", "height"], "0")
    explicit_w = args.width if args.width > 0 else int(yaml_w) if yaml_w.isdigit() else 0
    explicit_h = args.height if args.height > 0 else int(yaml_h) if yaml_h.isdigit() else 0
    if explicit_w > 0:
        vw = explicit_w
    if explicit_h > 0:
        vh = explicit_h

    if vh > vw and vh > 900:
        ww = str(round(vw * (800.0 / vh)))
        wh = "800"
    else:
        ww = "0"
        wh = "0"

    emulate_touch = "true" if primary_platform in TOUCH_PRIMARY_PLATFORMS else "false"

    subs = {
        "GAME_NAME": game_name,
        "SLUG": slug,
        "PACKAGE": pkg,
        "RENDERER": renderer_method,
        "RENDERER_FEATURE": renderer_feature,
        "GODOT_VERSION": godot_ver,
        "VIEWPORT_WIDTH": str(vw),
        "VIEWPORT_HEIGHT": str(vh),
        "WINDOW_WIDTH_OVERRIDE": ww,
        "WINDOW_HEIGHT_OVERRIDE": wh,
        "ORIENTATION_INT": orient_int,
        "EMULATE_TOUCH": emulate_touch,
    }

    target_dir.mkdir(parents=True, exist_ok=True)
    for sub in EMPTY_SUBDIRS:
        d = target_dir / sub
        d.mkdir(parents=True, exist_ok=True)
        gitkeep = d / ".gitkeep"
        if not any(p.name != ".gitkeep" for p in d.iterdir()):
            gitkeep.write_text("", encoding="utf-8")

    render_templates(template_dir, target_dir, subs)
    if dimension == "3d":
        template_3d_dir = skill_dir / "resources" / "template_3d"
        if template_3d_dir.is_dir():
            render_templates(template_3d_dir, target_dir, subs)
        project_godot_path = target_dir / "project.godot"
        pg_text = project_godot_path.read_text(encoding="utf-8")
        if "[physics]" not in pg_text:
            pg_text = pg_text.rstrip() + '\n\n[physics]\n\n3d/physics_engine="Jolt Physics"\n'
            project_godot_path.write_text(pg_text, encoding="utf-8", newline="\n")
    print(
        f"Scaffolded Godot {godot_ver} ({dimension}) project '{game_name}' "
        f"({pkg}, {renderer_method}, {orientation} {vw}x{vh}, touch_emulation={emulate_touch}) "
        f"at {target_dir}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
