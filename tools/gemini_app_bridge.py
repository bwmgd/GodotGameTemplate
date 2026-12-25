#!/usr/bin/env python3
"""Decoupled bridge for dispatching tasks to local Gemini App Task mode.

Uses only Python standard library modules. Platform/UI-specific automation is
delegated to a pluggable adapter script (defaulting to the versioned Windows
zh-CN adapter under tools/gemini_app_uia_win_1_29_3_zh_cn.py).
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_ADAPTER_REL = "tools/gemini_app_uia_win_1_29_3_zh_cn.py"
DISPATCH_REL_DIR = Path("production") / "dispatch"


def _read_yaml_scalar(text: str, key_path: list[str], default: str = "") -> str:
    """Zero-dependency indentation-aware YAML scalar lookup."""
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


def _read_yaml_list(text: str, key_path: list[str]) -> list[str]:
    """Zero-dependency indentation-aware YAML list lookup (inline or block list)."""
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
                return []
            m = re.match(rf"^\s*{re.escape(key)}:\s*(.*)$", stripped)
            if m:
                val = m.group(1).strip()
                if depth == len(key_path) - 1:
                    if val.startswith("[") and val.endswith("]"):
                        inner = val[1:-1].strip()
                        if not inner:
                            return []
                        return [
                            item.strip().strip('"').strip("'")
                            for item in inner.split(",")
                            if item.strip().strip('"').strip("'")
                        ]
                    if val:
                        return [val.strip('"').strip("'")]
                    items: list[str] = []
                    j = idx + 1
                    while j < len(lines):
                        raw_j = lines[j]
                        stripped_j = raw_j.split("#", 1)[0].rstrip()
                        if not stripped_j.strip():
                            j += 1
                            continue
                        indent_j = len(raw_j) - len(raw_j.lstrip(" "))
                        if indent_j <= indent:
                            break
                        bm = re.match(r"^\s*-\s*(.+)$", stripped_j)
                        if bm:
                            entry = bm.group(1).strip().strip('"').strip("'")
                            if entry:
                                items.append(entry)
                        j += 1
                    return items
                min_indent = indent
                idx += 1
                found = True
                break
            idx += 1
        if not found:
            return []
    return []


def _parse_bool(raw: str, default: bool = True) -> bool:
    val = raw.strip().lower()
    if val in ("true", "yes", "1", "on"):
        return True
    if val in ("false", "no", "0", "off"):
        return False
    return default


def _load_project_config(repo_root: Path) -> dict:
    py_path = repo_root / "project.yaml"
    text = py_path.read_text(encoding="utf-8") if py_path.is_file() else ""
    return {
        "adapter_script": _read_yaml_scalar(text, ["workflow", "gemini_app", "adapter_script"], ""),
        "exe_path": _read_yaml_scalar(text, ["workflow", "gemini_app", "exe_path"], ""),
        "model": _read_yaml_scalar(text, ["workflow", "gemini_app", "model"], ""),
        "wait_timeout_seconds": int(
            _read_yaml_scalar(text, ["workflow", "gemini_app", "wait_timeout_seconds"], "900") or "900"
        ),
        "idle_fallback_after_seconds": int(
            _read_yaml_scalar(text, ["workflow", "gemini_app", "idle_fallback_after_seconds"], "180")
            or "180"
        ),
        "auto_attach_tool_dirs": _parse_bool(
            _read_yaml_scalar(text, ["workflow", "gemini_app", "auto_attach_tool_dirs"], "true"),
            default=True,
        ),
        "extra_folders": _read_yaml_list(text, ["workflow", "gemini_app", "extra_folders"]),
    }


def _detect_godot_dir() -> str:
    """Return directory containing the local Godot executable, if found."""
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
        p = Path(exe)
        if p.exists():
            return str(p.resolve().parent)
    return ""


def resolve_attach_folders(
    repo_root: Path,
    cli_extra: list[str],
    cfg: dict,
    no_auto_tools: bool,
) -> list[str]:
    """Build deduplicated folder list: repo root, optional Godot/Python dirs, and extra folders."""
    ordered: list[str] = [str(repo_root)]
    if cfg.get("auto_attach_tool_dirs", True) and not no_auto_tools:
        godot_dir = _detect_godot_dir()
        if godot_dir and os.path.isdir(godot_dir):
            ordered.append(godot_dir)
        py_dir = str(Path(sys.executable).resolve().parent)
        if py_dir and os.path.isdir(py_dir):
            ordered.append(py_dir)

    ordered.extend(cfg.get("extra_folders", []))
    env_extra = os.environ.get("GEMINI_APP_EXTRA_FOLDERS", "").strip()
    if env_extra:
        ordered.extend(part.strip() for part in env_extra.split(os.pathsep) if part.strip())
    ordered.extend(cli_extra)

    deduped: list[str] = []
    seen: set[str] = set()
    for raw in ordered:
        val = raw.strip()
        if not val:
            continue
        norm = os.path.normcase(os.path.abspath(val))
        if norm not in seen:
            seen.add(norm)
            deduped.append(os.path.abspath(val))
    return deduped


def resolve_adapter_path(repo_root: Path, cli_adapter: str, cfg: dict) -> Path:
    """Resolve adapter path: CLI > env GEMINI_APP_DISPATCH_SCRIPT > project.yaml > default."""
    candidates = [
        cli_adapter.strip(),
        os.environ.get("GEMINI_APP_DISPATCH_SCRIPT", "").strip(),
        str(cfg.get("adapter_script", "")).strip(),
        str(repo_root / DEFAULT_ADAPTER_REL),
    ]
    for raw in candidates:
        if not raw:
            continue
        p = Path(raw)
        if not p.is_absolute():
            p = repo_root / p
        return p.resolve()
    return (repo_root / DEFAULT_ADAPTER_REL).resolve()


def resolve_task_card(repo_root: Path, task_id: str, explicit_card: str) -> Path:
    if explicit_card:
        p = Path(explicit_card)
        return p if p.is_absolute() else (repo_root / p)
    matches = sorted((repo_root / "production" / "tasks").glob(f"{task_id}-*.md"))
    if not matches:
        raise FileNotFoundError(f"Task card not found for {task_id} under production/tasks/")
    return matches[0]


def _rel_posix(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except Exception:
        return path.as_posix()


def _git_status_lines(repo_root: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "status", "--porcelain", "-uall"],
        cwd=str(repo_root),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    if proc.returncode != 0:
        return []
    return [line.rstrip("\r\n") for line in proc.stdout.splitlines() if line.strip()]


def _parse_porcelain_paths(lines: list[str]) -> list[str]:
    paths: list[str] = []
    for line in lines:
        if len(line) < 4:
            continue
        path_part = line[3:].strip()
        if " -> " in path_part:
            path_part = path_part.split(" -> ", 1)[1].strip()
        path_part = path_part.strip('"').replace("\\", "/")
        if path_part:
            paths.append(path_part)
    return paths


def _build_request_markdown(
    repo_root: Path,
    task_id: str,
    round_num: int,
    task_card: Path,
    sentinel_path: Path,
    qa_report: str,
    regression_report: str,
    extra_notes: str,
) -> str:
    card_rel = _rel_posix(task_card, repo_root)
    sentinel_rel = _rel_posix(sentinel_path, repo_root)
    lines = [
        f"# 外部任务派发单：{task_id}（Round r{round_num}）",
        "",
        f"请在当前工作区目录（`{repo_root}`）中完成以下 Godot 4.x GDScript 任务卡。不要询问确认，完成后按要求运行自检并写入回传哨兵文件。",
        "",
        "## 1. 必读上下文（按顺序读取）",
        "1. `project.yaml`（确认引擎版本、维度、渲染器、平台与 `rigor`）",
        "2. `design/game-brief.md`（若存在）",
        "3. `design/art-bible.md`（若存在）",
        f"4. `{card_rel}`（严格遵守 `## 设计契约`、`## 验收标准` 与 `## 允许修改的文件`）",
    ]
    if qa_report:
        lines.append(f"5. QA 失败报告（本次需修复）：`{qa_report}`")
    if regression_report:
        lines.append(f"6. 外环回归红灯报告（本次必须修绿）：`{regression_report}`")
    if extra_notes:
        lines.extend(["", "## 补充说明", extra_notes.strip()])

    lines.extend([
        "",
        "## 2. 严格边界与工程纪律",
        f"- **允许修改范围**：仅修改 `{card_rel}` 中 `## 允许修改的文件` 列出的文件（及 Godot 4.4+ 自动生成的同名 `.uid` 文件）。",
        "- **严禁修改**：未授权的共享配置（`game/project.godot`、`game/export_presets.cfg`、`design/`、`production/backlog.md`、`project.yaml`、`.agents/`）。",
        "- **回归测试不可削弱**：严禁删除、跳过或放宽 `verifier` 已编写在 `game/tests/` 下的契约/红灯回归断言；若认为测试与设计契约冲突，将状态设为 `NEEDS_DECISION` 并在 `questions` 中写明。",
        "- **语言规范**：代码、注释、标识符、文件名使用 **English**；面向用户的文档与说明字段使用 **Simplified Chinese**。",
        "- **禁止提交 Git**：不要执行 `git commit`、`git push` 或修改 Git 历史（提交由反重力在独立 `verifier` 复查通过后统一执行）。",
        "",
        "## 3. 自检命令（完成后实跑；环境受限时降级记录）",
        f"按 `{card_rel}` 中的 `## 验证步骤` 运行 Godot 无头测试（如 `godot --headless --path game --script res://tests/test_runner.gd`），记录真实命令与输出摘要。",
        "（本派发已尽可能附带本地 Godot 与 Python 工具目录；若本端仍因沙箱/策略无法执行本地 shell 命令，**切勿**因此将已完成的代码标为 `BLOCKED`，请仍置 `\"status\": \"DONE\"` 并在 `self_check` 中写明 `NOT_RUN: <原因>`，由反重力侧 `verifier` 独立执行测试与截图验收。）",
        "",
        "## 4. 完成回传（非常关键：必须作为最后一步）",
        f"所有改动与自检完成后，**以原子方式写入** JSON 哨兵文件：`{sentinel_rel}`（UTF-8 无 BOM，可先写同目录 `.tmp` 再 rename）。",
        "JSON 字段格式必须严格如下：",
        "```json",
        json.dumps(
            {
                "task_id": task_id,
                "round": round_num,
                "status": "DONE",
                "changed": ["game/src/..."],
                "how_to_run": "godot --headless --path game --script res://tests/test_runner.gd",
                "self_check": "Results: X passed, 0 failed",
                "questions": [],
            },
            ensure_ascii=False,
            indent=2,
        ),
        "```",
        "`status` 仅允许取值：`\"DONE\"` | `\"BLOCKED\"` | `\"NEEDS_DECISION\"`。",
        "",
    ])
    return "\n".join(lines)


def _try_load_sentinel(sentinel_path: Path) -> dict | None:
    if not sentinel_path.is_file():
        return None
    try:
        data = json.loads(sentinel_path.read_text(encoding="utf-8-sig"))
    except Exception:
        return None
    if isinstance(data, dict) and data.get("status"):
        return data
    return None


def _run_uia_probe(adapter_path: Path) -> dict | None:
    if not adapter_path.is_file():
        return None
    try:
        proc = subprocess.run(
            [sys.executable, str(adapter_path), "--probe-state"],
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=15,
        )
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    for line in reversed(proc.stdout.splitlines()):
        stripped = line.strip()
        if stripped.startswith("{") and stripped.endswith("}"):
            try:
                parsed = json.loads(stripped)
                if isinstance(parsed, dict) and "window_found" in parsed:
                    return parsed
            except Exception:
                continue
    return None


def _watch_completion(
    repo_root: Path,
    task_id: str,
    round_num: int,
    adapter_path: Path,
    timeout_s: int,
    poll_interval_s: float,
    idle_fallback_after_s: int,
    idle_settle_s: int,
    disable_uia_fallback: bool,
) -> tuple[int, dict]:
    dispatch_dir = repo_root / DISPATCH_REL_DIR
    sentinel_path = dispatch_dir / f"{task_id}-r{round_num}-done.json"
    baseline_path = dispatch_dir / f"{task_id}-r{round_num}-baseline.txt"
    baseline_lines = (
        baseline_path.read_text(encoding="utf-8", errors="replace").splitlines()
        if baseline_path.is_file()
        else []
    )
    baseline_set = set(baseline_lines)

    start = time.monotonic()
    last_probe = -999.0
    idle_since: float | None = None
    attention_hits = 0
    uia_enabled = (not disable_uia_fallback) and adapter_path.is_file()

    while True:
        elapsed = time.monotonic() - start
        sentinel = _try_load_sentinel(sentinel_path)
        if sentinel is not None:
            time.sleep(1.0)
            return 0, {
                "completion_source": "sentinel",
                "task_id": task_id,
                "round": round_num,
                "sentinel_file": _rel_posix(sentinel_path, repo_root),
                "report": sentinel,
                "elapsed_seconds": round(elapsed, 1),
            }

        if uia_enabled and elapsed >= idle_fallback_after_s and (elapsed - last_probe) >= 10.0:
            last_probe = elapsed
            probe = _run_uia_probe(adapter_path)
            if probe is None:
                uia_enabled = False
            elif probe.get("needs_attention"):
                attention_hits += 1
                idle_since = None
                if attention_hits >= 2:
                    return 0, {
                        "completion_source": "uia_needs_attention",
                        "task_id": task_id,
                        "round": round_num,
                        "status": "NEEDS_ATTENTION",
                        "matched_signals": probe.get("matched_signals", []),
                        "elapsed_seconds": round(elapsed, 1),
                    }
            else:
                attention_hits = 0
                if (
                    probe.get("window_found")
                    and not probe.get("is_generating")
                    and probe.get("has_completed_actions")
                ):
                    now = time.monotonic()
                    if idle_since is None:
                        idle_since = now
                    elif (now - idle_since) >= idle_settle_s:
                        current_lines = _git_status_lines(repo_root)
                        git_changed = current_lines != list(baseline_lines) or bool(
                            set(current_lines) - baseline_set
                        )
                        if git_changed or elapsed >= (idle_fallback_after_s * 1.5):
                            return 0, {
                                "completion_source": "uia_idle_fallback",
                                "task_id": task_id,
                                "round": round_num,
                                "status": "DONE_NO_SENTINEL",
                                "git_changed_files": _parse_porcelain_paths(current_lines),
                                "elapsed_seconds": round(elapsed, 1),
                            }
                else:
                    idle_since = None

        if elapsed >= timeout_s:
            return 2, {
                "completion_source": "timeout",
                "task_id": task_id,
                "round": round_num,
                "status": "TIMEOUT",
                "sentinel_file": _rel_posix(sentinel_path, repo_root),
                "elapsed_seconds": round(elapsed, 1),
            }

        time.sleep(poll_interval_s)


def _extract_allowed_patterns(card_text: str) -> list[str]:
    lines = card_text.splitlines()
    in_section = False
    patterns: list[str] = []
    for raw in lines:
        stripped = raw.strip()
        if stripped.startswith("## "):
            if in_section:
                break
            in_section = stripped.startswith("## 允许修改的文件")
            continue
        if not in_section:
            continue
        for token in re.findall(r"`([^`]+)`", stripped):
            val = token.strip().replace("\\", "/")
            if "/" in val or "." in val or "*" in val:
                if val.endswith("/"):
                    val += "*"
                patterns.append(val)
    # Automatically allow Godot 4.4+ .uid sibling files for any permitted game/ file.
    expanded: list[str] = []
    for pat in patterns:
        expanded.append(pat)
        if pat.startswith("game/") and not pat.endswith((".uid", "*")):
            expanded.append(pat + ".uid")
    return sorted(set(expanded))


def _matches_any(rel_path: str, patterns: list[str]) -> bool:
    for pat in patterns:
        if rel_path == pat or fnmatch.fnmatch(rel_path, pat):
            return True
    return False


def cmd_dispatch(args: argparse.Namespace, repo_root: Path, cfg: dict) -> int:
    task_card = resolve_task_card(repo_root, args.task, args.task_card)
    adapter_path = resolve_adapter_path(repo_root, args.adapter, cfg)
    attach_folders = resolve_attach_folders(
        repo_root=repo_root,
        cli_extra=args.extra_folders,
        cfg=cfg,
        no_auto_tools=args.no_auto_tool_dirs,
    )

    dispatch_dir = repo_root / DISPATCH_REL_DIR
    dispatch_dir.mkdir(parents=True, exist_ok=True)
    request_path = dispatch_dir / f"{args.task}-r{args.round}-request.md"
    sentinel_path = dispatch_dir / f"{args.task}-r{args.round}-done.json"
    baseline_path = dispatch_dir / f"{args.task}-r{args.round}-baseline.txt"

    sentinel_path.unlink(missing_ok=True)
    baseline_lines = _git_status_lines(repo_root)
    baseline_path.write_text("\n".join(baseline_lines) + ("\n" if baseline_lines else ""), encoding="utf-8", newline="\n")

    md = _build_request_markdown(
        repo_root=repo_root,
        task_id=args.task,
        round_num=args.round,
        task_card=task_card,
        sentinel_path=sentinel_path,
        qa_report=args.qa_report,
        regression_report=args.regression_report,
        extra_notes=args.extra_notes,
    )
    request_path.write_text(md, encoding="utf-8", newline="\n")

    if args.dry_run:
        print(
            json.dumps(
                {
                    "dispatched": False,
                    "dry_run": True,
                    "task_id": args.task,
                    "round": args.round,
                    "adapter": str(adapter_path),
                    "adapter_exists": adapter_path.is_file(),
                    "folders": attach_folders,
                    "request_file": _rel_posix(request_path, repo_root),
                    "sentinel_file": _rel_posix(sentinel_path, repo_root),
                },
                ensure_ascii=False,
            )
        )
        return 0

    if not adapter_path.is_file():
        print(
            json.dumps(
                {
                    "dispatched": False,
                    "error": f"Adapter script not found: {adapter_path}",
                },
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 1

    cmd = [
        sys.executable,
        str(adapter_path),
        "--folders",
        *attach_folders,
        "--prompt-file",
        str(request_path),
    ]
    exe = args.exe or str(cfg.get("exe_path", "")).strip()
    model = args.model or str(cfg.get("model", "")).strip()
    if exe:
        cmd.extend(["--exe", exe])
    if model:
        cmd.extend(["--model", model])

    proc = subprocess.run(cmd, text=True, encoding="utf-8", errors="replace", capture_output=True)
    if proc.returncode != 0:
        print(
            json.dumps(
                {
                    "dispatched": False,
                    "adapter_exit_code": proc.returncode,
                    "stdout": proc.stdout.strip(),
                    "stderr": proc.stderr.strip(),
                },
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return proc.returncode

    if not args.wait:
        print(
            json.dumps(
                {
                    "dispatched": True,
                    "task_id": args.task,
                    "round": args.round,
                    "adapter": str(adapter_path),
                    "folders": attach_folders,
                    "request_file": _rel_posix(request_path, repo_root),
                    "sentinel_file": _rel_posix(sentinel_path, repo_root),
                },
                ensure_ascii=False,
            )
        )
        return 0

    timeout_s = args.timeout if args.timeout > 0 else int(cfg["wait_timeout_seconds"])
    idle_after = (
        args.idle_fallback_after
        if args.idle_fallback_after > 0
        else int(cfg["idle_fallback_after_seconds"])
    )
    rc, result = _watch_completion(
        repo_root=repo_root,
        task_id=args.task,
        round_num=args.round,
        adapter_path=adapter_path,
        timeout_s=timeout_s,
        poll_interval_s=args.poll_interval,
        idle_fallback_after_s=idle_after,
        idle_settle_s=args.idle_settle,
        disable_uia_fallback=args.disable_uia_fallback,
    )
    print(json.dumps(result, ensure_ascii=False))
    return rc


def cmd_wait(args: argparse.Namespace, repo_root: Path, cfg: dict) -> int:
    adapter_path = resolve_adapter_path(repo_root, args.adapter, cfg)
    timeout_s = args.timeout if args.timeout > 0 else int(cfg["wait_timeout_seconds"])
    idle_after = (
        args.idle_fallback_after
        if args.idle_fallback_after > 0
        else int(cfg["idle_fallback_after_seconds"])
    )
    rc, result = _watch_completion(
        repo_root=repo_root,
        task_id=args.task,
        round_num=args.round,
        adapter_path=adapter_path,
        timeout_s=timeout_s,
        poll_interval_s=args.poll_interval,
        idle_fallback_after_s=idle_after,
        idle_settle_s=args.idle_settle,
        disable_uia_fallback=args.disable_uia_fallback,
    )
    print(json.dumps(result, ensure_ascii=False))
    return rc


def cmd_check_boundaries(args: argparse.Namespace, repo_root: Path) -> int:
    task_card = resolve_task_card(repo_root, args.task, args.task_card)
    card_text = task_card.read_text(encoding="utf-8")
    allowed = _extract_allowed_patterns(card_text)

    status_lines = _git_status_lines(repo_root)
    changed_files = _parse_porcelain_paths(status_lines)

    violations: list[str] = []
    for rel in changed_files:
        if rel.startswith("production/dispatch/") or rel.startswith("production/qa/"):
            continue
        if not _matches_any(rel, allowed):
            violations.append(rel)

    ok = len(violations) == 0
    print(
        json.dumps(
            {
                "task_id": args.task,
                "ok": ok,
                "changed_files": changed_files,
                "allowed_patterns": allowed,
                "violations": violations,
            },
            ensure_ascii=False,
        )
    )
    return 0 if ok else 1


def main() -> int:
    default_repo = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Decoupled Gemini App Task mode bridge")
    parser.add_argument("--repo", default=str(default_repo), help="Target project repository root")
    sub = parser.add_subparsers(dest="command", required=True)

    p_disp = sub.add_parser("dispatch", help="Generate request markdown, dispatch to Gemini App, optionally wait")
    p_disp.add_argument("--task", required=True, help="Task ID, e.g. T-001")
    p_disp.add_argument("--round", type=int, default=1, help="Dispatch round number (default: 1)")
    p_disp.add_argument("--task-card", default="", help="Optional explicit task card path")
    p_disp.add_argument("--qa-report", default="", help="Optional verifier FAIL report path for fix rounds")
    p_disp.add_argument("--regression-report", default="", help="Optional outer-loop regression report path")
    p_disp.add_argument("--extra-notes", default="", help="Optional extra instructions for Gemini App")
    p_disp.add_argument("--adapter", default="", help="Optional adapter script override")
    p_disp.add_argument("--exe", default="", help="Optional Gemini.exe path override")
    p_disp.add_argument("--model", default="", help="Optional Gemini App model override")
    p_disp.add_argument("--wait", action="store_true", help="Wait for sentinel JSON or UIA idle fallback")
    p_disp.add_argument("--timeout", type=int, default=0, help="Wait timeout seconds (0 = project.yaml default)")
    p_disp.add_argument("--poll-interval", type=float, default=3.0, help="Sentinel poll interval seconds")
    p_disp.add_argument("--idle-fallback-after", type=int, default=0, help="Seconds before starting UIA probe fallback")
    p_disp.add_argument("--idle-settle", type=int, default=20, help="Consecutive idle seconds required for fallback")
    p_disp.add_argument("--disable-uia-fallback", action="store_true", help="Use sentinel file only")
    p_disp.add_argument("--extra-folders", nargs="*", default=[], help="Additional local folders to attach in Gemini App")
    p_disp.add_argument("--no-auto-tool-dirs", action="store_true", help="Do not auto-attach local Godot/Python dirs")
    p_disp.add_argument("--dry-run", action="store_true", help="Generate request file without calling UIA adapter")

    p_wait = sub.add_parser("wait", help="Wait for an existing dispatched task round to complete")
    p_wait.add_argument("--task", required=True, help="Task ID, e.g. T-001")
    p_wait.add_argument("--round", type=int, default=1, help="Dispatch round number (default: 1)")
    p_wait.add_argument("--adapter", default="", help="Optional adapter script override")
    p_wait.add_argument("--timeout", type=int, default=0, help="Wait timeout seconds (0 = project.yaml default)")
    p_wait.add_argument("--poll-interval", type=float, default=3.0, help="Sentinel poll interval seconds")
    p_wait.add_argument("--idle-fallback-after", type=int, default=0, help="Seconds before starting UIA probe fallback")
    p_wait.add_argument("--idle-settle", type=int, default=20, help="Consecutive idle seconds required for fallback")
    p_wait.add_argument("--disable-uia-fallback", action="store_true", help="Use sentinel file only")

    p_chk = sub.add_parser("check-boundaries", help="Verify git working tree changes stay within task card allowed files")
    p_chk.add_argument("--task", required=True, help="Task ID, e.g. T-001")
    p_chk.add_argument("--task-card", default="", help="Optional explicit task card path")

    args = parser.parse_args()
    repo_root = Path(args.repo).resolve()
    cfg = _load_project_config(repo_root)

    if args.command == "dispatch":
        return cmd_dispatch(args, repo_root, cfg)
    if args.command == "wait":
        return cmd_wait(args, repo_root, cfg)
    if args.command == "check-boundaries":
        return cmd_check_boundaries(args, repo_root)
    return 1


if __name__ == "__main__":
    sys.exit(main())
