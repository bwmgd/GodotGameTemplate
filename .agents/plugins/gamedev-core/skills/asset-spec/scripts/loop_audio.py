#!/usr/bin/env python3
"""Cut a seamless loop from music or ambience using an equal-power crossfade.

Uses only Python standard library (`wave`, `array`, `math`) + `ffmpeg`, avoiding
third-party numeric packages and honoring `GAMEDEV_CACHE_DIR` for scratch files.
"""

from __future__ import annotations

import argparse
import array
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

SAMPLE_RATE = 48000
CHANNELS = 2


def _fail(msg: str) -> int:
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False))
    return 1


def _scratch_root() -> str | None:
    cache = os.environ.get("GAMEDEV_CACHE_DIR", "").strip()
    if cache:
        p = Path(cache)
        p.mkdir(parents=True, exist_ok=True)
        return str(p)
    return None


def _decode_to_pcm_wav(src: Path, dst_wav: Path, ffmpeg_bin: str) -> None:
    cmd = [
        ffmpeg_bin,
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(src),
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        str(CHANNELS),
        "-c:a",
        "pcm_s16le",
        str(dst_wav),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not dst_wav.is_file():
        raise RuntimeError(f"ffmpeg decode failed: {proc.stderr.strip()}")


def _encode_output(src_wav: Path, out_file: Path, ffmpeg_bin: str) -> None:
    ext = out_file.suffix.lower()
    if ext == ".wav":
        shutil.copyfile(src_wav, out_file)
        return

    cmd = [ffmpeg_bin, "-y", "-loglevel", "error", "-i", str(src_wav)]
    if ext == ".ogg":
        cmd.extend(["-c:a", "libvorbis", "-q:a", "5"])
    elif ext == ".mp3":
        cmd.extend(["-c:a", "libmp3lame", "-q:a", "2"])
    cmd.append(str(out_file))
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not out_file.is_file():
        raise RuntimeError(f"ffmpeg encode failed: {proc.stderr.strip()}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Source audio file (.wav/.mp3/.ogg/.flac)")
    parser.add_argument("-o", "--output", required=True, help="Output seamless loop file (.ogg/.wav/.mp3)")
    parser.add_argument("--start", type=float, default=0.0, help="Loop start offset in seconds (default: 0.0)")
    parser.add_argument("--length", type=float, default=0.0, help="Target loop duration in seconds")
    parser.add_argument("--bpm", type=float, default=0.0, help="Tempo in BPM (used with --bars)")
    parser.add_argument("--bars", type=float, default=0.0, help="Loop length in musical bars (used with --bpm)")
    parser.add_argument("--beats-per-bar", type=float, default=4.0, help="Beats per bar (default: 4)")
    parser.add_argument("--start-bars", type=float, default=0.0, help="Skip N intro bars (requires --bpm)")
    parser.add_argument("--xfade", type=float, default=0.5, help="Equal-power crossfade duration in seconds (default: 0.5)")
    args = parser.parse_args()

    src = Path(args.input)
    if not src.is_file():
        return _fail(f"Input audio not found: {src}")

    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return _fail("ffmpeg not found on PATH.")

    start_sec = args.start
    if args.start_bars > 0:
        if args.bpm <= 0:
            return _fail("--start-bars requires --bpm > 0.")
        start_sec += args.start_bars * (60.0 / args.bpm) * args.beats_per_bar

    if args.length > 0:
        length_sec = args.length
    elif args.bpm > 0 and args.bars > 0:
        length_sec = args.bars * (60.0 / args.bpm) * args.beats_per_bar
    else:
        return _fail("Specify either --length > 0 or both --bpm and --bars > 0.")

    if start_sec < 0 or length_sec <= 0 or args.xfade <= 0:
        return _fail("start must be >= 0 and length/xfade must be > 0.")
    if args.xfade >= length_sec * 0.5:
        return _fail("--xfade must be smaller than half the loop length.")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    tmp_dir = Path(tempfile.mkdtemp(prefix="loop_audio_", dir=_scratch_root()))
    try:
        decoded_wav = tmp_dir / "decoded.wav"
        loop_wav = tmp_dir / "loop.wav"
        _decode_to_pcm_wav(src, decoded_wav, ffmpeg_bin)

        with wave.open(str(decoded_wav), "rb") as wf:
            total_frames = wf.getnframes()
            raw_bytes = wf.readframes(total_frames)

        samples = array.array("h")
        samples.frombytes(raw_bytes)
        if sys.byteorder != "little":
            samples.byteswap()

        start_frame = int(round(start_sec * SAMPLE_RATE))
        loop_frames = int(round(length_sec * SAMPLE_RATE))
        xfade_frames = int(round(args.xfade * SAMPLE_RATE))
        needed_frames = start_frame + loop_frames + xfade_frames

        if needed_frames > total_frames:
            avail_sec = total_frames / SAMPLE_RATE
            need_sec = needed_frames / SAMPLE_RATE
            return _fail(
                f"Audio too short ({avail_sec:.2f}s) for start+length+xfade ({need_sec:.2f}s)."
            )

        out_samples = array.array(
            "h",
            samples[start_frame * CHANNELS : (start_frame + loop_frames) * CHANNELS],
        )

        # Blend [start + length, start + length + xfade) into head [0, xfade) with equal-power curve.
        tail_offset = (start_frame + loop_frames) * CHANNELS
        half_pi = math.pi * 0.5
        denom = max(1, xfade_frames - 1) if xfade_frames > 1 else 1
        for i in range(xfade_frames):
            t = i / denom
            head_gain = math.sin(t * half_pi)
            tail_gain = math.cos(t * half_pi)
            base_idx = i * CHANNELS
            tail_idx = tail_offset + base_idx
            for ch in range(CHANNELS):
                mixed = out_samples[base_idx + ch] * head_gain + samples[tail_idx + ch] * tail_gain
                out_samples[base_idx + ch] = max(-32768, min(32767, int(round(mixed))))

        if sys.byteorder != "little":
            out_samples.byteswap()
        with wave.open(str(loop_wav), "wb") as wf_out:
            wf_out.setnchannels(CHANNELS)
            wf_out.setsampwidth(2)
            wf_out.setframerate(SAMPLE_RATE)
            wf_out.writeframes(out_samples.tobytes())

        _encode_output(loop_wav, out_path, ffmpeg_bin)
    except Exception as exc:
        return _fail(str(exc))
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print(
        json.dumps(
            {
                "ok": True,
                "path": str(out_path),
                "start": round(start_sec, 4),
                "length": round(length_sec, 4),
                "xfade": round(args.xfade, 4),
                "sample_rate": SAMPLE_RATE,
                "channels": CHANNELS,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
