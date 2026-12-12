import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from video_frame_qc import main, resolve_times


class FrameQCTest(unittest.TestCase):
    def test_resolve_times(self):
        self.assertEqual(
            resolve_times(["start", "middle", "end", "25%", "1.5s"], 4.0),
            [("start", 0.1), ("middle", 2.0), ("end", 3.9),
             ("25%", 1.0), ("1.5s", 1.5)],
        )
        with self.assertRaises(ValueError):
            resolve_times(["99"], 4.0)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                         "ffmpeg/ffprobe required")
    def test_synthetic_video(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "synthetic.mp4"
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi",
                "-i", "testsrc2=size=320x180:rate=10", "-t", "2",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-y", str(video),
            ], check=True)
            self.assertEqual(main([str(video), "--out", str(root / "qc")]), 0)
            report = json.loads((root / "qc" / "report.json").read_text())
            self.assertEqual(report["video"]["width"], 320)
            self.assertEqual(len(report["frames"]), 3)
            self.assertTrue(all((root / "qc" / f["file"]).stat().st_size > 0
                                for f in report["frames"]))


if __name__ == "__main__":
    unittest.main()
