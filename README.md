# Video Frame QC

A small Python CLI that uses local `ffmpeg` and `ffprobe` to extract review
frames from a video and write a JSON checklist. It is useful for checking the
start, middle, and end of AI-generated or edited clips before delivery.

**Human review only:** this tool does not detect faces, identify people, lock
identity, or automatically judge whether a character stayed consistent. It
simply makes the evidence easy to inspect.

## Requirements

- Python 3.10 or newer
- `ffmpeg` and `ffprobe` on `PATH`
- No third-party Python packages

## Usage

```bash
python3 video_frame_qc.py clip.mp4 --out frame-qc
```

By default it extracts `start,middle,end`. Custom points can be seconds or
percentages:

```bash
python3 video_frame_qc.py clip.mp4 --out frame-qc --at 0.5,25%,50%,75%,end
```

Output:

- Numbered JPEG frames
- `report.json` with duration, codec, dimensions, fps, frame times, and blank
  manual-review fields for subject consistency, hands/objects, text/logo,
  motion/transitions, and notes

The source path is not copied into the report; only the file name is recorded.

## Test

```bash
python3 -m unittest discover -s tests -v
```

The integration test generates its own short synthetic video with ffmpeg, so
no private footage is needed.

## 中文说明

这个小工具调用本机 ffmpeg/ffprobe，按开头、中间、结尾或指定时间点抽帧，
并生成 JSON 检查清单，方便人工验收 AI 视频。它不做人脸检测，不能自动锁脸，
也不会自动判断身份是否一致。

## Development note

Built for a real AI-video review workflow with AI assistance, then tested
locally with synthetic footage.

## License

MIT
