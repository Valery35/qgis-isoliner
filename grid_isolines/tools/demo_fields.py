# -*- coding: utf-8 -*-
#
# Isoliner - грид и изолинии (QGIS).
# © 2026 ООО «Информ++» (www.informpp.ru).
# SPDX-License-Identifier: GPL-2.0-or-later
#
"""Поля с пространственной структурой для демо-генераторов, без QGIS.

Перенесены из algorithms.py (_demo_field, _demo_sample, _demo_values)
без изменений, там они остались под прежними именами импортом отсюда.
Порядок обращений к генератору rng тот же, поэтому демо с зерном дают
те же числа.
"""

import numpy as np


def demo_field(rng, G, w):
    """Коррелированное поле GxG: белый шум, сглаженный скользящим средним
    (окно 2w+1, три прохода ≈ гауссово ядро). Края корректируются делением
    на количество валидных отсчётов. Возвращает поле со средним 0 и ст.откл. 1."""
    f = rng.standard_normal((G, G))
    k = np.ones(2 * w + 1)
    d = np.convolve(np.ones(G), k, "same")
    for _ in range(3):
        f = np.apply_along_axis(lambda m: np.convolve(m, k, "same"), 0, f) / d[:, None]
        f = np.apply_along_axis(lambda m: np.convolve(m, k, "same"), 1, f) / d[None, :]
    s = f.std() or 1.0
    return (f - f.mean()) / s


def demo_sample(f, xs, ys, xmin, xmax, ymin, ymax):
    """Билинейная выборка значений поля f в точках (xs, ys)."""
    G = f.shape[0]
    fx = (xs - xmin) / ((xmax - xmin) or 1.0) * (G - 1)
    fy = (ys - ymin) / ((ymax - ymin) or 1.0) * (G - 1)
    x0 = np.clip(np.floor(fx).astype(int), 0, G - 1)
    x1 = np.clip(x0 + 1, 0, G - 1)
    y0 = np.clip(np.floor(fy).astype(int), 0, G - 1)
    y1 = np.clip(y0 + 1, 0, G - 1)
    tx = fx - x0
    ty = fy - y0
    v0 = f[y0, x0] * (1 - tx) + f[y0, x1] * tx
    v1 = f[y1, x0] * (1 - tx) + f[y1, x1] * tx
    return v0 * (1 - ty) + v1 * ty


def demo_values(rng, G, w, xs, ys, ext, vmin, vmax, nf):
    """Сгенерировать значения в [vmin, vmax] с пространственной структурой:
    сглаженное поле (структура) + независимый шум (наггет долей nf дисперсии)."""
    field = demo_field(rng, G, w)
    s = demo_sample(field, xs, ys, ext[0], ext[1], ext[2], ext[3])
    mean = 0.5 * (vmin + vmax)
    tstd = 0.25 * (vmax - vmin)
    struct = s * (np.sqrt(max(1.0 - nf, 0.0)) * tstd)
    noise = rng.standard_normal(len(xs)) * (np.sqrt(max(nf, 0.0)) * tstd)
    return np.clip(mean + struct + noise, vmin, vmax)

def demo_axis_intervals(axis, surfaces, extent, codes):
    """Intersect the measured-depth polyline with a stack of bilinear demo grids."""
    xmin, xmax, ymin, ymax = extent
    ny, nx = surfaces[0].shape
    grid = np.stack(surfaces)
    intervals = []
    for start, end in zip(axis, axis[1:]):
        md, x, y, z = start
        md1, x1, y1, z1 = end
        u, v = (x-xmin)*(nx-1)/(xmax-xmin), (y-ymin)*(ny-1)/(ymax-ymin)
        du, dv = (x1-x)*(nx-1)/(xmax-xmin), (y1-y)*(ny-1)/(ymax-ymin)
        cuts = {0.0, 1.0}
        for origin, delta, size in ((u, du, nx), (v, dv, ny)):
            if delta:
                low, high = sorted((origin, origin + delta))
                for edge in range(max(0, int(np.ceil(low))), min(size, int(np.floor(high))+1)):
                    cuts.add(float(np.clip((edge-origin)/delta, 0, 1)))
        bounds = sorted(cuts)
        for left, right in zip(bounds, bounds[1:]):
            middle = (left+right)/2
            uu, vv = u+du*middle, v+dv*middle
            if not (0 <= uu <= nx-1 and 0 <= vv <= ny-1):
                continue
            i, j = min(int(uu), nx-2), min(int(vv), ny-2)

            def residual(t):
                a, b = u+du*t-i, v+dv*t-j
                top = ((1-b)*((1-a)*grid[:,j,i]+a*grid[:,j,i+1])
                       + b*((1-a)*grid[:,j+1,i]+a*grid[:,j+1,i+1]))
                return z+(z1-z)*t-top

            # In one cell each residual is quadratic along a straight segment.
            c, mid, last = residual(left), residual(middle), residual(right)
            quadratic = 2*(last+c-2*mid)
            linear = last-c-quadratic
            crossings = [left, right]
            for a, b, c0 in zip(quadratic, linear, c):
                if abs(a) < 1e-10:
                    roots = [-c0/b] if abs(b) > 1e-12 else []
                else:
                    roots = np.roots([a, b, c0])
                for root in roots:
                    if abs(np.imag(root)) < 1e-10 and 0 < np.real(root) < 1:
                        crossings.append(left+(right-left)*float(np.real(root)))
            crossings.sort()
            for t0, t1 in zip(crossings, crossings[1:]):
                bed = np.count_nonzero(residual((t0+t1)/2) < 0)
                if bed >= len(codes) or t1 <= t0:
                    continue
                frm, to = md+(md1-md)*t0, md+(md1-md)*t1
                if intervals and intervals[-1][2] == codes[bed] and abs(intervals[-1][1]-frm) < 1e-8:
                    intervals[-1] = (intervals[-1][0], to, codes[bed])
                else:
                    intervals.append((frm, to, codes[bed]))
    return [(round(a, 2), round(b, 2), code) for a,b,code in intervals if round(b, 2)>round(a, 2)]
