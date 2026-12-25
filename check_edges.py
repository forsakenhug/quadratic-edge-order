"""Audit quadratic-edge connectivity in a VTK or VTU export."""
import argparse
import json
from itertools import zip_longest
from pathlib import Path
import sys

import meshio


def expected_vtk_edges(rows):
    """Map source [start, mid-edge, end] rows to VTK ordering."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("fixture must be a nonempty JSON array of edge rows")
    edges = []
    for index, row in enumerate(rows, 1):
        if (
            not isinstance(row, list)
            or len(row) != 3
            or any(type(node) is not int or node < 0 for node in row)
            or len(set(row)) != 3
        ):
            raise ValueError(f"fixture row {index} must have three distinct nonnegative integer point IDs")
        start, middle, end = row
        edges.append((start, end, middle))
    return edges


def audit(expected, observed):
    count = 0
    examples = []
    for index, (want, got) in enumerate(zip_longest(expected, observed), 1):
        if want != got:
            count += 1
            if len(examples) < 10:
                examples.append(f"edge {index}: expected {want}, got {got}")
    return count, examples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path, help="exported .vtk or .vtu")
    parser.add_argument("fixture", type=Path, help="JSON rows in [start, mid-edge, end] order")
    args = parser.parse_args()
    try:
        ext = args.mesh.suffix.lower()
        if ext not in {".vtk", ".vtu"}:
            raise ValueError("expected a .vtk or .vtu file")
        expected = expected_vtk_edges(json.loads(args.fixture.read_text(encoding="utf-8-sig")))
        if not args.mesh.is_file():
            raise ValueError("mesh file does not exist")
        try:
            mesh = meshio.read(args.mesh, file_format=ext[1:])
        except SystemExit as error:
            # meshio can print a reader failure and raise SystemExit instead of ReadError.
            raise ValueError("meshio could not read the export") from error
        if any(node >= len(mesh.points) for edge in expected for node in edge):
            raise ValueError("fixture references a point ID outside the export")
        observed = (tuple(int(node) for node in edge) for block in mesh.cells if block.type == "line3" for edge in block.data)
        count, examples = audit(expected, observed)
    except (OSError, ValueError, meshio.ReadError) as error:
        print(f"Could not check: {error}", file=sys.stderr)
        return 2
    if count:
        for line in examples:
            print(line)
        print(f"{count} quadratic edge(s) differ")
        return 1
    print(f"Verified {len(expected)} quadratic edge(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
