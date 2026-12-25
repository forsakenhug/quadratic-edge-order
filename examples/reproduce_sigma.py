from pathlib import Path

import numpy as np
import pyvista as pv
from sigmaepsilon.mesh import CartesianFrame, PointData, PolyData
from sigmaepsilon.mesh.cells import L3

out = Path(".qa")
out.mkdir(exist_ok=True)
points = np.array([[0.0, 0, 0], [1, 0, 0], [2, 0, 0]])
frame = CartesianFrame(dim=3)
source = PolyData(PointData(x=points, frame=frame), L3(topology=np.array([[0, 1, 2]]), frames=frame))
wrong = source.to_pv()
if isinstance(wrong, (list, tuple, pv.MultiBlock)):
    wrong = wrong[0]
control = pv.UnstructuredGrid(np.array([3, 0, 2, 1]), np.array([pv.CellType.QUADRATIC_EDGE]), points)
for grid, name, node_ids, length in (
    (wrong, "upstream", [0, 1, 2], 3.0),
    (control, "control", [0, 2, 1], 2.0),
):
    grid.save(out / f"{name}.vtu")
    readback = pv.read(out / f"{name}.vtu")
    observed = readback.get_cell(0).point_ids
    measured = float(readback.compute_cell_sizes().cell_data["Length"][0])
    print(f"{name}: point IDs {observed}, measured length {measured}")
    assert observed == node_ids and np.isclose(measured, length), (observed, measured)
(out / "expected.json").write_text("[[0,1,2]]\n", encoding="utf-8")
