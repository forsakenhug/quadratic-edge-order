import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import meshio
import numpy as np


CLI = Path(__file__).with_name("check_edges.py")


class EdgeOrderTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.fixture = self.base / "expected.json"
        self.fixture.write_text(json.dumps([[0, 1, 2], [2, 3, 4]]), encoding="utf-8")
        self.points = np.array([[0.0, 0, 0], [1, 0, 0], [2, 0, 0], [3, 1, 0], [4, 0, 0]])

    def check(self, rows, ext="vtu", binary=True, cell="line3"):
        path = self.base / f"sample.{ext}"
        meshio.write(path, meshio.Mesh(self.points, [(cell, rows)]), binary=binary)
        return subprocess.run(
            [sys.executable, str(CLI), str(path), str(self.fixture)],
            check=False, text=True, capture_output=True,
        )

    def test_valid_vtu_preserves_a_curved_edge(self):
        result = self.check([[0, 2, 1], [2, 4, 3]])
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_legacy_vtk_ascii_works(self):
        result = self.check([[0, 2, 1], [2, 4, 3]], ext="vtk", binary=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_midpoint_in_the_middle_is_not_vtk_order(self):
        result = self.check([[0, 1, 2], [2, 4, 3]])
        self.assertEqual(result.returncode, 1)
        self.assertIn("edge 1: expected (0, 2, 1), got (0, 1, 2)", result.stdout)

    def test_direction_is_preserved(self):
        self.assertEqual(self.check([[2, 0, 1], [2, 4, 3]]).returncode, 1)

    def test_missing_quadratic_edges_do_not_pass(self):
        self.assertEqual(self.check([[0, 2], [2, 4]], cell="line").returncode, 1)

    def test_extra_quadratic_edge_is_a_mismatch(self):
        self.assertEqual(self.check([[0, 2, 1], [2, 4, 3], [4, 0, 3]]).returncode, 1)

    def test_invalid_fixture_and_missing_point_raise_input_error(self):
        for fixture in ([[0, True, 2]], [[0, 0, 2]], [[0, 1, 5]], []):
            with self.subTest(fixture=fixture):
                self.fixture.write_text(json.dumps(fixture), encoding="utf-8")
                self.assertEqual(self.check([[0, 2, 1], [2, 4, 3]]).returncode, 2)


if __name__ == "__main__":
    unittest.main()
