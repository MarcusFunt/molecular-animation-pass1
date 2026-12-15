import os
import shutil
import tempfile
import unittest
from pathlib import Path

from bioadk import recovery


BLENDER = os.environ.get("BIOADK_BLENDER")
SCENE = os.environ.get("BIOADK_RECOVERY_SCENE")


@unittest.skipUnless(BLENDER and SCENE and Path(BLENDER).is_file() and Path(SCENE).is_file()
                     and shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "set BIOADK_BLENDER and BIOADK_RECOVERY_SCENE to run the real interruption")
class RecoveryIntegrationTests(unittest.TestCase):
    def test_interruption_truncation_and_changed_profile(self):
        exercise = getattr(recovery, "exercise_recovery", None)
        self.assertTrue(callable(exercise), "real render recovery exercise must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            result = exercise(SCENE, Path(temp) / "run", frames=list(range(1, 25)),
                              profile={"engine": "BLENDER_WORKBENCH", "width": 320, "height": 180, "fps": 24},
                              blender=BLENDER, ffmpeg=shutil.which("ffmpeg"), ffprobe=shutil.which("ffprobe"))
            self.assertTrue(result["interrupted_before_completion"])
            self.assertIn(result["truncated_frame"], result["resume"]["rendered_frames"])
            self.assertGreaterEqual(len(result["resume"]["reused_frames"]), 1)
            self.assertEqual(result["changed_profile"]["reused_frames"], [])
            self.assertTrue(result["video"]["decoded_without_error"])


if __name__ == "__main__":
    unittest.main()
