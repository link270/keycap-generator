"""Incremental export ownership and publication failure regressions."""
import contextlib
import ctypes
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_geometry import export


class ExportUpdateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="keycap-update-tests-")
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.output = self.folder / "output"
        self.output.mkdir()
        self.config = self.folder / "config.json"
        self.config.write_text(json.dumps({"schema_version": 1,
            "profile": str(export.ROOT / "configs/profiles/cherry-like.json"),
            "keys": [{"id": key, "settings": {"legend_mode": "multicolor"}} for key in ("a", "b")]}), encoding="utf-8")
        self.generation = "old"
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(export, "find_openscad", return_value="openscad"))
        stack.enter_context(patch.object(export.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "test", "")))
        stack.enter_context(patch.object(export, "render", side_effect=self.render))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(patch.object(export, "write_3mf", side_effect=lambda dest, parts, name: dest.write_text(self.generation + name)))
        self.errors = stack.enter_context(contextlib.redirect_stderr(io.StringIO()))

    def render(self, executable, params, destination):
        destination.write_text(self.generation + params["part"], encoding="utf-8")
        return {"closed": True}, self.generation

    def run_export(self, *arguments):
        return export.main(["--config", str(self.config), "--output", str(self.output), *arguments])

    def contents(self):
        return {p.name: p.read_bytes() for p in self.output.iterdir() if p.is_file()}

    def test_subset_mode_change_retires_old_parts_and_keeps_other_provenance(self):
        self.assertEqual(self.run_export(), 0)
        old = json.loads((self.output / "manifest.json").read_text())
        other = {p.name: p.read_bytes() for p in self.output.glob("b.*")}
        (self.output / "user-notes.txt").write_text("keep")
        # Exercise migration of pre-fix manifests that lack per-key provenance.
        for entry in old["keys"].values():
            entry.pop("provenance")
        (self.output / "manifest.json").write_text(json.dumps(old))
        self.generation = "new"
        self.assertEqual(self.run_export("--keys", "a", "--legend-mode", "recessed", "--force"), 0)
        new = json.loads((self.output / "manifest.json").read_text())
        self.assertEqual(set(new["keys"]), {"a", "b"})
        self.assertEqual(new["keys"]["b"]["provenance"]["generated_utc"], old["generated_utc"])
        self.assertEqual(new["keys"]["b"]["provenance"]["sources"], old["sources"])
        self.assertEqual(new["keys"]["a"]["file"], "a.stl")
        self.assertEqual((self.output / "a.stl").read_text(), "newassembled")
        self.assertEqual({p.name: p.read_bytes() for p in self.output.glob("b.*")}, other)
        self.assertEqual((self.output / "user-notes.txt").read_text(), "keep")
        for role in ("body", "legend"):
            for suffix in ("stl", "log"):
                self.assertFalse((self.output / f"a.{role}.{suffix}").exists())

    def test_split_to_single_retires_assembly_reference(self):
        config = json.loads(self.config.read_text())
        config["keys"] = [{"id": "a", "settings": {"construction": "split", "legend_mode": "blank", "height": 11}}]
        self.config.write_text(json.dumps(config))
        self.assertEqual(self.run_export(), 0)
        self.assertTrue((self.output / "a.assembly.scad").exists())
        config["keys"][0]["settings"]["construction"] = "single"
        self.config.write_text(json.dumps(config))
        self.assertEqual(self.run_export("--force"), 0)
        self.assertEqual(set(self.contents()), {"a.stl", "a.log", "a.3mf", "manifest.json"})

    def test_promotion_failure_restores_files_and_removes_new_outputs(self):
        self.assertEqual(self.run_export(), 0)
        before = self.contents()
        original = Path.replace
        def fail_manifest(source, destination):
            if source.name == "manifest.json" and source.parent.name.startswith(".export-") and not source.parent.name.startswith(".export-backup-"):
                raise PermissionError("simulated promotion failure")
            return original(source, destination)
        with patch.object(Path, "replace", fail_manifest):
            self.assertEqual(self.run_export("--keys", "a", "--legend-mode", "recessed", "--force"), 1)
        self.assertEqual(before, self.contents())
        self.assertFalse(list(self.output.glob(".export-*")))

    @unittest.skipUnless(os.name == "nt", "Windows file-lock regression")
    def test_locked_second_part_leaves_complete_previous_export(self):
        self.assertEqual(self.run_export(), 0)
        before = self.contents()
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        kernel.CreateFileW.restype = ctypes.c_void_p
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = kernel.CreateFileW(str(self.output / "a.legend.stl"), 0x80000000, 0, None, 3, 0x80, None)
        self.assertNotEqual(handle, ctypes.c_void_p(-1).value)
        try:
            self.generation = "new"
            self.assertEqual(self.run_export("--keys", "a", "--force"), 1)
        finally:
            kernel.CloseHandle(handle)
        self.assertEqual(before, self.contents())
        self.assertFalse(list(self.output.glob(".export-*")))

    def test_rollback_failure_keeps_recoverable_backups(self):
        self.assertEqual(self.run_export(), 0)
        before = self.contents()
        original = Path.replace
        def fail(source, destination):
            if source.name == "manifest.json" and source.parent != self.output:
                raise PermissionError("simulated promotion and rollback failure")
            return original(source, destination)
        with patch.object(Path, "replace", fail):
            self.assertEqual(self.run_export("--force"), 1)
        backups = list(self.output.glob(".export-backup-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "manifest.json").read_bytes(), before["manifest.json"])
        self.assertIn(str(backups[0]), self.errors.getvalue())
        for name, data in before.items():
            if name != "manifest.json":
                self.assertEqual((self.output / name).read_bytes(), data)

    def test_untrusted_manifest_path_cannot_remove_outside_file(self):
        self.assertEqual(self.run_export(), 0)
        outside = self.folder / "important.txt"
        outside.write_text("keep")
        manifest = json.loads((self.output / "manifest.json").read_text())
        manifest["keys"]["a"]["parts"]["body"]["file"] = "../important.txt"
        (self.output / "manifest.json").write_text(json.dumps(manifest))
        before = self.contents()
        self.assertEqual(self.run_export("--force"), 1)
        self.assertEqual(self.contents(), before)
        self.assertEqual(outside.read_text(), "keep")

    def test_existing_outputs_still_require_explicit_replacement(self):
        self.assertEqual(self.run_export(), 0)
        before = self.contents()
        self.assertEqual(self.run_export("--keys", "a"), 1)
        self.assertEqual(before, self.contents())

    def test_packaging_failure_preserves_previous_export(self):
        self.assertEqual(self.run_export(), 0)
        before = self.contents()
        with patch.object(export, "write_3mf", side_effect=ValueError("package failed")):
            self.assertEqual(self.run_export("--force"), 1)
        self.assertEqual(before, self.contents())
        self.assertFalse(list(self.output.glob(".export-*")))

    def test_unsafe_package_path_is_rejected(self):
        self.assertEqual(self.run_export(), 0)
        path = self.output / "manifest.json"
        manifest = json.loads(path.read_text())
        manifest["keys"]["a"]["packages"]["assembled"] = "../outside.3mf"
        path.write_text(json.dumps(manifest))
        before = self.contents()
        self.assertEqual(self.run_export("--force"), 1)
        self.assertEqual(before, self.contents())
