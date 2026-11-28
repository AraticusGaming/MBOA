"""Edge quality checks for terrain masks (bool images, True = terrain incl. fringe).

square_corners(b): exact 90 deg corners with both arms >= 3px (both polarities)  [forest v3]
staircases(b):     stair-step / scalloped diagonals - an edge whose overall direction is diagonal
                   but which oscillates in and out with a tile-ish period. Method: for sample points
                   on the boundary, take the connected boundary run within RADIUS px, PCA-align it,
                   fit a quadratic (so smooth curves and big rounded corners are not flagged) and
                   flag the run if the residual RMS > RMS_MAX while the run is long and diagonal
                   (not explained by one corner: a two-line fit must also fail; and the residual
                   must alternate in/out at least 4 times = repeated steps).
"""
import math

import numpy as np

RADIUS = 26
RMS_MAX = 1.6
ANGLE = (22, 68)   # deg from the x axis that counts as "diagonal"
MIN_SPAN = 40      # px along the run


def square_corners(b):
    H, W = b.shape; hits = []
    for grid, kind in ((b, "outer"), (~b, "inner")):
        for y in range(1, H - 3):
            for x in range(1, W - 3):
                for dx in (1, -1):
                    for dy in (1, -1):
                        xs = [x + dx * k for k in range(3)]; ys = [y + dy * k for k in range(3)]
                        if min(xs + ys) < 1 or max(xs) >= W - 1 or max(ys) >= H - 1: continue
                        if not all(grid[j, i] for j in ys for i in xs): continue
                        if any(grid[y - dy, i] for i in xs + [x - dx]): continue
                        if any(grid[j, x - dx] for j in ys): continue
                        hits.append((x, y, kind))
    return hits


def boundary(b):
    p = np.pad(b, 1, mode="edge")
    inner = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return b & ~inner


def _run(bd, y, x, r):
    """8-connected boundary pixels reachable from (y,x) without leaving the disk of radius r."""
    H, W = bd.shape
    seen = {(y, x)}; st = [(y, x)]
    while st:
        cy, cx = st.pop()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ny, nx = cy + dy, cx + dx
                if (ny, nx) in seen or not (0 <= ny < H and 0 <= nx < W) or not bd[ny, nx]:
                    continue
                if (ny - y) ** 2 + (nx - x) ** 2 > r * r:
                    continue
                seen.add((ny, nx)); st.append((ny, nx))
    return np.array(list(seen), float)


def _alternations(u, res, thr=1.0, bin_=3.0):
    """number of sign alternations of the (binned) residual beyond +-thr along the run:
    a staircase oscillates repeatedly, a single bump or flat tip does not."""
    o = np.argsort(u); u, res = u[o], res[o]
    bins = np.floor((u - u[0]) / bin_).astype(int)
    prof = np.array([res[bins == k].mean() for k in np.unique(bins)])
    s = [1 if v > thr else -1 for v in prof if abs(v) > thr]
    return sum(1 for i in range(1, len(s)) if s[i] != s[i - 1])


def _two_line_rms(u, n):
    o = np.argsort(u); u, n = u[o], n[o]
    best = 1e9
    for f in np.linspace(0.15, 0.85, 15):
        k = int(len(u) * f)
        r = 0.0
        for a, bb in ((u[:k], n[:k]), (u[k:], n[k:])):
            A = np.stack([np.ones_like(a), a], 1)
            c, *_ = np.linalg.lstsq(A, bb, rcond=None)
            r += np.sum((bb - A @ c) ** 2)
        best = min(best, math.sqrt(r / len(u)))
    return best


def staircases(b, step=6, margin=3):
    """multi-scale: 1:1 steps repeat every ~23px along the edge, 2:1 steps every ~36px."""
    hits = []
    for r in (RADIUS, 44):
        hits += _staircases(b, step, margin, r)
    return hits


def _staircases(b, step, margin, radius):
    H, W = b.shape
    bd = boundary(b)
    bd[:margin, :] = bd[-margin:, :] = False; bd[:, :margin] = bd[:, -margin:] = False
    ys, xs = np.nonzero(bd)
    hits = []
    for k in range(0, len(ys), step):
        y, x = ys[k], xs[k]
        pts = _run(bd, y, x, radius)
        if len(pts) < MIN_SPAN:
            continue
        c = pts.mean(0); q = pts - c
        w, v = np.linalg.eigh(q.T @ q)
        ax = v[:, 1]  # main axis (dy, dx)
        u = q @ ax; nrm = q @ v[:, 0]
        if u.max() - u.min() < MIN_SPAN * radius / RADIUS:
            continue
        ang = abs(math.degrees(math.atan2(ax[0], ax[1]))) % 180
        ang = min(ang, 180 - ang)
        if not (ANGLE[0] <= ang <= ANGLE[1]):
            continue
        A = np.stack([np.ones_like(u), u, u * u], 1)
        coef, *_ = np.linalg.lstsq(A, nrm, rcond=None)
        rms = math.sqrt(np.mean((nrm - A @ coef) ** 2))
        res = nrm - A @ coef
        if rms > RMS_MAX and _two_line_rms(u, nrm) > RMS_MAX and _alternations(u, res) >= 4:
            hits.append((int(x), int(y), round(rms, 2), round(ang)))
    return hits


def check(b):
    return {"square": len(square_corners(b)), "stairs": len(staircases(b))}
