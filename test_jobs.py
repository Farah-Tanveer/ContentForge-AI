import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from jobs import JobRunner


def wait(runner, token, status):
    deadline = time.monotonic()+20
    while time.monotonic()<deadline:
        result = runner.control(token,"status")
        if result["status"] == status:
            return result
        time.sleep(.025)
    raise AssertionError(result)


def slow(_):
    return subprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"],
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE)


class Jobs(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.file = Path(directory.name)/"queue.db"
        self.runner = JobRunner(self.file, workers=1,capacity=2)
        self.addCleanup(self.runner.close)

    def test_cancel_and_bounds(self):
        q = self.runner
        q._launch = slow
        first = q.submit("research",b"secret")["token"]
        wait(q,first,"running")
        second = q.submit("research",b"secret")["token"]
        self.assertEqual(q.control(second,"status")["status"],"queued")
        with self.assertRaises(ValueError):
            q.submit("write",b"")
        self.assertEqual(q.control(second,"cancel")["status"],"cancelled")
        self.assertEqual(q.control(first,"cancel")["status"],"cancelled")
        self.assertNotIn(b"secret",self.file.read_bytes())
        self.assertNotIn(first.encode(),self.file.read_bytes())
        self.assertEqual(q.control("other","status")["status"],"expired")

    def test_real_worker_and_deletion(self):
        q=self.runner
        data={"action":"originality","brief":{"body":"one","references":"two"}}
        key=q.submit("originality",json.dumps(data).encode())["token"]
        self.assertIn("five words",wait(q,key,"failed")["error"])
        q.control(key,"forget")
        self.assertEqual(q.control(key,"status")["status"],"expired")

    def test_timeout_and_restart(self):
        q=self.runner
        q.timeout=.15
        q._launch=slow
        key=q.submit("write",b"")["token"]
        self.assertIn("timed out",wait(q,key,"failed")["error"])
        q.close()
        recovered=JobRunner(self.file)
        self.addCleanup(recovered.close)
        self.assertEqual(recovered.control(key,"status")["status"],"interrupted")
