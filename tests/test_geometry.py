"""Opt-in geometry regression: KEYCAP_RENDER_TESTS=1 python -m unittest discover -s tests."""
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import export


def triangles(path):
    data = path.read_bytes()
    return [[tuple(values[j:j+3]) for j in (3, 6, 9)]
            for i in range(struct.unpack_from("<I", data, 80)[0])
            for values in [struct.unpack_from("<12fH", data, 84+50*i)]]


def surfaces(mesh, x, y):
    """Vertical ray intersections with triangles, deduplicated at shared edges."""
    hits = set()
    for a, b, c in mesh:
        denominator = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(denominator) < 1e-12:
            continue
        u = ((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/denominator
        v = ((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/denominator
        w = 1-u-v
        if min(u, v, w) >= -1e-8:
            hits.add(round(u*a[2]+v*b[2]+w*c[2], 4))
    return sorted(hits)


@unittest.skipUnless(os.environ.get("KEYCAP_RENDER_TESTS") == "1", "Set KEYCAP_RENDER_TESTS=1 to render geometry")
class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="keycap-tests-")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.models = {}
        cls.metrics = {}
        cases = {
            "nominal": {"legend_mode": "blank", "socket_fit": 0, "orientation": "upright"},
            "loose": {"legend_mode": "blank", "socket_fit": .2, "orientation": "upright"},
            "recessed": {"socket_fit": 0, "orientation": "upright"},
            "front": {"legend_mode": "blank", "socket_fit": 0},
        }
        for name, changes in cases.items():
            path = Path(cls.temp.name) / f"{name}.stl"
            cls.metrics[name], _ = export.render(export.find_openscad(), export.DEFAULTS | changes, path)
            cls.models[name] = triangles(path)

    def test_socket_size_depth_and_closed_diagonal(self):
        for point in ((2.11, .1), (1.5, .62)):
            self.assertLessEqual(surfaces(self.models["nominal"], *point)[0], export.DEFAULTS["entry_chamfer"]+.01)
            self.assertAlmostEqual(surfaces(self.models["loose"], *point)[0], 3.8, places=3)
        self.assertAlmostEqual(surfaces(self.models["nominal"], .1, .1)[0], 3.8, places=3)
        self.assertAlmostEqual(surfaces(self.models["nominal"], 1.5, 1.5)[0], 0, places=3)
        self.assertEqual(self.metrics["nominal"]["bounds_mm"], self.metrics["loose"]["bounds_mm"])
        self.assertGreater(self.metrics["nominal"]["volume_mm3"], self.metrics["loose"]["volume_mm3"])

    def test_hollow_shell_and_roof_thickness(self):
        heights = surfaces(self.models["nominal"], 4, .1)
        self.assertEqual(len(heights), 2)
        self.assertGreater(heights[0], 0)
        self.assertAlmostEqual(heights[1]-heights[0], export.DEFAULTS["roof"], places=3)

    def test_recess_follows_surface_at_constant_depth(self):
        depths = []
        for x in (-1.5, -.75, 0, .75, 1.5):
            for y in (-1.5, -.75, 0, .75, 1.5):
                depth = surfaces(self.models["nominal"], x, y)[-1]-surfaces(self.models["recessed"], x, y)[-1]
                self.assertTrue(abs(depth) < .002 or abs(depth-.6) < .002, depth)
                depths.append(depth)
        self.assertTrue(any(d > .5 for d in depths))
        self.assertLess(self.metrics["recessed"]["volume_mm3"], self.metrics["nominal"]["volume_mm3"])

    def test_orientation_preserves_volume_and_puts_front_on_bed(self):
        self.assertAlmostEqual(self.metrics["front"]["volume_mm3"], self.metrics["nominal"]["volume_mm3"], places=2)
        self.assertAlmostEqual(self.metrics["front"]["bounds_mm"][0][2], 0, places=4)
        area = 0
        for a, b, c in self.models["front"]:
            if max(abs(v[2]) for v in (a,b,c)) < .002:
                area += abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
        self.assertGreater(area, 100, "Front should have a real contact face, not an edge")


if __name__ == "__main__":
    unittest.main()
