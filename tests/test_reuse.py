import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from asset_cache import AssetCache, ProjectError


class ReuseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.source = self.file("sources/a.mov", b"raw")
        self.cache = AssetCache(self.root)
        self.recipe = dict(folder="assets/generated/screenshots", suffix=".png",
                           version="frame-v1", inputs=[self.source], settings={"ms": 100})
        self.calls = 0

    def file(self, name, data):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    def render(self, out):
        self.calls += 1
        out.write_bytes(b"frame")

    def run_script(self, *args):
        return subprocess.check_output([sys.executable, "-B", SCRIPTS / args[0], self.root,
                                        *args[1:]], text=True)

    def test_reuse_across_runs_and_compositions(self):
        original = self.cache.build(self.render, **self.recipe)
        for slug in ["first", "second"]:
            path = AssetCache(self.root).build(self.render, **self.recipe)
            links = {"assets/frame.png": path.relative_to(self.root / "assets").as_posix()}
            self.file(f"compositions/{slug}/shared-assets.json", json.dumps({"links": links}).encode())
        self.run_script("sync_shared_assets.py", "--apply")
        for slug in ["first", "second"]:
            self.assertTrue(original.samefile(self.root / f"compositions/{slug}/assets/frame.png"))
        self.assertEqual(self.calls, 1)
        self.assertIn("0 missing manifest", self.run_script("dedupe_assets.py", "--audit"))

    def test_invalidation(self):
        path = self.cache.build(self.render, **self.recipe)
        for change in (dict(version="v2"), dict(settings={"ms": 200})):
            self.assertIsNone(self.cache.lookup(**{**self.recipe, **change}))
        self.source.write_bytes(b"new")
        self.assertNotEqual(path, self.cache.build(self.render, **self.recipe))

    def test_caption_revision(self):
        for captions in [["one","two"], ["one","three"]]:
            for text in captions:
                self.cache.build(self.render, folder="work/cache/captions", suffix=".png",
                                 version="text-v1", inputs=[], settings={"text": text})
        self.assertEqual(self.calls, 3)

    def test_failure_and_recovery(self):
        path = self.cache.build(self.render, **self.recipe)
        def fail(out):
            out.write_bytes(b"incomplete")
            raise RuntimeError()
        with self.assertRaises(RuntimeError):
            self.cache.build(fail, force=True, **self.recipe)
        self.assertEqual(self.cache.lookup(**self.recipe), path)
        path.write_bytes(b"bad")
        self.cache.build(self.render, **self.recipe)
        self.assertEqual(path.read_bytes(), b"frame")
        path.unlink()
        self.cache.build(self.render, **self.recipe)
        self.assertEqual(self.calls, 3)

    def test_protected_paths(self):
        (self.root / "work").symlink_to(self.root / "sources")
        with self.assertRaises(ProjectError):
            AssetCache(self.root)
        with self.assertRaises(ProjectError):
            self.cache.build(self.render, **{**self.recipe, "folder": "sources"})

    def test_audit_and_link_safety(self):
        protected = []
        for name in ["work/frame.png", "compositions/a/assets/frame.png"]:
            protected.append(self.file(name, b"frame"))
        for name in ["assets/a.mov", "compositions/a/assets/a.mov"]:
            protected.append(self.file(name, b"raw"))
        for name in ["work/v1/a.png", "work/v2/b.png"]:
            self.file(name, b"caption")
        for folder, width in [("work", 960), ("assets", 1920)]:
            self.file(folder + "/s020.png", b"\x89PNG\r\n\x1a\n" + bytes(8) + struct.pack(">II", width, 1080))
        logo = self.file("assets/logo.png", b"logo")
        os.link(logo, self.root / "compositions/a/assets/logo.png")
        def snapshot():
            return {p: (p.stat().st_ino, p.stat().st_mtime_ns) for p in self.root.rglob("*")}
        before = snapshot()
        report = self.run_script("dedupe_assets.py", "--audit")
        for tag in ["work-repeat", "source-match", "possible-variant", "no-manifest-entry",
                    "2 extra identical files", "1 additional hard links"]:
            self.assertIn(tag, report)
        self.assertEqual(before, snapshot())
        self.run_script("dedupe_assets.py", "--apply")
        self.assertTrue(all(p.stat().st_nlink == 1 for p in protected + [self.source]))
