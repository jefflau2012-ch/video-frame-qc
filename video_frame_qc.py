#!/usr/bin/env python3
"""Extract review frames and a JSON checklist from a local video.

This helps a person inspect AI-generated or edited video. It does not detect
faces, identify people, lock identity, or judge consistency automatically.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def run_json(command: list[str]) -> dict:
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def probe(video: Path) -> dict:
    data = run_json([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,width,height,avg_frame_rate",
        "-show_entries", "format=duration", "-of", "json", str(video),
    ])
    if not data.get("streams"):
        raise ValueError("no video stream found")
    stream = data["streams"][0]
    duration = float(data["format"]["duration"])
    numerator, _, denominator = stream.get("avg_frame_rate", "0/1").partition("/")
    fps = float(numerator) / float(denominator or 1) if float(denominator or 1) else 0.0
    return {
        "duration_seconds": round(duration, 3),
        "codec": stream.get("codec_name"),
        "width": stream.get("width"),
        "height": stream.get("height"),
        "fps": round(fps, 3),
    }


def resolve_times(specs: list[str], duration: float) -> list[tuple[str, float]]:
    """Resolve start/middle/end, seconds (2.5 or 2.5s), or percentages (25%)."""
    if duration <= 0:
        raise ValueError("video duration must be positive")
    resolved = []
    for spec in specs:
        token = spec.strip().lower()
        if token == "start":
            seconds = min(0.1, duration / 2)
        elif token in {"middle", "mid"}:
            seconds = duration / 2
        elif token == "end":
            seconds = max(0.0, duration - 0.1)
        elif token.endswith("%"):
            percent = float(token[:-1])
            if not 0 <= percent <= 100:
                raise ValueError(f"percentage out of range: {spec}")
            seconds = duration * percent / 100
        else:
            seconds = float(token[:-1] if token.endswith("s") else token)
        if not 0 <= seconds <= duration:
            raise ValueError(f"time out of range: {spec}")
        # Seeking exactly to duration often returns no frame.
        seconds = min(seconds, max(0.0, duration - 0.05))
        resolved.append((spec.strip(), round(seconds, 3)))
    return resolved


def extract(video: Path, seconds: float, target: Path) -> None:
    subprocess.run([
        "ffmpeg", "-v", "error", "-ss", f"{seconds:.3f}", "-i", str(video),
        "-frames:v", "1", "-q:v", "2", "-y", str(target),
    ], check=True, capture_output=True, text=True)
    if not target.exists() or target.stat().st_size == 0:
        raise ValueError(f"ffmpeg produced no frame at {seconds:.3f}s")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--out", type=Path, default=Path("frame-qc"))
    parser.add_argument("--at", default="start,middle,end",
                        help="Comma-separated start,middle,end, seconds, or percentages")
    args = parser.parse_args(argv)
    try:
        for tool in ("ffmpeg", "ffprobe"):
            if not shutil.which(tool):
                raise ValueError(f"{tool} is not installed or not on PATH")
        if not args.video.is_file():
            raise ValueError(f"video not found: {args.video}")
        info = probe(args.video)
        times = resolve_times(args.at.split(","), info["duration_seconds"])
        args.out.mkdir(parents=True, exist_ok=True)
        frames = []
        for index, (label, seconds) in enumerate(times, 1):
            filename = f"{index:02d}-{seconds:08.3f}s.jpg"
            extract(args.video, seconds, args.out / filename)
            frames.append({"label": label, "seconds": seconds, "file": filename})
        report = {
            "source_file": args.video.name,
            "video": info,
            "frames": frames,
            "manual_review": {
                "subject_consistency": None,
                "hands_and_objects": None,
                "text_and_logo": None,
                "motion_and_transitions": None,
                "notes": "",
            },
            "limitations": "Frames for human review only; no face detection or identity judgement.",
        }
        report_path = args.out / "report.json"
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                               encoding="utf-8")
        print(report_path)
    except (OSError, ValueError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
