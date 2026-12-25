#!/usr/bin/env python3
"""Headless exporter and package-budget auditor for Godot 4.x mini-game builds.

Wraps AnranS/godot_for_minigame (`res://addons/godot_mini_game/exporter.gd`) on
Windows/macOS/Linux using only Python standard library modules:
  - Resolves a real Godot console binary (never a `.cmd` wrapper, because
    `OS.get_executable_path()` spawns `--export-pack` internally) and rejects
    `_mono_` builds.
  - Safely cleans the output directory before export to prevent OutputGuard hash
    mismatches after Douyin/WeChat DevTools minifies `project.config.json`.
  - Audits main-package vs declared subpackage sizes against the 4 MB limit.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PLACEHOLDER_APPIDS = {
    "wx0000000000000000",
    "tt0000000000000000",
}

MARKER_FILES = (
    "game.json",
    "project.config.json",
    ".godot-mini-game-manifest.json",
)

FALLBACK_SUBPACK_ROOTS = ("engine", "subpacks")


def _format_bytes(size: int) -> str:
    if size >= 1024 * 1024:
        return f"{size / (1024 * 1024):.2f} MB ({size:,} B)"
    if size >= 1024:
        return f"{size / 1024:.1f} KB ({size:,} B)"
    return f"{size} B"


def _gd_escape(value: str) -> str:
    return value.replace("\\", "/").replace('"', '\\"')


def _is_drive_or_fs_root(path: Path) -> bool:
    resolved = path.resolve()
    return resolved == resolved.parent


def _resolve_godot_console(override: str | None) -> Path:
    candidates: list[str] = []
    if override:
        candidates.append(override)
    else:
        for env_key in ("GODOT_CONSOLE_BIN", "GODOT_BIN"):
            val = os.environ.get(env_key, "").strip()
            if val:
                candidates.append(val)
        which_godot = shutil.which("godot")
        if which_godot:
            candidates.append(which_godot)

    if not candidates:
        raise FileNotFoundError(
            "Could not locate Godot executable. Pass --godot <path> or set GODOT_CONSOLE_BIN / GODOT_BIN."
        )

    raw = Path(candidates[0])
    if raw.suffix.lower() in {".cmd", ".bat"} and raw.is_file():
        wrapper_text = raw.read_text(encoding="utf-8", errors="ignore")
        match = re.search(r'"([^"]+?\.exe)"|([A-Za-z]:\\[^\s"]+?\.exe)', wrapper_text, flags=re.IGNORECASE)
        if not match:
            raise ValueError(f"Could not parse Godot .exe path from wrapper script: {raw}")
        exe_str = match.group(1) or match.group(2)
        raw = Path(exe_str)

    if not raw.is_file():
        raise FileNotFoundError(f"Godot executable not found: {raw}")

    if "_mono_" in raw.name.lower():
        raise ValueError(
            f"Refusing .NET/Mono Godot build ({raw.name}). Mini-game export requires the standard GDScript edition."
        )

    if raw.suffix.lower() == ".exe" and not raw.stem.lower().endswith("_console"):
        sibling_console = raw.with_name(f"{raw.stem}_console{raw.suffix}")
        if sibling_console.is_file():
            raw = sibling_console

    return raw.resolve()


def _safe_clean_output_dir(out_dir: Path, game_dir: Path, force_clean: bool) -> None:
    if not out_dir.exists():
        return
    if not out_dir.is_dir():
        raise ValueError(f"Output path exists and is not a directory: {out_dir}")

    resolved_out = out_dir.resolve()
    resolved_game = game_dir.resolve()
    resolved_repo = resolved_game.parent
    resolved_cwd = Path.cwd().resolve()

    if _is_drive_or_fs_root(resolved_out):
        raise ValueError(f"Refusing to clean filesystem/drive root: {resolved_out}")
    for protected_name, protected_path in (
        ("repo root", resolved_repo),
        ("game dir", resolved_game),
        ("current working directory", resolved_cwd),
    ):
        if resolved_out == protected_path:
            raise ValueError(f"Refusing to clean {protected_name}: {resolved_out}")
        if protected_path.is_relative_to(resolved_out):
            raise ValueError(f"Refusing to clean parent of {protected_name}: {resolved_out}")

    entries = list(resolved_out.iterdir())
    if entries and not force_clean:
        has_marker = any((resolved_out / marker).exists() for marker in MARKER_FILES)
        if not has_marker:
            raise ValueError(
                f"Refusing to clean non-empty directory without mini-game markers {MARKER_FILES}: {resolved_out}. "
                "Use a fresh output directory, pass --no-clean, or pass --force-clean."
            )

    shutil.rmtree(resolved_out)


def _discover_subpackage_roots(export_dir: Path) -> tuple[list[str], str]:
    game_json_path = export_dir / "game.json"
    if game_json_path.is_file():
        try:
            data = json.loads(game_json_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[warn] Failed to parse {game_json_path}: {exc}", file=sys.stderr)
            data = {}
        raw_subs = data.get("subpackages")
        source_field = "subpackages"
        if raw_subs is None:
            raw_subs = data.get("subPackages")
            source_field = "subPackages"
        if isinstance(raw_subs, list):
            roots: list[str] = []
            for entry in raw_subs:
                if not isinstance(entry, dict):
                    continue
                root = str(entry.get("root", "")).strip().replace("\\", "/").strip("/")
                if root and root not in roots:
                    roots.append(root)
            return roots, source_field

    present_fallback = [r for r in FALLBACK_SUBPACK_ROOTS if (export_dir / r).is_dir()]
    return present_fallback, "fallback"


def audit_export_dir(export_dir: Path, max_main_mb: float) -> dict[str, object]:
    if not export_dir.is_dir():
        raise FileNotFoundError(f"Export directory not found: {export_dir}")

    sub_roots, sub_source = _discover_subpackage_roots(export_dir)
    sub_sizes: dict[str, int] = {root: 0 for root in sub_roots}
    main_files: list[tuple[str, int]] = []
    main_bytes = 0
    total_bytes = 0

    for file_path in sorted(export_dir.rglob("*")):
        if not file_path.is_file():
            continue
        rel = file_path.relative_to(export_dir).as_posix()
        size = file_path.stat().st_size
        total_bytes += size

        matched_root = ""
        for root in sub_roots:
            if rel == root or rel.startswith(root + "/"):
                matched_root = root
                break
        if matched_root:
            sub_sizes[matched_root] += size
        else:
            main_bytes += size
            main_files.append((rel, size))

    main_files.sort(key=lambda item: item[1], reverse=True)
    subpackages_total = sum(sub_sizes.values())
    budget_bytes = int(max_main_mb * 1024 * 1024)
    within_budget = main_bytes <= budget_bytes

    return {
        "export_dir": str(export_dir.resolve()),
        "subpackage_source": sub_source,
        "main_package_bytes": main_bytes,
        "main_package_mb": round(main_bytes / (1024 * 1024), 4),
        "subpackages_bytes": sub_sizes,
        "subpackages_total_bytes": subpackages_total,
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 4),
        "max_main_mb": max_main_mb,
        "within_budget": within_budget,
        "top_main_files": [
            {"path": path, "bytes": size} for path, size in main_files[:5]
        ],
    }


def _print_audit_summary(report: dict[str, object]) -> None:
    print(f"[audit] Export dir: {report['export_dir']}")
    print(
        f"[audit] Main package: {_format_bytes(int(report['main_package_bytes']))} "
        f"/ limit {report['max_main_mb']:.2f} MB -> {'PASS' if report['within_budget'] else 'OVER_BUDGET'}"
    )
    sub_sizes = report["subpackages_bytes"]
    assert isinstance(sub_sizes, dict)
    if sub_sizes:
        for root, size in sub_sizes.items():
            print(f"[audit] Subpackage ({root}): {_format_bytes(int(size))}")
    else:
        print("[audit] Subpackages: none detected")
    print(f"[audit] Total size: {_format_bytes(int(report['total_bytes']))}")
    top_files = report["top_main_files"]
    assert isinstance(top_files, list)
    if top_files:
        print("[audit] Largest main-package files:")
        for item in top_files:
            print(f"  - {item['path']}: {_format_bytes(int(item['bytes']))}")


def _temp_script_dir() -> Path:
    cache_dir = os.environ.get("GAMEDEV_CACHE_DIR", "").strip()
    base = Path(cache_dir) if cache_dir else Path(tempfile.gettempdir())
    target = base / "godot_mini_game_tmp"
    target.mkdir(parents=True, exist_ok=True)
    return target


def _run_export(args: argparse.Namespace) -> int:
    game_dir = Path(args.game_dir).resolve()
    out_dir = Path(args.out).resolve()

    if not (game_dir / "project.godot").is_file():
        print(f"[error] Missing project.godot under game dir: {game_dir}", file=sys.stderr)
        return 1
    if not (game_dir / "addons" / "godot_mini_game" / "exporter.gd").is_file():
        print(
            "[error] Missing res://addons/godot_mini_game/exporter.gd. "
            "Install AnranS/godot_for_minigame first (see godot-minigame-pipeline/SKILL.md).",
            file=sys.stderr,
        )
        return 1

    if args.appid in PLACEHOLDER_APPIDS:
        print(
            f"[warn] Placeholder AppID '{args.appid}' detected. Simulators/previews require a real test AppID.",
            file=sys.stderr,
        )

    godot_bin = _resolve_godot_console(args.godot)
    print(f"[export] Godot console: {godot_bin}")
    print(f"[export] Game dir:      {game_dir}")
    print(f"[export] Platform:      {args.platform} | Orientation: {args.orientation} | Preset: {args.preset}")
    print(f"[export] Output dir:    {out_dir}")

    if not args.no_clean:
        _safe_clean_output_dir(out_dir, game_dir, args.force_clean)

    gd_script = "\n".join(
        [
            "extends SceneTree",
            "",
            'const Exporter = preload("res://addons/godot_mini_game/exporter.gd")',
            "",
            "func _init() -> void:",
            "\t_run.call_deferred()",
            "",
            "func _run() -> void:",
            "\tvar exporter := Exporter.new()",
            "\texporter.log_callback = func(msg: String) -> void:",
            '\t\tprint("[minigame] " + msg)',
            (
                f'\tvar err := await exporter.export_mini_game("{_gd_escape(args.platform)}", '
                f'"{_gd_escape(args.appid)}", "{_gd_escape(args.orientation)}", '
                f'"{_gd_escape(args.preset)}", "{_gd_escape(str(out_dir))}")'
            ),
            '\tprint("EXPORT_ERR=%d (%s)" % [err, error_string(err)])',
            "\tquit(0 if err == OK else 1)",
            "",
        ]
    )

    tmp_dir = _temp_script_dir()
    tmp_gd = tmp_dir / f"export_{args.platform}_{os.getpid()}_{int(time.time() * 1000)}.gd"
    tmp_gd.write_text(gd_script, encoding="utf-8", newline="\n")

    cmd = [
        str(godot_bin),
        "--headless",
        "--path",
        str(game_dir),
        "--script",
        str(tmp_gd),
    ]

    saw_script_error = False
    export_err_code: int | None = None
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            if "SCRIPT ERROR" in line:
                saw_script_error = True
            match = re.search(r"EXPORT_ERR=(\d+)", line)
            if match:
                export_err_code = int(match.group(1))
        ret = proc.wait()
    finally:
        try:
            tmp_gd.unlink(missing_ok=True)
        except OSError:
            pass

    if ret != 0 or saw_script_error or export_err_code != 0:
        print(
            f"[error] Export failed (returncode={ret}, export_err={export_err_code}, script_error={saw_script_error})",
            file=sys.stderr,
        )
        return 1

    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--audit-dir",
        help="Audit an already-exported mini-game directory without running Godot.",
    )
    parser.add_argument(
        "--platform",
        choices=("wechat", "douyin", "tiktok"),
        help="Target mini-game platform (required unless --audit-dir is set).",
    )
    parser.add_argument(
        "--appid",
        help="Platform AppID / TikTok Client Key (required unless --audit-dir is set).",
    )
    parser.add_argument(
        "--out",
        help="Output directory for exported mini-game files (required unless --audit-dir is set).",
    )
    parser.add_argument(
        "--game-dir",
        default="game",
        help="Godot project directory containing project.godot (default: game).",
    )
    parser.add_argument(
        "--orientation",
        choices=("portrait", "landscape"),
        default="portrait",
        help="Mini-game screen orientation (default: portrait).",
    )
    parser.add_argument(
        "--preset",
        default="Web",
        help="Godot export preset name (default: Web).",
    )
    parser.add_argument(
        "--godot",
        help="Explicit path to Godot standard console executable (overrides env/PATH lookup).",
    )
    parser.add_argument(
        "--no-clean",
        action="store_true",
        help="Do not remove existing output dir before export (may hit OutputGuard errors if IDE modified project.config.json).",
    )
    parser.add_argument(
        "--force-clean",
        action="store_true",
        help="Allow cleaning a non-empty output dir even without mini-game marker files (still protects repo/game/root dirs).",
    )
    parser.add_argument(
        "--max-main-mb",
        type=float,
        default=4.0,
        help="Main package size budget in MiB (default: 4.0).",
    )
    parser.add_argument(
        "--no-size-check",
        action="store_true",
        help="Report package sizes without failing exit code when over --max-main-mb.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print JSON audit report to stdout.",
    )
    return parser


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()

    try:
        if args.audit_dir:
            audit_target = Path(args.audit_dir)
            report = audit_export_dir(audit_target, args.max_main_mb)
            if args.json:
                print(json.dumps(report, indent=2))
            else:
                _print_audit_summary(report)
            if not report["within_budget"] and not args.no_size_check:
                return 1
            return 0

        missing = [
            flag
            for flag, value in (
                ("--platform", args.platform),
                ("--appid", args.appid),
                ("--out", args.out),
            )
            if not value
        ]
        if missing:
            parser.error(f"Missing required arguments for export mode: {', '.join(missing)}")

        rc = _run_export(args)
        if rc != 0:
            return rc

        report = audit_export_dir(Path(args.out), args.max_main_mb)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            _print_audit_summary(report)
        if not report["within_budget"] and not args.no_size_check:
            return 1
        return 0
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
