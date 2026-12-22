"""Offline CLI tests with synthetic placeholders only. No native engine or answer key."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class Exchange(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        shutil.copyfile(Path(__file__).with_name("g3_adapter.py"), self.root / "g3_adapter.py")
        blind = self.root / "blind"
        blind.mkdir()
        cases = [{"id": f"{p}{i:02d}", "family": family, "data": {"dummy": i}}
                 for p, family, n in (("S", "SPELL", 16), ("C", "CAPS", 16), ("M", "MATH", 10),
                                      ("B", "BASE", 10), ("D", "SERIES", 12)) for i in range(1, n+1)]
        (blind / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
        (blind / "RULES.md").write_bytes(b"Transport placeholders only\n")
        self.call(0, "export", "request.json")
        raw = (self.root / "request.json").read_bytes()
        req = json.loads(raw)
        log = b"synthetic local transport fixture\n"
        self.log = self.root / "reply.json.log"
        self.log.write_bytes(log)
        self.key = self.root / "reply.json"
        self.out = self.root / "predictions.json"
        self.body = dict(protocol=req["protocol"], publication="HOLD", request_sha256=sha(raw),
                         dataset_sha256=sha((blind / "cases.json").read_bytes()),
                         run=dict(engine="MOCK", build="dummy", run_id="transport-only",
                                  exit_code=0, log_sha256=sha(log)),
                         results=[dict(id=r["id"], case_sha256=r["case_sha256"], answer="")
                                  for r in reversed(req["cases"])])

    def call(self, expected, *args):
        proc = subprocess.run([sys.executable, "-I", "-B", "g3_adapter.py", *args],
                              cwd=self.root, capture_output=True, timeout=20)
        self.assertEqual(proc.returncode, expected, proc.stderr)
        return json.loads(proc.stdout if expected == 0 else proc.stderr)

    def ingest(self, expected=2, raw=None):
        self.key.write_bytes(raw or json.dumps(self.body).encode())
        receipt = self.call(expected, "import", self.key.name, self.out.name)
        if expected:
            self.assertFalse(self.out.exists())
            self.assertIn("rejected", receipt)
        return receipt

    def test_import_and_exclusive_output(self):
        self.body["results"][0]["answer"] = "X y"
        receipt = self.ingest(0)
        self.assertEqual(receipt["adapter_native_execution"], "NOT_RUN")
        self.assertEqual(receipt["qualification"], "UNVERIFIED")
        self.assertEqual(receipt["predictions_sha256"], sha(self.out.read_bytes()))
        obj = json.loads(self.out.read_bytes())
        self.assertEqual((len(obj), obj["S01"], obj["D12"]), (64, "", "X y"))
        self.call(2, "import", self.key.name, self.out.name)
        self.assertEqual(obj, json.loads(self.out.read_bytes()))
        self.call(2, "export", "request.json")

    def test_schema_and_identity(self):
        rows = self.body["results"]
        for obj, key, value in [(self.body, "publication", "RELEASE"), (self.body, "protocol", "x"),
                                (self.body, "request_sha256", "0"*64), (self.body, "dataset_sha256", "0"*64),
                                (self.body, "results", rows[:-1]), (rows[0], "case_sha256", rows[1]["case_sha256"]),
                                (rows[0], "id", rows[1]["id"]), (rows[0], "id", "NA"), (rows[0], "answer", 0),
                                (self.body["run"], "exit_code", 1), (self.body["run"], "exit_code", False),
                                (self.body["run"], "engine", " "), (self.body["run"], "build", ""),
                                (self.body["run"], "run_id", None)]:
            with self.subTest(field=key):
                old = obj[key]
                obj[key] = value
                self.ingest()
                obj[key] = old
        self.ingest(raw=b'{"publication":"HOLD",' + json.dumps(self.body).encode()[1:])
        self.body["qualification"] = "PASS"
        self.ingest()

    def test_log_and_source_binding(self):
        log = self.log.read_bytes()
        self.log.write_bytes(log + b"x")
        self.ingest()
        self.log.unlink()
        self.ingest()
        self.log.write_bytes(log)
        (self.root / "blind" / "RULES.md").write_bytes(b"revised rules")
        self.ingest()


if __name__ == "__main__":
    unittest.main(verbosity=2)
