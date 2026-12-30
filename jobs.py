"""Single-instance local runner. Only job status metadata survives a restart."""
import hashlib
import json
import secrets
import sqlite3
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ACTIONS = {"write", "research", "extract", "originality", "transcribe"}
ACTIVE = ("queued", "running")


class JobRunner:
    def __init__(self, path, workers=2, capacity=8, timeout=900, ttl=900):
        self.lock = threading.RLock()
        self.slots = threading.BoundedSemaphore(capacity)
        self.pool = ThreadPoolExecutor(max_workers=workers)
        self.timeout, self.ttl = timeout, ttl
        self.processes, self.results = {}, {}
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, kind TEXT, status TEXT, updated REAL)")
        self.db.execute("UPDATE jobs SET status='interrupted' WHERE status IN ('queued','running','completed','failed')")
        self.stop = threading.Event()
        self.cleaner = threading.Thread(target=self._cleanup, daemon=True)
        self.cleaner.start()

    def _cleanup(self):
        while not self.stop.wait(min(60, self.ttl)):
            with self.lock:
                rows = self.db.execute("DELETE FROM jobs WHERE status NOT IN ('queued','running') "
                                       "AND updated < ? RETURNING id", (time.time()-self.ttl,)).fetchall()
                for key, in rows:
                    self.results.pop(key, None)

    def _set(self, key, status):
        self.db.execute("UPDATE jobs SET status=?, updated=? WHERE id=?", (status,time.time(),key))

    def submit(self, kind, payload):
        if kind not in ACTIONS:
            raise ValueError("Unknown job type.")
        if not self.slots.acquire(False):
            raise ValueError("Job queue full. Try again later.")
        token = secrets.token_urlsafe(32)
        key = hashlib.sha256(token.encode()).hexdigest()
        try:
            with self.lock:
                if self.db.execute("SELECT count(*) FROM jobs").fetchone()[0] >= 64:
                    raise ValueError("Clear completed jobs or wait for expiry.")
                self.db.execute("INSERT INTO jobs VALUES (?,?,?,?)",(key,kind,"queued",time.time()))
                self.pool.submit(self._work, key, kind, payload)
        except Exception:
            self.slots.release()
            raise
        return {"token":token,"status":"queued","kind":kind}

    def control(self, token, command):
        if not isinstance(token,str) or command not in ("status","cancel","forget"):
            raise ValueError("Invalid job request.")
        key = hashlib.sha256(token.encode()).hexdigest()
        with self.lock:
            row = self.db.execute("SELECT kind,status FROM jobs WHERE id=?", (key,)).fetchone()
            if not row:
                return {"status":"expired"}
            kind, status = row
            if command != "status" and status in ACTIVE:
                process = self.processes.get(key)
                if process:
                    process.kill()
                status = "cancelled"
                self._set(key, status)
            if command == "forget":
                self.db.execute("DELETE FROM jobs WHERE id=?", (key,))
                self.results.pop(key,None)
                return {"status":"deleted"}
            return {"kind":kind,"status":status,**self.results.get(key,{})}

    def _launch(self, kind):
        return subprocess.Popen([sys.executable, str(Path(__file__).with_name("worker.py")), kind],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))

    def _work(self, key, kind, payload):
        result = {"error":"Worker failed. Check local dependencies and retry."}
        try:
            with self.lock:
                if not self.db.execute("SELECT 1 FROM jobs WHERE id=? AND status='queued'",(key,)).fetchone():
                    return
                proc = self.processes[key] = self._launch(kind)
                self._set(key,"running")
            try:
                output, _ = proc.communicate(payload, timeout=self.timeout)
                if proc.returncode == 0:
                    result = json.loads(output)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
                result = {"error":"Job timed out. Try a smaller input."}
        finally:
            with self.lock:
                self.processes.pop(key,None)
                if self.db.execute("SELECT 1 FROM jobs WHERE id=? AND status IN ('running','queued')",(key,)).fetchone():
                    self.results[key] = result
                    self._set(key,"failed" if "error" in result else "completed")
            self.slots.release()

    def close(self):
        if self.stop.is_set():
            return
        self.stop.set()
        self.cleaner.join()
        with self.lock:
            self.db.execute("UPDATE jobs SET status='interrupted' WHERE status IN ('queued','running')")
            for proc in self.processes.values():
                proc.kill()
        self.pool.shutdown()
        with self.lock:
            self.db.close()
