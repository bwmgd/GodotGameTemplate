#!/usr/bin/env python3
"""SessionStart hook: inject concise project.yaml context into the session."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def _read_yaml_scalar(text: str, key_path: list[str], default: str = "unknown") -> str:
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


def main() -> int:
    raw_in = sys.stdin.read().strip()
    payload: dict = {}
    if raw_in:
        try:
            payload = json.loads(raw_in)
        except Exception:
            payload = {}

    candidates: list[Path] = []
    if payload.get("cwd"):
        candidates.append(Path(payload["cwd"]))
    for wp in payload.get("workspacePaths") or []:
        candidates.append(Path(wp))

    stage = "unknown"
    engine = "unknown"
    rigor = "unknown"
    loop_mode = "interactive"
    exec_mode = "serial"
    dev_backend = "subagent"
    has_project = False

    for root in candidates:
        py_file = root / "project.yaml"
        if py_file.is_file():
            text = py_file.read_text(encoding="utf-8", errors="replace")
            stage = _read_yaml_scalar(text, ["project", "stage"], "unknown")
            engine = _read_yaml_scalar(text, ["engine", "name"], "unknown")
            rigor = _read_yaml_scalar(text, ["rigor"], "unknown")
            loop_mode = _read_yaml_scalar(text, ["workflow", "loop_mode"], "interactive")
            exec_mode = _read_yaml_scalar(text, ["workflow", "execution_mode"], "serial")
            dev_backend = _read_yaml_scalar(text, ["workflow", "dev_backend"], "subagent")
            has_project = (root / "game" / "project.godot").is_file()
            break

    msg = (
        f"[gamedev] stage={stage} engine={engine} rigor={rigor} loop={loop_mode} exec={exec_mode} backend={dev_backend} project_initialized={str(has_project).lower()}. "
        "If stage is concept or game/project.godot is missing, suggest the start skill; otherwise use next-step."
    )
    out = {"injectSteps": [{"systemMessage": {"systemMessage": msg}}]}
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
