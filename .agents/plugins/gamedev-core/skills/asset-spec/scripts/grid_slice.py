#!/usr/bin/env python3
"""Slice a uniform sprite/icon grid sheet into individual RGBA PNG files.

Uses Pillow when available, otherwise falls back cleanly to ffprobe + ffmpeg
so no third-party Python packages are required.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def _fail(msg: str) -> int:
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False))
    return 1


def _parse_grid(spec: str) -> tuple[int, int]:
    m = re.fullmatch(r"\s*(\d+)\s*[xX]\s*(\d+)\s*", spec)
    if not m:
        raise ValueError(f"Invalid --grid '{spec}', expected WxH such as 2x2 or 3x3.")
    cols, rows = int(m.group(1)), int(m.group(2))
    if cols <= 0 or rows <= 0:
        raise ValueError("Grid columns and rows must be positive integers.")
    return cols, rows


def _slice_with_pil(
    src: Path,
    out_dir: Path,
    cols: int,
    rows: int,
    names: list[str],
    margin: int,
) -> tuple[list[int], list[str]]:
    from PIL import Image  # type: ignore

    with Image.open(src) as raw:
        img = raw.convert("RGBA")
        w, h = img.size
        cell_w, cell_h = w // cols, h // rows
        if cell_w <= margin * 2 or cell_h <= margin * 2:
            raise ValueError(f"Cell size {cell_w}x{cell_h} too small for trim-margin={margin}.")
        outputs: list[str] = []
        for idx, name in enumerate(names):
            r, c = divmod(idx, cols)
            x0 = c * cell_w + margin
            y0 = r * cell_h + margin
            x1 = (c + 1) * cell_w - margin
            y1 = (r + 1) * cell_h - margin
            out_path = out_dir / f"{name}.png"
            img.crop((x0, y0, x1, y1)).save(out_path, format="PNG")
            outputs.append(str(out_path))
        return [cell_w - margin * 2, cell_h - margin * 2], outputs


def _probe_size_ffmpeg(src: Path, ffprobe_bin: str) -> tuple[int, int]:
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height",
        "-of",
        "json",
        str(src),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {proc.stderr.strip()}")
    data = json.loads(proc.stdout or "{}")
    streams = data.get("streams") or []
    if not streams:
        raise RuntimeError("No video/image stream found by ffprobe.")
    return int(streams[0]["width"]), int(streams[0]["height"])


def _slice_with_ffmpeg(
    src: Path,
    out_dir: Path,
    cols: int,
    rows: int,
    names: list[str],
    margin: int,
    ffmpeg_bin: str,
    ffprobe_bin: str,
) -> tuple[list[int], list[str]]:
    w, h = _probe_size_ffmpeg(src, ffprobe_bin)
    cell_w, cell_h = w // cols, h // rows
    out_w, out_h = cell_w - margin * 2, cell_h - margin * 2
    if out_w <= 0 or out_h <= 0:
        raise ValueError(f"Cell size {cell_w}x{cell_h} too small for trim-margin={margin}.")

    outputs: list[str] = []
    for idx, name in enumerate(names):
        r, c = divmod(idx, cols)
        x0 = c * cell_w + margin
        y0 = r * cell_h + margin
        out_path = out_dir / f"{name}.png"
        cmd = [
            ffmpeg_bin,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(src),
            "-vf",
            f"format=rgba,crop={out_w}:{out_h}:{x0}:{y0}",
            "-frames:v",
            "1",
            str(out_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not out_path.is_file():
            raise RuntimeError(f"ffmpeg crop failed for {name}: {proc.stderr.strip()}")
        outputs.append(str(out_path))
    return [out_w, out_h], outputs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Source grid sheet image path")
    parser.add_argument("-o", "--output", required=True, help="Output directory")
    parser.add_argument("--grid", default="2x2", help="Grid dimensions WxH (default: 2x2)")
    parser.add_argument("--names", default="", help="Comma-separated output basenames")
    parser.add_argument("--trim-margin", type=int, default=0, help="Pixels to trim inside each cell")
    args = parser.parse_args()

    src = Path(args.input)
    if not src.is_file():
        return _fail(f"Input image not found: {src}")
    if args.trim_margin < 0:
        return _fail("--trim-margin must be >= 0")

    try:
        cols, rows = _parse_grid(args.grid)
    except ValueError as exc:
        return _fail(str(exc))

    total = cols * rows
    if args.names.strip():
        names = [n.strip() for n in args.names.split(",") if n.strip()]
        if len(names) != total:
            return _fail(f"--names has {len(names)} entries, grid {cols}x{rows} expects {total}")
    else:
        names = [f"{i + 1:02d}" for i in range(total)]

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        try:
            cell_size, outputs = _slice_with_pil(src, out_dir, cols, rows, names, args.trim_margin)
            backend = "pillow"
        except ImportError:
            ffmpeg_bin = shutil.which("ffmpeg")
            ffprobe_bin = shutil.which("ffprobe")
            if not ffmpeg_bin or not ffprobe_bin:
                return _fail("Neither Pillow nor ffmpeg/ffprobe is available to slice images.")
            cell_size, outputs = _slice_with_ffmpeg(
                src, out_dir, cols, rows, names, args.trim_margin, ffmpeg_bin, ffprobe_bin
            )
            backend = "ffmpeg"
    except Exception as exc:
        return _fail(str(exc))

    print(
        json.dumps(
            {
                "ok": True,
                "backend": backend,
                "grid": f"{cols}x{rows}",
                "cell_size": cell_size,
                "outputs": outputs,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
