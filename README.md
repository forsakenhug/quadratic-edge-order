# Quadratic Edge Order

Check if a VTK export put the mid-edge point in the wrong slot. A file can
load successfully even when a quadratic edge connects the wrong endpoints.

Put the expected source connectivity in JSON, one
`[start, mid_edge, end]` row per quadratic edge:

```json
[[0, 1, 2], [2, 3, 4]]
```

Install the dependencies in an isolated Python environment and check the export:

```sh
python -m pip install -r requirements.txt
python check_edges.py exported.vtu source-edges.json
python -m unittest -v
```

VTK's [quadratic edge definition](https://vtk.org/doc/nightly/html/classvtkQuadraticEdge.html)
puts the mid-edge point last, so these rows should be exported as
`[0, 2, 1]` and `[2, 4, 3]`.

The checker reads .vtk and .vtu files with meshio, filters their
`line3` cells, and compares their order to the JSON contract. The fixture
must use the point IDs in the exported point table and the order of
quadratic edges before export. The check cannot infer which point is
a midpoint from its coordinates, and it does not repair files or
validate other cell types. Curved edges work because the check uses
connectivity, not geometric position.

Exit 0 means a match, 1 means one or more edges differ, and 2 means
invalid input. It prints up to ten mismatches and does not modify the mesh.

### Verified on a real export

For [sigmaepsilon.mesh #189](https://github.com/sigma-epsilon/sigmaepsilon.mesh/issues/189),
the optional `examples/reproduce_sigma.py` uses the real `PolyData.to_pv()`
path and saves and reloads the resulting VTU. With sigmaepsilon.mesh at
[3f505e6](https://github.com/sigma-epsilon/sigmaepsilon.mesh/tree/3f505e6d37080907ad52ca13098d02cc0e90c48c),
PyVista 0.49.3 and VTK 9.7.3, a straight two-unit edge had IDs `[0,1,2]`
and was reported as length 3. The control VTU swapped the middle and final
IDs and measured length 2. Testing this reproducer requires those two
additional Python packages from the sigmaepsilon.mesh checkout and PyVista;
they are not needed to run the checker.

```sh
python examples/reproduce_sigma.py
python check_edges.py .qa/upstream.vtu .qa/expected.json  # exits 1
python check_edges.py .qa/control.vtu .qa/expected.json   # exits 0
```

This verifies the export path, not the library's import path or an upstream fix.
