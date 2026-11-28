import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class InitTests(unittest.TestCase):
    def test_agent_start_resume_and_repeat(self):
        with tempfile.TemporaryDirectory() as folder:
            cli = [sys.executable, "-m", "job_engine", "--workspace", folder, "init"]

            def run(*args, **answers):
                output = subprocess.check_output(cli + list(args), input=json.dumps(answers), text=True)
                return json.loads(output)

            self.assertEqual(run()["field"], "cutoff_days")
            self.assertEqual(run("--answers", cutoff_days="12")["field"], "fresh_days")
            self.assertEqual(run()["field"], "fresh_days")
            result = run("--answers", "--accept-defaults", desired_roles="Nurse", employment_types="both")
            self.assertEqual(result["status"], "complete")
            path = Path(result["profile"])
            profile = json.loads(path.read_text())
            self.assertEqual((profile["cutoff_days"], profile["fresh_days"]), (12, 3))
            self.assertEqual(profile["employment_types"], ["full_time", "contract"])
            before = path.read_bytes()
            self.assertEqual(run()["status"], "complete")
            self.assertEqual(path.read_bytes(), before)
