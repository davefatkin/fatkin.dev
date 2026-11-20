"""scripts/admin-stage: assemble the admin from a pinned, hash-checked Sveltia."""
import base64
import hashlib
import io
import json
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

from support import REPO

STAGE = REPO / "scripts/admin-stage"


def tarball(members: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def integrity(data: bytes) -> str:
    return "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()


FAKE = {"package/dist/sveltia-cms.js": b"// cms", "package/dist/chunks/a.js": b"// chunk"}


class AdminStage(unittest.TestCase):
    def setUp(self):
        (REPO / "tmp").mkdir(exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(dir=REPO / "tmp"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.out = self.tmp / "out"

    def run_stage(self, members, pin_bytes=None):
        data = tarball(members)
        (self.tmp / "cms.tgz").write_bytes(data)
        (self.tmp / "lock.json").write_text(json.dumps(
            {"version": "1.2.3", "integrity": integrity(data if pin_bytes is None else pin_bytes)}))
        return subprocess.run(
            [str(STAGE), "--lock", str(self.tmp / "lock.json"), "--tarball", str(self.tmp / "cms.tgz"),
             "--out", str(self.out)], cwd=REPO, capture_output=True, text=True)

    def test_stages_dist_and_admin_files(self):
        r = self.run_stage(FAKE)
        self.assertEqual(r.returncode, 0, r.stderr)
        for name in ("sveltia-cms.js", "chunks/a.js", "index.html", "config.json"):
            self.assertTrue((self.out / name).is_file(), name)
        self.assertEqual((self.out / "config.json").read_bytes(), (REPO / "admin/config.json").read_bytes())
        self.assertEqual((self.out / "index.html").read_bytes(), (REPO / "admin/index.html").read_bytes())

    def test_wrong_hash_stages_nothing(self):
        r = self.run_stage(FAKE, pin_bytes=b"something else")
        self.assertEqual(r.returncode, 1)
        self.assertIn("integrity mismatch", r.stderr)
        self.assertFalse(self.out.exists())

    def test_wrong_hash_keeps_previous_output(self):
        self.out.mkdir()
        (self.out / "old.txt").write_text("old")
        r = self.run_stage(FAKE, pin_bytes=b"something else")
        self.assertEqual(r.returncode, 1)
        self.assertEqual((self.out / "old.txt").read_text(), "old")

    def test_rejects_paths_outside_package(self):
        r = self.run_stage({**FAKE, "../evil.js": b"// evil"})
        self.assertEqual(r.returncode, 1)
        self.assertFalse(self.out.exists())
        self.assertEqual(list(REPO.glob("tmp/**/evil.js")), [])

    def test_lock_is_pinned(self):
        lock = json.loads((REPO / "admin/sveltia.json").read_text())
        self.assertRegex(lock["version"], r"^\d+\.\d+\.\d+$")
        self.assertTrue(lock["integrity"].startswith("sha512-"))


if __name__ == "__main__":
    unittest.main()
