"""Run the BioADK CPU suite and reject unexpected skips."""

import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

INTEGRATIONS = {
    "test_blender_integration.": "set BIOADK_BLENDER to run Blender integration",
    "test_folding_integration.": "set BIOADK_SCIENCE_PYTHON, BIOADK_CHIGNOLIN_DIR and BIOADK_BLENDER",
    "test_recovery_integration.": "set BIOADK_BLENDER and BIOADK_RECOVERY_SCENE to run the real interruption",
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-integrations", action="store_true", help="fail on every skipped test")
    args = parser.parse_args(argv)
    missing = [name for name in ("Bio", "numpy", "scipy") if importlib.util.find_spec(name) is None]
    missing += [name for name in ("ffmpeg", "ffprobe") if shutil.which(name) is None]
    if missing:
        print("Missing BioADK CI dependencies: " + ", ".join(missing), file=sys.stderr)
        return 2
    os.chdir(ROOT)
    suite = unittest.defaultTestLoader.discover(str(ROOT / "bioadk_tests"))
    if not suite.countTestCases():
        print("No BioADK tests discovered.", file=sys.stderr)
        return 2
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    unexpected = []
    for test, reason in result.skipped:
        allowed = any(test.id().startswith(prefix) and reason == expected
                      for prefix, expected in INTEGRATIONS.items())
        if args.require_integrations or not allowed:
            unexpected.append(f"{test.id()}: {reason}")
    if unexpected:
        print("Unexpected skipped tests:\n" + "\n".join(unexpected), file=sys.stderr)
    return 0 if result.wasSuccessful() and not unexpected else 1


if __name__ == "__main__":
    raise SystemExit(main())
