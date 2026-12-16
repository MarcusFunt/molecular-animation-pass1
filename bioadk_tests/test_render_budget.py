import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from bioadk.guarded_worker import run_render_worker
from bioadk.resources import RenderBudget


class RenderBudgetTests(unittest.TestCase):
    def test_runtime_reserves_and_output_limit(self):
        with tempfile.TemporaryDirectory() as temp, \
             patch("bioadk.resources.memory_status",return_value={"available_bytes":1024**3}), \
             patch("bioadk.resources.gpu_status",return_value=[{"free_mib":256}]), \
             patch("bioadk.resources.shutil.disk_usage",return_value=Mock(free=4*1024**3)):
            path = Path(temp)
            (path/"frame.png").write_bytes(b"abc")
            budget = RenderBudget(path,{"device":"OPTIX"},max_output_gib=1,min_free_gib=2)
            budget.check()
            self.assertEqual(budget.report()["min_free_vram_mib"],256)
            self.assertEqual(budget.report()["max_output_bytes"],3)
            with patch("bioadk.resources.gpu_status",return_value=[{"free_mib":64}]):
                with self.assertRaisesRegex(RuntimeError,"GPU memory"):
                    budget.check()
            with patch("bioadk.resources.memory_status",return_value={"available_bytes":1}):
                with self.assertRaisesRegex(RuntimeError,"RAM"):
                    budget.check()
            with patch("bioadk.resources.shutil.disk_usage",return_value=Mock(free=1)):
                with self.assertRaisesRegex(RuntimeError,"disk"):
                    budget.check()
            with patch("bioadk.resources.gpu_status",return_value=[]):
                with self.assertRaisesRegex(RuntimeError,"telemetry"):
                    budget.check()
            tiny = RenderBudget(path,{},max_output_gib=1e-10,min_free_gib=0)
            with self.assertRaisesRegex(RuntimeError,"output"):
                tiny.check()

    def test_breach_stops_only_owned_worker_and_preserves_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest = root/"manifest.json"
            manifest.write_text("{}",encoding="utf-8")
            (root/".bioadk-render.lock").write_text(json.dumps({"job_id":"owned"}),encoding="utf-8")
            frame = root/"frame_0001.png"
            frame.write_bytes(b"checkpoint")
            request = {"schema_version":1,"job_id":"owned","operation":"render",
                       "input_manifest":str(manifest),"output_dir":str(root),
                       "required_artifacts":["report.json"],"profile_id":"test"}
            budget = Mock()
            budget.check.side_effect = [None,RuntimeError("budget breached")]
            proc = Mock()
            proc.poll.return_value = None
            proc.communicate.side_effect = [subprocess.TimeoutExpired("blender",15),("partial","")]
            with patch("bioadk.guarded_worker.subprocess.Popen",return_value=proc):
                with self.assertRaisesRegex(RuntimeError,"budget breached"):
                    run_render_worker(request,sys.executable,budget)
            proc.kill.assert_called_once()
            self.assertEqual(frame.read_bytes(),b"checkpoint")
            self.assertIn("budget breached",(root/"worker-owned.log").read_text(encoding="utf-8"))
