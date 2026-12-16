import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from bioadk import rendering


def png(width=2, height=2):
    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data) & 0xffffffff)
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    pixels = b"".join(b"\x00" + b"\x00\x80\xff" * width for _ in range(height))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")


class RenderRecoveryTests(unittest.TestCase):
    def test_short_cache_paths_check_full_identity_and_preserve_completed_legacy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            identity = "a" * 64
            folder = rendering.render_directory(root,identity)
            self.assertEqual(len(folder.name),len("render-")+24)
            self.assertEqual(rendering.render_directory(root,identity),folder)
            with self.assertRaises(ValueError):
                rendering.render_directory(root,"a"*24+"b"*40)
            legacy = root/("c"*64)
            legacy.mkdir()
            (legacy/"run.json").write_text("{}",encoding="utf-8")
            self.assertEqual(rendering.render_directory(root,"c"*64),legacy)

    def test_only_one_job_can_own_a_frame_directory(self):
        lock = getattr(rendering, "exclusive_render_lock", None)
        self.assertTrue(callable(lock), "render output ownership must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with lock(root, "job-one"):
                with self.assertRaises(RuntimeError):
                    with lock(root, "job-two"):
                        pass
            with lock(root, "job-two"):
                pass

    def test_only_complete_frames_with_matching_inputs_are_reused(self):
        check = getattr(rendering, "frame_reusable", None)
        record = getattr(rendering, "write_checkpoint", None)
        self.assertTrue(callable(check) and callable(record), "frame checkpoints must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            frame = Path(temp, "frame_0001.png")
            frame.write_bytes(png())
            record(frame, frame_number=1, identity="a" * 64, width=2, height=2)
            self.assertTrue(check(frame, frame_number=1, identity="a" * 64, width=2, height=2))
            self.assertFalse(check(frame, frame_number=1, identity="b" * 64, width=2, height=2))
            self.assertFalse(check(frame, frame_number=1, identity="a" * 64, width=3, height=2))
            frame.write_bytes(frame.read_bytes()[:-12])
            self.assertFalse(check(frame, frame_number=1, identity="a" * 64, width=2, height=2))
            with self.assertRaises(ValueError):
                record(frame, frame_number=1, identity="a" * 64, width=2, height=2)

    def test_png_validation_rejects_bad_crc_dimensions_and_truncation(self):
        validate = getattr(rendering, "validate_png", None)
        self.assertTrue(callable(validate), "PNG verification must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            frame = Path(temp, "frame.png")
            good = png()
            frame.write_bytes(good)
            self.assertEqual(validate(frame, width=2, height=2), (2, 2))
            for bad in (good[:-5], good[:30] + bytes([good[30] ^ 1]) + good[31:]):
                frame.write_bytes(bad)
                with self.assertRaises(ValueError):
                    validate(frame, width=2, height=2)
            frame.write_bytes(good)
            with self.assertRaises(ValueError):
                validate(frame, width=4, height=2)


if __name__ == "__main__":
    unittest.main()
