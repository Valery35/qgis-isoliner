# SPDX-License-Identifier: GPL-2.0-or-later
import numpy as np
from grid_isolines.grading import Design, DEFAULTS, volumes

GT = (0, 1, 0, 101, 0, -1)
POLY = [(40,40),(60,40),(60,60),(40,60)]
LINE = [(30.5,50.5),(70.5,50.5)]


def design(kind, points=POLY, base=None, **kw):
    opts = dict(DEFAULTS, points=points, kind=kind)
    opts.update(kw)
    return Design(np.zeros((101,101)) if base is None else base, GT, opts)


def test_pad():
    a, clipped = design("pad", z=5).render()
    assert not clipped and a[50,50] == 5 and a[50,60] == 4.75 and a[50,70] == 0
    assert design("pad", z=5, reach=6).render()[1]
    a, _ = design("pad", z=5, az=90, grade=10).render()
    assert abs(a[50,50]-3.95)<1e-8
    assert abs(a[50,60]-2.75)<1e-8


def test_cut_and_fill():
    assert not design("fill",z=-5).render()[0].any()
    assert not design("cut",z=5).render()[0].any()
    z = design("pit",z=-10,cut=1,step=5,berm=3).render()[0]
    assert np.all(z[50,65:68]==-5)
    assert np.array_equal(-z,design("dump",z=10,fill=1,step=5,berm=3).render()[0])


def test_axes():
    a, _ = design("road",LINE,z=5,end=1,grade=2).render()
    assert a[50,50]==3 and abs(a[52,50]-2.96)<1e-8
    assert not design("dam",LINE,z=-1,end=-3).render()[0].any()
    assert not design("channel",LINE,z=1,end=3).render()[0].any()
    assert design("channel",LINE,z=-1,end=-3).render()[0][50,50]==-2


def test_brush():
    a = design("brush",LINE,lift=-2).render()[0]
    assert a[50,50]==-2 and a[55,50]==0
    a[50,50]=10
    a[51,51]=np.nan
    s = design("smooth",[(50.5,50.5)],base=a).render()[0]
    assert s[50,50]<10 and np.isnan(s[51,51]) and s[50,30]==a[50,30]


def test_balanced():
    base = np.tile(np.arange(101)*.1,(101,1))
    d = design("pad",base=base)
    h = d.balance(.85,10)
    z, clipped = d.render(h)
    cut, fill = volumes(z-base,1)
    assert not clipped and abs(cut*.85-fill-10)<.01


def test_no_islands():
    base = np.zeros((101,101))
    base[50,80] = -40
    z, _ = design("fill",base=base,z=2).render()
    assert z[50,80]==-40
