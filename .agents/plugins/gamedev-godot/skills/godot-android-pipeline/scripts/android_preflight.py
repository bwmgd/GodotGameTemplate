#!/usr/bin/env python3
"""Read-only preflight check for Godot 4.x Android/Windows/Web/Mini-Game export readiness."""

from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

PLATFORM_TARGET_MAP = {
    "android": "android",
    "windows": "windows",
    "web": "web",
    "wechat": "minigame",
    "douyin": "minigame",
    "tiktok": "minigame",
}


def _status(level: str, item: str, detail: str) -> None:
    print(f"[{level:<4}] {item}: {detail}")


def find_godot() -> str | None:
    for env_key in ("GODOT_CONSOLE_BIN", "GODOT_BIN"):
        env_bin = os.environ.get(env_key, "").strip()
        if env_bin and Path(env_bin).is_file():
            return env_bin
    for name in ("godot", "godot4", "Godot_v4"):
        found = shutil.which(name)
        if found:
            return found
    return None


def templates_root() -> Path:
    sys_name = platform.system()
    if sys_name == "Windows":
        appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
        return appdata / "Godot" / "export_templates"
    if sys_name == "Darwin":
        return Path.home() / "Library/Application Support/Godot/export_templates"
    return Path.home() / ".local/share/godot/export_templates"


def minigame_templates_root() -> Path:
    sys_name = platform.system()
    if sys_name == "Windows":
        appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
        return appdata / "godot_mini_game" / "templates" / "v1"
    if sys_name == "Darwin":
        return Path.home() / "Library/Application Support/godot_mini_game/templates/v1"
    return Path.home() / ".config/godot_mini_game/templates/v1"


def editor_settings_dir() -> Path:
    sys_name = platform.system()
    if sys_name == "Windows":
        appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
        return appdata / "Godot"
    if sys_name == "Darwin":
        return Path.home() / "Library/Application Support/Godot"
    return Path.home() / ".config/godot"


def _read_platforms_from_yaml(yaml_path: Path) -> list[str]:
    if not yaml_path.is_file():
        return []
    lines = yaml_path.read_text(encoding="utf-8", errors="replace").splitlines()
    platforms: list[str] = []
    in_platforms = False
    plat_indent = -1
    in_planned_list = False
    planned_indent = -1

    for raw in lines:
        stripped = raw.split("#", 1)[0].rstrip()
        if not stripped.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))

        if not in_platforms:
            if re.match(r"^\s*platforms:\s*$", stripped):
                in_platforms = True
                plat_indent = indent
            continue

        if indent <= plat_indent:
            break

        if in_planned_list:
            item_match = re.match(r"^\s*-\s*(.+)$", stripped)
            if item_match and indent > planned_indent:
                val = item_match.group(1).strip().strip('"').strip("'").lower()
                if val:
                    platforms.append(val)
                continue
            in_planned_list = False

        m_primary = re.match(r"^\s*primary:\s*(.*)$", stripped)
        if m_primary:
            val = m_primary.group(1).strip().strip('"').strip("'").lower()
            if val:
                platforms.append(val)
            continue

        m_planned = re.match(r"^\s*planned:\s*(.*)$", stripped)
        if m_planned:
            rhs = m_planned.group(1).strip()
            if rhs.startswith("[") and rhs.endswith("]"):
                inner = rhs[1:-1].strip()
                if inner:
                    for part in inner.split(","):
                        val = part.strip().strip('"').strip("'").lower()
                        if val:
                            platforms.append(val)
            elif not rhs:
                in_planned_list = True
                planned_indent = indent

    return platforms


def _resolve_targets(target_arg: str, project_yaml: Path) -> tuple[set[str], str]:
    if target_arg == "all":
        return {"android", "windows", "web", "minigame"}, "all"
    if target_arg != "auto":
        return {target_arg}, target_arg

    raw_platforms = _read_platforms_from_yaml(project_yaml)
    mapped = {PLATFORM_TARGET_MAP[p] for p in raw_platforms if p in PLATFORM_TARGET_MAP}
    if not raw_platforms:
        return set(), f"auto (no platforms configured in {project_yaml.name}; base check only)"
    if not mapped:
        return set(), f"auto (platforms={raw_platforms}; base check only)"
    return mapped, f"auto ({', '.join(sorted(mapped))})"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--target",
        choices=("auto", "android", "windows", "web", "minigame", "all"),
        default="auto",
        help="Target platform(s) to check (default: auto, reads project.yaml).",
    )
    parser.add_argument(
        "--project-yaml",
        default="project.yaml",
        help="Path to project.yaml used when --target auto (default: project.yaml).",
    )
    args = parser.parse_args()
    targets, target_desc = _resolve_targets(args.target, Path(args.project_yaml))
    _status("INFO", "Targets", target_desc)

    fails = 0

    # 1. Godot binary
    godot_bin = find_godot()
    godot_ver = ""
    if not godot_bin:
        _status("FAIL", "Godot binary", "Not found via GODOT_CONSOLE_BIN / GODOT_BIN or PATH (install Godot 4.x standard edition).")
        fails += 1
    else:
        try:
            out = subprocess.check_output([godot_bin, "--version"], text=True, stderr=subprocess.STDOUT, timeout=10).strip()
            godot_ver = out
            _status("PASS", "Godot binary", f"{godot_bin} ({out})")
        except Exception as exc:
            _status("FAIL", "Godot binary", f"Found {godot_bin} but --version failed: {exc}")
            fails += 1

    # 2. Export templates
    expected_tpl = ""
    if godot_ver:
        parts = godot_ver.split(".")
        if len(parts) >= 4:
            if len(parts) >= 5 and parts[4] == "mono":
                expected_tpl = ".".join(parts[:4] + ["mono"])
            else:
                expected_tpl = ".".join(parts[:4])

    troot = templates_root()
    expected_dir: Path | None = None
    if troot.is_dir():
        subdirs = [d.name for d in sorted(troot.iterdir()) if d.is_dir()]
        if subdirs:
            if expected_tpl and expected_tpl not in subdirs:
                _status(
                    "WARN",
                    "Export templates",
                    f"{troot} has [{', '.join(subdirs)}], but Godot {godot_ver} expects '{expected_tpl}'",
                )
            else:
                _status("PASS", "Export templates", f"{troot} -> {', '.join(subdirs)}")
                if expected_tpl:
                    expected_dir = troot / expected_tpl
        else:
            _status("FAIL", "Export templates", f"Directory exists ({troot}) but no version folders found.")
            fails += 1
    else:
        _status("FAIL", "Export templates", f"Missing directory {troot}")
        fails += 1

    if "android" in targets:
        if expected_dir is not None:
            apk_tpl = expected_dir / "android_debug.apk"
            if apk_tpl.is_file():
                _status("PASS", "Android template", str(apk_tpl))
            else:
                _status("WARN", "Android template", f"android_debug.apk not found in {expected_dir}")

        # 3. Android SDK
        sdk_env = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or ""
        if sdk_env and Path(sdk_env).is_dir():
            sdk_path = Path(sdk_env)
            adb_name = "adb.exe" if platform.system() == "Windows" else "adb"
            adb_ok = (sdk_path / "platform-tools" / adb_name).is_file() or bool(shutil.which("adb"))
            bt_dir = sdk_path / "build-tools"
            bt_versions = [d.name for d in sorted(bt_dir.iterdir())] if bt_dir.is_dir() else []
            if adb_ok and bt_versions:
                _status("PASS", "Android SDK", f"{sdk_path} (build-tools: {', '.join(bt_versions[-3:])})")
            else:
                _status("WARN", "Android SDK", f"{sdk_path} found, missing adb={not adb_ok} or build-tools={not bt_versions}")
        else:
            _status("FAIL", "Android SDK", "ANDROID_HOME / ANDROID_SDK_ROOT not set or missing.")
            fails += 1

        # Read Godot editor settings early (read-only) so JDK/keystore checks inspect configured paths.
        es_dir = editor_settings_dir()
        es_files = sorted(es_dir.glob("editor_settings-4*.tres")) if es_dir.is_dir() else []
        es_content = ""
        es_name = ""
        if es_files:
            latest = es_files[-1]
            es_name = latest.name
            es_content = latest.read_text(encoding="utf-8", errors="ignore")

        def _read_tres_str(key: str) -> str:
            m = re.search(rf'(?m)^{re.escape(key)}\s*=\s*"([^"]*)"', es_content)
            return m.group(1).strip() if m else ""

        cfg_sdk = _read_tres_str("export/android/android_sdk_path")
        cfg_jdk = _read_tres_str("export/android/java_sdk_path")
        cfg_ks = _read_tres_str("export/android/debug_keystore")

        # 4. JDK version (Godot 4.x Android Gradle export targets JDK 17)
        java_exe = "java.exe" if platform.system() == "Windows" else "java"
        java_bin = None
        java_source = "PATH"
        if cfg_jdk:
            cand = Path(cfg_jdk) / "bin" / java_exe
            if cand.is_file():
                java_bin = str(cand)
                java_source = f"editor settings ({cfg_jdk})"
            else:
                _status("WARN", "Configured JDK", f"export/android/java_sdk_path={cfg_jdk} missing bin/{java_exe}")
        if not java_bin:
            java_bin = shutil.which("java")

        if not java_bin:
            _status("FAIL", "JDK", "java not found in editor settings or PATH (Godot 4.x targets JDK 17).")
            fails += 1
        else:
            try:
                proc = subprocess.run([java_bin, "-version"], capture_output=True, text=True, timeout=10)
                ver_out = (proc.stderr or proc.stdout).splitlines()[0]
                m = re.search(r'"(\d+)', ver_out)
                major = int(m.group(1)) if m else 0
                if major == 17:
                    _status("PASS", "JDK", f"{ver_out} [{java_source}]")
                else:
                    _status("WARN", "JDK", f"{ver_out} [{java_source}] (Godot 4.x Android export officially targets JDK 17)")
            except Exception as exc:
                _status("WARN", "JDK", f"Could not inspect java -version ({java_bin}): {exc}")

        # 5. Debug keystore
        if cfg_ks:
            ks_path = Path(cfg_ks)
            if ks_path.is_file():
                _status("PASS", "Debug keystore", f"{ks_path} [editor settings]")
            else:
                _status("WARN", "Debug keystore", f"Configured path missing: {ks_path}")
        else:
            ks = Path.home() / ".android" / "debug.keystore"
            if ks.is_file():
                _status("PASS", "Debug keystore", str(ks))
            else:
                _status("WARN", "Debug keystore", f"Not found at {ks} (will be needed for signed debug APK)")

        # 6. Godot Editor Settings (read-only)
        if not es_files:
            _status("WARN", "Godot editor settings", f"No editor_settings-4*.tres found under {es_dir}")
        else:
            if cfg_sdk and cfg_jdk:
                _status("PASS", "Godot editor settings", f"{es_name} defines android_sdk_path and java_sdk_path")
            else:
                _status(
                    "WARN",
                    "Godot editor settings",
                    f"{es_name}: android_sdk_path={bool(cfg_sdk)}, java_sdk_path={bool(cfg_jdk)} (configure in Editor > Editor Settings > Export > Android)",
                )

    if "windows" in targets:
        if expected_dir is None:
            _status("FAIL", "Windows templates", f"Expected template directory '{expected_tpl or 'unknown'}' not available.")
            fails += 1
        else:
            win_files = ["windows_release_x86_64.exe", "windows_debug_x86_64.exe"]
            missing_win = [name for name in win_files if not (expected_dir / name).is_file()]
            if missing_win:
                _status("FAIL", "Windows templates", f"Missing in {expected_dir}: {', '.join(missing_win)}")
                fails += 1
            else:
                _status("PASS", "Windows templates", f"{expected_dir} -> {', '.join(win_files)}")

    if "web" in targets:
        if "mono" in godot_ver.lower() or "mono" in expected_tpl.lower():
            _status(
                "FAIL",
                "Web export edition",
                f"Godot .NET/mono ({godot_ver}) does not support Web export even for pure GDScript projects; install Godot 4.x standard edition (without _mono_).",
            )
            fails += 1
        elif expected_dir is None:
            _status("FAIL", "Web templates", f"Expected template directory '{expected_tpl or 'unknown'}' not available.")
            fails += 1
        else:
            web_files = ["web_nothreads_release.zip", "web_release.zip"]
            missing_web = [name for name in web_files if not (expected_dir / name).is_file()]
            if missing_web:
                _status("FAIL", "Web templates", f"Missing in {expected_dir}: {', '.join(missing_web)}")
                fails += 1
            else:
                _status("PASS", "Web templates", f"{expected_dir} -> {', '.join(web_files)}")

    if "minigame" in targets:
        if "mono" in godot_ver.lower() or "mono" in expected_tpl.lower():
            _status(
                "FAIL",
                "Mini-game edition",
                f"Godot .NET/mono ({godot_ver}) is unsupported for mini-game export; install Godot 4.x standard edition (without _mono_).",
            )
            fails += 1

        mg_root = minigame_templates_root()
        if mg_root.is_dir():
            mg_versions = [d.name for d in sorted(mg_root.iterdir()) if d.is_dir()]
            ver_prefix = ".".join(godot_ver.split(".")[:3]) if godot_ver else ""
            candidates = [v for v in (expected_tpl, f"{ver_prefix}.stable" if ver_prefix else "", ver_prefix) if v]
            matched = next((c for c in candidates if c in mg_versions), "")
            if matched:
                _status("PASS", "Mini-game template", f"{mg_root / matched}")
            elif mg_versions:
                _status("WARN", "Mini-game template", f"{mg_root} has [{', '.join(mg_versions)}]; expected '{expected_tpl or ver_prefix or 'matching engine version'}'")
            else:
                _status("WARN", "Mini-game template", f"{mg_root} exists but has no imported template versions yet.")
        else:
            _status("WARN", "Mini-game template", f"Not installed yet at {mg_root} (install on demand via godot-minigame-pipeline).")

        wx_cli = os.environ.get("WECHAT_DEVTOOLS_CLI", "").strip() or shutil.which("wechat-devtools-cli")
        dy_cli = os.environ.get("DOUYIN_IDE_CLI", "").strip() or shutil.which("douyin-devtools-cli") or shutil.which("douyinide")
        if wx_cli:
            _status("PASS", "WeChat DevTools CLI", str(wx_cli))
        else:
            _status("WARN", "WeChat DevTools CLI", "Not found via WECHAT_DEVTOOLS_CLI or PATH.")
        if dy_cli:
            _status("PASS", "Douyin DevTools CLI", str(dy_cli))
        else:
            _status("WARN", "Douyin DevTools CLI", "Not found via DOUYIN_IDE_CLI or PATH.")

        if platform.system() == "Windows":
            node_bin = shutil.which("node")
            if node_bin and ("wechat" in node_bin.lower() or "微信web开发者工具" in node_bin.lower()):
                _status(
                    "WARN",
                    "Windows PATH hygiene",
                    f"node resolves to WeChat DevTools bundled binary ({node_bin}); remove WeChat install dir from PATH and use wrapper scripts instead.",
                )
            elif node_bin:
                _status("PASS", "Windows PATH hygiene", f"node resolves to {node_bin}")

    print(f"\nPreflight summary: {fails} failure(s)")
    return 1 if fails > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
