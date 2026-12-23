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


def test_rings_and_arc():
    found = lin.rings(lin.ring_demo(42, .35), 20, 80, 50, float)
    assert len(found) == 2
    circle, arc = sorted(found, key=lambda a: a[0])
    assert np.allclose(circle[:3], (104.5,139.5,60), atol=.5)
    assert circle[4] == 360
    assert np.allclose(arc[:3], (289.5,169.5,45), atol=.5)
    assert 195 <= arc[4] <= 230
    fixed = lin.rings(lin.ring_demo(42, .35), 60, 60, 50, float)
    assert len(fixed) == 1 and fixed[0][2] == 60
    assert not lin.rings(np.zeros((40,60)), 6, 12, 50, float)


def test_anomaly_weights_and_direction_reversal():
    lines = [[(0,0),(100,0)], [(50,-50),(50,50)]]
    for weights in [(1,0,0), (0,1,0), (0,0,1), (1,1,1)]:
        values, _ = lin.anomaly(lines, [(50,0)], 200, weights, float)
        assert np.isclose(values[0,0], 100)
    parallel = [lines[0],lines[0][::-1]]
    values, _ = lin.anomaly(parallel, [], 200, (0,0,1), float)
    assert values[0,0] == 0


def test_mask_overlap_crossing_and_deduplication():
    axis = [(0, 0), (100, 0)]
    def query(a, b):
        return [((80, 2), (20, 2)), ((30, 0), (60, 0)), ((50, -10), (50, 10))]
    keep, drop = lin.split_infrastructure(axis, query, 3, 10, 60)
    assert list(map(lin.length, keep)) == [20, 20]
    assert list(map(lin.length, drop)) == [60]
    assert lin.split_infrastructure(axis, query, 3, 10, 61) == ([axis], [])
    assert lin.split_infrastructure(axis, lambda a,b: query(a,b)[-1:], 3, 10, 0) == ([axis], [])
    assert lin.split_infrastructure(axis, lambda a,b: query(a,b)[:1], 1, 10, 0) == ([axis], [])

spec = importlib.util.spec_from_file_location("metrics", Path(__file__).parents[1]/"lineament_metrics.py")
metrics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics)


def test_metrics_lines():
    a = np.array([[179., 1., np.nan, 40.]])
    assert np.allclose(metrics.rotation(a), [[2,2,np.nan,np.nan]],equal_nan=True)
    assert np.allclose(metrics.classes(np.array([2,2,np.nan])),[2,2,np.nan],equal_nan=True)
    assert metrics.classes(np.array([0]*20+[1]))[-1]==6
    y = list(metrics.topology([[(0,0),(2,0)],[(1,0),(1,1)]],{(1,0):{0,1}}))
    assert ((1,0),2,3,"Y") in y
    assert sum(row[-1]=="I" for row in y)==3


def test_ring_families():
    rings = [(12,12,10), (12,12,3), (16,12,2), (25,12,5)]
    assert metrics.ring_relations(rings,lambda:None)[0].tolist()==[1,1,1]
    z = np.zeros((20,30))
    z[:10,:10] = np.nan
    counts,mean,step = metrics.ring_maps(rings,z,10,100)
    assert step==100 and np.isnan(counts[0,0]) and np.isnan(mean[0,1])
    assert counts[1,1]==300 and mean[1,1]==50

spec = importlib.util.spec_from_file_location("trace_analysis", Path(__file__).parents[1]/"trace_analysis.py")
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)


def test_hysteresis_starts_strong_and_cannot_jump_nodata():
    field = np.zeros((31,31))
    field[2:10,8] = 10
    field[10:18,8] = 6
    field[18,8] = np.nan
    field[19:29,8] = 6
    field[2:29,21] = 6
    args = (field,np.zeros_like(field),100,4,float)
    assert lin.extract(*args) == [[(8,2),(8,9)]]
    assert lin.extract(*args,weak_pct=60) == [[(8,2),(8,17)]]


def test_axial_mixture_seam_and_perpendicular_groups():
    data = [1,179,0,2,178,0,89,91,90,88,92,90]
    rows = list(analysis.families(data))
    bootstrap = list(analysis.families(data,replicates=100))
    assert all(0<row[-1]<3 for row in bootstrap)
    assert len({r[0] for r in rows[:6]})==1
    assert len({r[0] for r in rows[6:]})==1
    assert rows[0][0]!=rows[6][0]
    assert all(r[5]==2 and abs(r[3]-50)<.01 and r[4]>99 for r in rows)
    assert list(analysis.families([18]))[0][5]==1
    assert all(r[5]==1 for r in analysis.families([30]*80))


def test_circle_transverse_only():
    assert analysis.crossings((-2,0),(2,0),0,0,1)==2
    assert analysis.crossings((-2,1),(2,1),0,0,1)==0
    assert analysis.crossings((-2,0),(0,0),0,0,1)==1
    assert analysis.crossings((0,0),(0,0),0,0,1)==0


def test_scarp_offset_and_degenerate_profiles():
    x = np.arange(-50.,51.)
    z = x*.1 + np.clip(x*.5,-5,5)
    assert np.allclose(analysis.scarp(x,z)[:2],[10,16])
    assert np.allclose(analysis.scarp(x,z[::-1])[:2],[-10,16])
    assert analysis.scarp(x,2*x+3) is None
    z[5] = np.nan
    assert analysis.scarp(x,z) is None
