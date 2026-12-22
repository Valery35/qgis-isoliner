# SPDX-License-Identifier: GPL-2.0-or-later
import importlib.util
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location("lineaments", Path(__file__).parents[1]/"lineaments.py")
lin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lin)


def test_reference_network():
    z, truth = lin.demo(42, .35)
    raw = lin.extract(*lin.gradients(z, 10, 10, 2), 95, 12, float)
    paths = list(lin.merge(raw, 25, 10, 2, float))
    assert len(paths) == 3
    bearings = [lin.bearing([(x,-y) for x,y in path]) for path in paths]
    assert np.allclose(sorted(bearings), sorted(map(lin.bearing, truth)), atol=1)


def test_no_edges_at_nodata():
    flat = np.ones((100, 100))
    flat[:, 30:40] = np.nan
    assert not lin.extract(*lin.gradients(flat, 1, 1, 2), 90, 4, float)


def test_square_conservation_and_axis():
    lines = [[(0,0), (1000,1000)], [(500,1000), (500,0)]]
    grid, _ = lin.density(lines, None, 250, float)
    assert np.isclose(grid.sum()*.25**2, 1+np.sqrt(2))
    assert lin.bearing(lines[1]) == lin.bearing(lines[1][::-1]) == 0
    assert len(list(lin.merge(lines, 1000, 5, 100, float))) == 2
