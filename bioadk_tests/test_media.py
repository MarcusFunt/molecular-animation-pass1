import json
import shutil
import tempfile
import unittest
from pathlib import Path

from bioadk import media
from bioadk.rendering import write_checkpoint
from test_rendering import png


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools are required")
class MediaTests(unittest.TestCase):
    def test_encodes_complete_verified_frames_and_rejects_stale_frames(self):
        encode = getattr(media, "encode_review", None)
        self.assertTrue(callable(encode), "verified video encoding must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for frame in range(1, 4):
                path = root / f"frame_{frame:04d}.png"
                path.write_bytes(png(2, 2))
                write_checkpoint(path, frame_number=frame, identity="a" * 64, width=2, height=2)
            output = root / "review.mp4"
            report = encode(root, output, frames=[1, 2, 3], identity="a" * 64,
                            width=2, height=2, fps=24, ffmpeg=shutil.which("ffmpeg"),
                            ffprobe=shutil.which("ffprobe"))
            self.assertTrue(output.is_file())
            self.assertEqual(report["frame_count"], 3)
            self.assertEqual(report["fps"], "24/1")
            self.assertEqual(report["audio_streams"], 0)
            self.assertEqual(len(report["sha256"]), 64)
            with self.assertRaises(ValueError):
                encode(root, root / "stale.mp4", frames=[1, 2, 3], identity="b" * 64,
                       width=2, height=2, fps=24, ffmpeg=shutil.which("ffmpeg"),
                       ffprobe=shutil.which("ffprobe"))
            (root / "frame_0003.png").unlink()
            with self.assertRaises(ValueError):
                encode(root, root / "missing.mp4", frames=[1, 2, 3], identity="a" * 64,
                       width=2, height=2, fps=24, ffmpeg=shutil.which("ffmpeg"),
                       ffprobe=shutil.which("ffprobe"))


if __name__ == "__main__":
    unittest.main()
