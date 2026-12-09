import contextlib
import io
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import export
from mesh import inspect_stl


class ConfigurationTests(unittest.TestCase):
    def test_standalone_scad_defaults_match_exporter(self):
        source = export.MODEL.read_text(encoding="utf-8-sig")
        for name, expected in export.DEFAULTS.items():
            value = re.search(rf"^{name}\s*=\s*(.+?);", source, re.M).group(1)
            self.assertEqual(json.loads(value), expected, name)

    def test_calibration_batch_and_fit_changes_only_mount_and_label(self):
        keys, _ = export.load_keys(export.ROOT / "configs/calibration.json")
        self.assertEqual(len(keys), 9)
        for key, delta in (("fit-000", 0), ("fit-010", .1), ("fit-020", .2)):
            self.assertEqual(keys[key]["socket_fit"], delta)
            self.assertEqual(keys[key]["base_width"], keys["blank"]["base_width"])

    def test_settings_precedence(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "profile.json").write_text(json.dumps({"settings": {"wall": 1.3}, "rows": {"3": {"wall": 1.4}}}))
            config = {"schema_version": 1, "profile": "profile.json", "settings": {"wall": 1.5},
                      "keys": [{"id": "a", "settings": {"wall": 1.6}}, {"id": "b"}]}
            path = folder / "config.json"
            path.write_text(json.dumps(config))
            keys, _ = export.load_keys(path)
            self.assertEqual(keys["a"]["wall"], 1.6)
            self.assertEqual(keys["b"]["wall"], 1.5)

    def test_invalid_geometry_and_unsupported_modes(self):
        cases = [{"width_u": .5}, {"row": 6}, {"wall": True}, {"height": float("nan")},
                 {"legend_mode": "through_cut"}, {"legend": "AB"}, {"legend_depth": 1},
                 {"socket_depth": 8}, {"socket_depth": .05}, {"stem_diameter": 6.05, "socket_fit": .2}, {"socket_fit": 2}, {"stem_diameter": 4},
                 {"legend_y": 5}, {"top_depth": 19}, {"dish_depth": -1}, {"roof": 8}]
        for changes in cases:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                export.validate(export.DEFAULTS | changes)

    def test_bad_ids_duplicates_and_unknown_settings(self):
        profile = export.ROOT / "configs/profiles/cherry-like.json"
        for entries in ([{"id": "../escape"}], [{"id": "con"}], [{"id": "same"}, {"id": "same"}],
                        [{"id": "a", "settings": {"wal": 2}}]):
            with self.subTest(entries=entries), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "config.json"
                path.write_text(json.dumps({"schema_version": 1, "profile": str(profile), "keys": entries}))
                with self.assertRaises(ValueError):
                    export.load_keys(path)

    def test_nonfinite_json_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            path.write_text('{"height": NaN}')
            with self.assertRaises(ValueError):
                export.read_json(path)


class ExportFailureTests(unittest.TestCase):
    def test_success_exit_with_error_diagnostic_is_failure(self):
        result = subprocess.CompletedProcess([], 0, "", "ERROR: Assertion failed")
        with patch.object(export.subprocess, "run", return_value=result), self.assertRaisesRegex(ValueError, "Assertion"):
            export.render("openscad", export.DEFAULTS, Path("missing.stl"))

    def test_missing_output_is_failure(self):
        result = subprocess.CompletedProcess([], 0, "", "")
        with tempfile.TemporaryDirectory() as folder, patch.object(export.subprocess, "run", return_value=result):
            with self.assertRaisesRegex(ValueError, "no STL"):
                export.render("openscad", export.DEFAULTS, Path(folder) / "missing.stl")

    def test_arguments_are_not_shell_commands(self):
        params = export.DEFAULTS | {"legend": '"'}
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "a.stl"
            destination.write_bytes(b"dummy")
            result = subprocess.CompletedProcess([], 0, "", "")
            with patch.object(export.subprocess, "run", return_value=result) as run, patch.object(export, "inspect_stl", return_value={}):
                export.render("C:/path with spaces/openscad.com", params, destination)
            args, kwargs = run.call_args
            self.assertIsInstance(args[0], list)
            self.assertIn('legend="\\\""', args[0])
            self.assertFalse(kwargs.get("shell", False))

    def test_one_piece_mesh_failure_retries_with_cgal(self):
        manifold_log = "Top level object is a 3D object (manifold):"
        failure = ValueError("mesh is not closed with consistent winding")
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "cap.stl"
            destination.write_bytes(b"invalid Manifold mesh")
            with patch.object(export, "render_stl", side_effect=[manifold_log, "CGAL log"]) as render_stl, \
                 patch.object(export, "inspect_stl", side_effect=[failure, {"closed": True}]):
                mesh, log = export.render("openscad", export.DEFAULTS, destination)

        self.assertEqual(mesh, {"closed": True})
        self.assertIn("Retrying with CGAL", log)
        self.assertNotIn("--backend=CGAL", render_stl.call_args_list[0].args[0])
        self.assertIn("--backend=CGAL", render_stl.call_args_list[1].args[0])

    def test_failed_render_keeps_existing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            old = output / "blank.stl"
            old.write_bytes(b"previous model")
            version = subprocess.CompletedProcess([], 0, "OpenSCAD test", "")
            with patch.object(export, "find_openscad", return_value="openscad"), \
                 patch.object(export.subprocess, "run", return_value=version), \
                 patch.object(export, "render", side_effect=ValueError("render failed")), \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = export.main(["--keys", "blank", "--output", folder, "--force"])
            self.assertEqual(code, 1)
            self.assertEqual(old.read_bytes(), b"previous model")
            self.assertFalse(any(output.glob(".export-*")))


class MeshTests(unittest.TestCase):
    def tetra(self, path, open_mesh=False, shift=0):
        a, b, c, d = (0, 0, shift), (1, 0, shift), (0, 1, shift), (0, 0, 1+shift)
        faces = [(a, c, b), (a, b, d), (a, d, c), (b, c, d)]
        if open_mesh:
            faces.pop()
        data = b"\0"*80 + struct.pack("<I", len(faces))
        for tri in faces:
            data += struct.pack("<12fH", 0, 0, 0, *(v for vertex in tri for v in vertex), 0)
        path.write_bytes(data)

    def test_closed_mesh_volume_and_bounds(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.stl"
            self.tetra(path)
            result = inspect_stl(path)
            self.assertAlmostEqual(result["volume_mm3"], 1/6, places=4)
            self.assertEqual(result["components"], 1)

    def test_open_empty_and_off_bed_meshes_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.stl"
            for options in ({"open_mesh": True}, {"shift": 1}):
                self.tetra(path, **options)
                with self.assertRaises(ValueError):
                    inspect_stl(path)
            path.write_bytes(b"")
            with self.assertRaises(ValueError):
                inspect_stl(path)


    def test_legend_may_float_but_never_go_below_bed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "legend.stl"
            self.tetra(path, shift=1)
            self.assertEqual(inspect_stl(path, require_on_bed=False)["components"], 1)
            self.tetra(path, shift=-1)
            with self.assertRaises(ValueError):
                inspect_stl(path, require_on_bed=False)

    def test_disconnected_legends_still_require_closed_positive_components(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "legend.stl"
            self.tetra(path)
            first = path.read_bytes()[84:]
            self.tetra(path, shift=2)
            second = path.read_bytes()[84:]
            header = bytes(80) + struct.pack("<I", 8)
            path.write_bytes(header + first + second)
            with self.assertRaises(ValueError):
                inspect_stl(path)
            self.assertEqual(inspect_stl(path, require_connected=False)["components"], 2)
            inverted = b""
            for offset in range(0, len(second), 50):
                values = list(struct.unpack_from("<12fH", second, offset))
                values[6:9], values[9:12] = values[9:12], values[6:9]
                inverted += struct.pack("<12fH", *values)
            path.write_bytes(header + first + inverted)
            with self.assertRaises(ValueError):
                inspect_stl(path, require_connected=False)


if __name__ == "__main__":
    unittest.main()
