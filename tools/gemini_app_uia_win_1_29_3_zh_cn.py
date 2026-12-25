#!/usr/bin/env python3
"""Windows UIA adapter for local Gemini.exe (v1.29.3, zh-CN UI).

Dispatches tasks into Gemini App's Task mode and provides a strictly read-only
`--probe-state` check used as a completion fallback when sentinel files are missing.
"""

from __future__ import annotations

import ctypes

# Enable Per-Monitor DPI awareness BEFORE importing pywinauto so coordinates match scaled displays.
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

import argparse
import glob
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

import pyperclip
from pywinauto import Desktop, mouse
from pywinauto.keyboard import send_keys

ADAPTER_VERSION = "1.29.3-zh-cn"

# UI labels calibrated for Gemini.exe v1.29.3 (zh-CN).
UI_CONFIG = {
    "window_title_re": r".*Gemini.*",
    "new_chat_btn": "发起新对话",
    "mode_task_btn": "任务",
    "model_picker_re": r"Neon|Pro|Flash",
    "folder_btn": "文件夹",
    "folder_search_box": "搜索文件夹",
    "add_new_folder_btn": "添加新文件夹",
    "input_box_re": r".*描述.*",
    "dialog_folder_edit": "文件夹:",
    "dialog_select_btn": "选择文件夹",
    "generating_btn_re": r"停止|停止回答|停止生成|取消生成|Stop",
    "completed_btn_re": r"答得好|答得不好|重做",
    "attention_btn_re": r"允许|批准|授权|Allow|Approve",
}

BROWSER_PROCESSES = {
    "msedge.exe",
    "chrome.exe",
    "firefox.exe",
    "brave.exe",
    "opera.exe",
    "arc.exe",
}


def human_sleep(min_sec: float = 0.35, max_sec: float = 0.85) -> None:
    """Sleep for a small randomized duration to mimic human pacing."""
    time.sleep(random.uniform(min_sec, max_sec))


def jitter_click(x: int, y: int, offset: int = 3) -> None:
    """Click near (x, y) with a small random pixel offset on both axes."""
    jx = x + random.randint(-offset, offset)
    jy = y + random.randint(-offset, offset)
    mouse.click(coords=(jx, jy))


def get_process_name(pid: int) -> str:
    """Return lowercase executable filename for a PID, or empty string on failure."""
    process_query_limited_info = 0x1000
    h_process = ctypes.windll.kernel32.OpenProcess(process_query_limited_info, False, pid)
    if not h_process:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(260)
        size = ctypes.c_ulong(260)
        if ctypes.windll.kernel32.QueryFullProcessImageNameW(h_process, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value).lower()
    finally:
        ctypes.windll.kernel32.CloseHandle(h_process)
    return ""


def _version_sort_key(path_str: str) -> tuple[int, ...]:
    m = re.search(r"app-(\d+(?:\.\d+)*)", path_str)
    if not m:
        return (0,)
    return tuple(int(part) for part in m.group(1).split("."))


def detect_gemini_exe() -> str:
    """Locate the newest local Gemini.exe installation on Windows."""
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    candidates: list[str] = []
    if local_app_data:
        pattern = os.path.join(local_app_data, "Google", "Gemini", "app-*", "Gemini.exe")
        matches = glob.glob(pattern)
        matches.sort(key=_version_sort_key, reverse=True)
        candidates.extend(matches)
        candidates.append(os.path.join(local_app_data, "Programs", "Gemini", "Gemini.exe"))
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return ""


def find_gemini_window(desktop: Desktop):
    """Find a visible native Gemini.exe window while ignoring browser tabs."""
    candidates = desktop.windows(title_re=UI_CONFIG["window_title_re"], visible_only=True)
    for w in candidates:
        if get_process_name(w.process_id()) == "gemini.exe":
            return desktop.window(handle=w.handle)
    for w in candidates:
        if get_process_name(w.process_id()) not in BROWSER_PROCESSES:
            return desktop.window(handle=w.handle)
    return None


def probe_state() -> dict:
    """Strictly read-only state probe. Never restores, focuses, clicks, or sends keys."""
    desktop = Desktop(backend="uia")
    win = find_gemini_window(desktop)
    if not win:
        return {
            "adapter_version": ADAPTER_VERSION,
            "window_found": False,
            "is_generating": False,
            "has_completed_actions": False,
            "needs_attention": False,
            "matched_signals": [],
        }

    gen_re = re.compile(UI_CONFIG["generating_btn_re"], re.IGNORECASE)
    done_re = re.compile(UI_CONFIG["completed_btn_re"], re.IGNORECASE)
    attn_re = re.compile(UI_CONFIG["attention_btn_re"], re.IGNORECASE)

    is_generating = False
    has_completed_actions = False
    needs_attention = False
    matched_signals: list[str] = []

    for btn in win.descendants(control_type="Button"):
        try:
            if not btn.is_visible():
                continue
            label = (btn.window_text() or "").strip()
        except Exception:
            continue
        if not label:
            continue
        if gen_re.search(label):
            is_generating = True
            matched_signals.append(f"generating:{label}")
        if done_re.search(label):
            has_completed_actions = True
            matched_signals.append(f"completed:{label}")
        if attn_re.search(label):
            needs_attention = True
            matched_signals.append(f"attention:{label}")

    return {
        "adapter_version": ADAPTER_VERSION,
        "window_found": True,
        "is_generating": is_generating,
        "has_completed_actions": has_completed_actions,
        "needs_attention": needs_attention,
        "matched_signals": matched_signals[:12],
    }


def _lock_file_path() -> Path:
    cache_dir = os.environ.get("GAMEDEV_CACHE_DIR", "").strip()
    base = Path(cache_dir) if cache_dir else Path(tempfile.gettempdir())
    base.mkdir(parents=True, exist_ok=True)
    return base / "gemini_app_uia.lock"


@contextmanager
def uia_dispatch_lock(timeout_s: float = 45.0, stale_after_s: float = 60.0):
    """Cross-process atomic lockfile serializing UIA focus/click/paste operations."""
    lock_path = _lock_file_path()
    deadline = time.monotonic() + timeout_s
    fd: int | None = None
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()}:{time.time():.3f}\n".encode("ascii"))
            break
        except FileExistsError:
            try:
                age = time.time() - lock_path.stat().st_mtime
                if age > stale_after_s:
                    lock_path.unlink(missing_ok=True)
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Timed out waiting for UIA lock: {lock_path}")
            time.sleep(0.3)
    try:
        yield
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


@contextmanager
def preserve_clipboard():
    """Back up and restore clipboard text around paste operations."""
    had_backup = False
    original = ""
    try:
        original = pyperclip.paste()
        had_backup = True
    except Exception:
        had_backup = False
    try:
        yield
    finally:
        if had_backup:
            try:
                pyperclip.copy(original)
            except Exception:
                pass


def get_or_launch_gemini(exe_path: str):
    """Attach to running native Gemini.exe window, launching exe_path if needed."""
    desktop = Desktop(backend="uia")
    win = find_gemini_window(desktop)
    if not win:
        resolved = exe_path.strip() or detect_gemini_exe()
        if not resolved or not os.path.isfile(resolved):
            raise FileNotFoundError(
                f"No running native Gemini.exe window found and executable path is invalid: {resolved}"
            )
        subprocess.Popen([resolved])
        for _ in range(20):
            human_sleep(0.9, 1.3)
            win = find_gemini_window(desktop)
            if win:
                break
        if not win:
            raise TimeoutError("Timed out launching Gemini.exe; window did not appear.")

    win.restore()
    win.set_focus()
    human_sleep(0.45, 0.8)
    return win


def click_ctrl(win, title_re: str, timeout: int = 6) -> None:
    """Wait for a matching UIA control and click it."""
    ctrl = win.child_window(title_re=title_re, found_index=0)
    ctrl.wait("visible enabled", timeout=timeout)
    ctrl.click_input()
    human_sleep(0.35, 0.8)


def _norm_path(path_str: str) -> str:
    """Normalize a Windows/POSIX path for exact case-insensitive equality checks."""
    cleaned = path_str.strip().replace("/", "\\").rstrip("\\")
    return os.path.normcase(cleaned)


def _text_has_exact_path(text: str, norm_target_path: str) -> bool:
    """Return True only when a line or path token in text exactly equals norm_target_path."""
    if not text or not norm_target_path:
        return False
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if _norm_path(line) == norm_target_path:
            return True
        for token in line.split():
            if _norm_path(token) == norm_target_path:
                return True
    return False


def _text_has_exact_name(text: str, folder_name: str) -> bool:
    """Match folder_name with identifier boundaries (avoids Godot matching GodotGameTemplate)."""
    if not text or not folder_name:
        return False
    target = folder_name.strip()
    pattern = rf"(?<![A-Za-z0-9_-]){re.escape(target)}(?![A-Za-z0-9_-])"
    return bool(re.search(pattern, text, re.IGNORECASE))


def _is_ctrl_selected(ctrl) -> bool:
    """Best-effort read-only check whether a UIA item is already checked/selected."""
    for attr in ("iface_toggle",):
        try:
            iface = getattr(ctrl, attr, None)
            if iface is not None and int(iface.CurrentToggleState) == 1:
                return True
        except Exception:
            pass
    for attr in ("iface_selection_item",):
        try:
            iface = getattr(ctrl, attr, None)
            if iface is not None and bool(iface.CurrentIsSelected):
                return True
        except Exception:
            pass
    return False


def _find_folder_search_box(win, add_rect):
    """Best-effort lookup for the optional search box inside the folder dropdown."""
    for ctrl in win.descendants(control_type="Edit"):
        try:
            if not ctrl.is_visible():
                continue
            label = (ctrl.window_text() or ctrl.element_info.name or "").strip()
            if "描述" in label:
                continue
            if UI_CONFIG["folder_search_box"] in label or "搜索" in label or "search" in label.lower():
                return ctrl
            # Fallback: an Edit sitting above "添加新文件夹" within the same horizontal popup band.
            if add_rect is not None:
                r = ctrl.rectangle()
                if r.bottom <= add_rect.top + 10 and r.right >= add_rect.left - 80 and r.left <= add_rect.right + 80:
                    return ctrl
        except Exception:
            continue
    return None


def _find_exact_folder_ctrl(win, anchor_rect, folder_name: str, target_abs_path: str, search_rect=None):
    """Locate the exact matching dropdown item near anchor_rect without substring collisions."""
    norm_target = _norm_path(target_abs_path) if target_abs_path else ""
    preferred_types = {"MenuItem", "ListItem", "Button"}
    skip_types = {"Edit", "Document"}
    add_label = UI_CONFIG["add_new_folder_btn"]

    candidates = []
    for ctrl in win.descendants():
        try:
            if not ctrl.is_visible():
                continue
            ctype = ctrl.element_info.control_type or ""
            if ctype in skip_types:
                continue
            rect = ctrl.rectangle()
            if rect.width() <= 0 or rect.height() <= 0:
                continue
            # Skip the search box area itself if present.
            if search_rect is not None:
                if abs(rect.top - search_rect.top) < 10 and abs(rect.bottom - search_rect.bottom) < 10:
                    continue
            # Must share approximate horizontal bounds with the popup.
            if rect.right < anchor_rect.left - 150 or rect.left > anchor_rect.right + 200:
                continue
            label = (ctrl.window_text() or ctrl.element_info.name or "").strip()
            if add_label in label or "移除" in label:
                continue
            candidates.append((ctrl, ctype, label, rect))
        except Exception:
            continue

    def _matches(ctrl, label: str, matcher) -> bool:
        if label and matcher(label):
            return True
        try:
            for sub in ctrl.descendants(control_type="Text"):
                if not sub.is_visible():
                    continue
                sub_text = (sub.window_text() or "").strip()
                if sub_text and matcher(sub_text):
                    return True
        except Exception:
            pass
        return False

    def _pick(matcher):
        preferred = []
        others = []
        for ctrl, ctype, label, rect in candidates:
            if _matches(ctrl, label, matcher):
                if ctype in preferred_types:
                    preferred.append((rect.height(), ctrl))
                else:
                    others.append((rect.height(), ctrl))
        if preferred:
            preferred.sort(key=lambda pair: pair[0])
            return preferred[0][1]
        if others:
            others.sort(key=lambda pair: pair[0])
            return others[0][1]
        return None

    # Pass 1: exact full path equality when a full path was provided.
    if norm_target:
        found = _pick(lambda txt: _text_has_exact_path(txt, norm_target))
        if found is not None:
            return found

    # Pass 2: exact folder name boundary match (handles bare names like "ark_run").
    return _pick(lambda txt: _text_has_exact_name(txt, folder_name))


def _pick_folder_in_dialog(desktop: Desktop, win, abs_path: str, timeout: float = 10.0) -> None:
    """Find the Windows folder picker (#32770) as a child of Gemini.exe or top-level window, then submit abs_path."""
    deadline = time.monotonic() + timeout
    dlg = None
    while time.monotonic() < deadline:
        # 1. Check modal #32770 child owned by Gemini.exe (most common for Electron/WebView2 apps).
        child_dlg = win.child_window(class_name="#32770", found_index=0)
        if child_dlg.exists(timeout=0.2):
            dlg = child_dlg
            break

        # 2. Check top-level desktop #32770 dialogs.
        wins = desktop.windows(class_name="#32770", visible_only=True)
        if wins:
            dlg = desktop.window(handle=wins[0].handle)
            break

        # 3. Fallback: match by common folder dialog window titles under Gemini.exe.
        titled_dlg = win.child_window(
            title_re=r".*(选择文件夹|Select Folder|打开|浏览).*",
            control_type="Window",
            found_index=0,
        )
        if titled_dlg.exists(timeout=0.2):
            dlg = titled_dlg
            break

        time.sleep(0.25)

    if dlg is None:
        raise TimeoutError("未检测到弹出的 Windows 文件夹选择框 (#32770)")

    dlg.set_focus()
    human_sleep(0.2, 0.4)

    # Locate bottom folder path Edit box: prefer Win32 standard auto_id="1152", fallback to title regex.
    folder_edit = None
    for kwargs in (
        {"auto_id": "1152", "control_type": "Edit"},
        {"title_re": r".*文件夹.*", "control_type": "Edit"},
    ):
        cand = dlg.child_window(**kwargs, found_index=0)
        if cand.exists(timeout=1.5):
            folder_edit = cand
            break

    if folder_edit is None:
        raise RuntimeError("在文件夹选择框中未找到路径输入框")

    folder_edit.click_input()
    human_sleep(0.2, 0.4)
    pyperclip.copy(abs_path)
    send_keys("^a^v")
    human_sleep(0.35, 0.65)
    send_keys("{ENTER}")
    human_sleep(0.5, 0.8)

    # If Enter only navigated into the folder without closing the dialog, click the confirm button.
    if dlg.exists(timeout=0.5):
        select_btn = dlg.child_window(title_re=r".*选择文件夹.*", control_type="Button", found_index=0)
        if select_btn.exists(timeout=1.5):
            select_btn.click_input()
            human_sleep(0.5, 0.8)


def select_folders(win, folders: list[str]) -> None:
    """Attach one or more local folders using '添加新文件夹' as dropdown anchor."""
    desktop = Desktop(backend="uia")
    selected_names: list[str] = []

    for item in folders:
        folder_name = os.path.basename(item.rstrip("\\/")) or item
        target_abs = os.path.abspath(item) if (os.path.isabs(item) or os.path.isdir(item)) else ""
        add_btn = win.child_window(title_re=f".*{UI_CONFIG['add_new_folder_btn']}.*", found_index=0)

        # 1. Open folder dropdown if "添加新文件夹" is not currently visible.
        if not add_btn.exists(timeout=0.5):
            buttons = [b for b in win.descendants(control_type="Button") if b.is_visible()]
            target_btn = None

            # Primary strategy: anchor between upload/tools and screen-share buttons.
            upload_btn = next((b for b in buttons if "上传和工具" in (b.window_text() or "")), None)
            share_btn = next((b for b in buttons if "共享屏幕" in (b.window_text() or "")), None)
            if upload_btn and share_btn:
                u_rect, s_rect = upload_btn.rectangle(), share_btn.rectangle()
                for b in buttons:
                    name = b.window_text() or ""
                    if "移除" in name or b in (upload_btn, share_btn):
                        continue
                    r = b.rectangle()
                    if r.left >= u_rect.right - 5 and r.right <= s_rect.left + 5:
                        if r.top < s_rect.bottom and r.bottom > s_rect.top:
                            target_btn = b
                            break

            # Fallback strategy: match by label.
            if not target_btn:
                for b in buttons:
                    name = b.window_text() or ""
                    if "移除" in name or "更多选项" in name:
                        continue
                    if UI_CONFIG["folder_btn"] in name or any(s in name for s in selected_names):
                        target_btn = b
                        break

            if not target_btn:
                raise RuntimeError("Could not locate Gemini App folder picker button.")

            rect = target_btn.rectangle()
            # Click near the right edge with ±3px jitter to avoid hitting the clear 'x' button on the left.
            jitter_click(rect.right - 20, (rect.top + rect.bottom) // 2, offset=3)
            human_sleep(0.35, 0.75)

        # 2. Search (if search box exists) and select exact match in dropdown.
        try:
            add_btn.wait("visible", timeout=3)
            add_rect = add_btn.rectangle()

            search_ctrl = _find_folder_search_box(win, add_rect)
            search_rect = None
            if search_ctrl is not None:
                search_rect = search_ctrl.rectangle()
                search_ctrl.click_input()
                human_sleep(0.2, 0.45)
                pyperclip.copy(folder_name)
                send_keys("^a^v")
                human_sleep(0.45, 0.9)

            anchor_rect = search_rect if search_rect is not None else add_rect
            matched = _find_exact_folder_ctrl(win, anchor_rect, folder_name, target_abs, search_rect=search_rect)
            if matched is not None:
                if _is_ctrl_selected(matched):
                    print(f"[already selected] {target_abs or folder_name}")
                    selected_names.append(folder_name)
                    continue
                mrect = matched.rectangle()
                cx = (mrect.left + mrect.right) // 2
                cy = (mrect.top + mrect.bottom) // 2
                jitter_click(cx, cy, offset=2)
                human_sleep(0.4, 0.8)
                selected_names.append(folder_name)
                print(f"[selected] exact match: {target_abs or folder_name}")
                continue

            # Fallback for bare names when search box filtered the list.
            if search_ctrl is not None and not target_abs:
                has_any = any(
                    _text_has_exact_name((c.window_text() or ""), folder_name)
                    and (c.element_info.control_type or "") not in ("Edit", "Document")
                    and c.is_visible()
                    for c in win.descendants()
                )
                if has_any:
                    send_keys("{ENTER}")
                    human_sleep(0.4, 0.8)
                    selected_names.append(folder_name)
                    print(f"[selected] enter fallback: {folder_name}")
                    continue
        except Exception as exc:
            print(f"[debug] picker search error for '{folder_name}': {exc}", file=sys.stderr)

        # 3. Not in list: add via Windows system folder dialog if path exists on disk.
        if not os.path.isdir(item):
            print(f"[warning] folder not found in picker or on disk: {item}", file=sys.stderr)
            send_keys("{ESC}")
            human_sleep(0.3, 0.6)
            continue

        click_ctrl(win, f".*{UI_CONFIG['add_new_folder_btn']}.*")
        human_sleep(0.6, 1.0)
        _pick_folder_in_dialog(desktop, win, os.path.abspath(item))
        selected_names.append(folder_name)
        print(f"[added] local folder: {item}")

    # Close the folder dropdown if it is still open so it does not cover the prompt box.
    if win.child_window(title_re=f".*{UI_CONFIG['add_new_folder_btn']}.*", found_index=0).exists(timeout=0.3):
        send_keys("{ESC}")
        human_sleep(0.2, 0.4)


def main() -> int:
    parser = argparse.ArgumentParser(description="Windows UIA adapter for Gemini.exe v1.29.3 (zh-CN)")
    parser.add_argument("--exe", default="", help="Optional full path to Gemini.exe (auto-detected if omitted)")
    parser.add_argument("--model", default="", help="Optional model label to select (keeps current default if omitted)")
    parser.add_argument("--folders", nargs="*", default=[], help="Folder names or absolute paths to attach")
    parser.add_argument("--prompt", default="", help="Inline prompt text")
    parser.add_argument("--prompt-file", default="", help="Path to UTF-8 prompt file")
    parser.add_argument("--inspect", action="store_true", help="Dump UIA control tree to gemini_ui_tree.txt")
    parser.add_argument("--probe-state", action="store_true", help="Read-only JSON probe of Gemini.exe UI state")
    args = parser.parse_args()

    if args.probe_state:
        print(json.dumps(probe_state(), ensure_ascii=False))
        return 0

    if args.inspect:
        win = get_or_launch_gemini(args.exe)
        win.print_control_identifiers(depth=6, filename="gemini_ui_tree.txt")
        print("UI tree saved to gemini_ui_tree.txt")
        return 0

    task_text = args.prompt
    if args.prompt_file:
        with open(args.prompt_file, "r", encoding="utf-8") as f:
            task_text = f.read()
    if not task_text.strip():
        raise ValueError("Provide task text via --prompt or --prompt-file.")

    with uia_dispatch_lock(), preserve_clipboard():
        win = get_or_launch_gemini(args.exe)

        # 1. Start a fresh conversation.
        click_ctrl(win, f".*{UI_CONFIG['new_chat_btn']}.*")

        # 2. Switch to Task mode.
        click_ctrl(win, f"^{UI_CONFIG['mode_task_btn']}$")

        # 3. Optionally switch model.
        if args.model:
            click_ctrl(win, f".*({UI_CONFIG['model_picker_re']}).*")
            click_ctrl(win, f".*{re.escape(args.model)}.*")

        # 4. Attach requested local folders.
        if args.folders:
            select_folders(win, args.folders)

        # 5. Paste prompt and submit.
        click_ctrl(win, UI_CONFIG["input_box_re"])
        pyperclip.copy(task_text)
        send_keys("^v")
        human_sleep(0.4, 0.9)
        send_keys("{ENTER}")

    print("Task dispatched to Gemini.exe")
    return 0


if __name__ == "__main__":
    sys.exit(main())
