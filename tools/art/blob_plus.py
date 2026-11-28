"""Blob autotile extension: smooth DIAGONALS, organic edge amplitude, wavy macro corners.

Why: the 47-tile blob reduces away corner bits whose sides are open, so a 1-tile staircase
(cells touching only diagonally along an edge) renders as a row of round corners + notches =
a visible 16px scallop / stair-step. Godot 4 "Match Corners and Sides" keeps all 8 peering bits,
so we add explicit tiles for the staircase case:

  outer-corner tiles (two adjacent sides open, the other two set) whose *diagonal* neighbours
  along the edge are terrain (e.g. NW corner tile with NE and/or SW set). The edge then runs as
  a free-form diagonal from port to port instead of rounding into the corner:
      ports: the open edges meet the tile border at M px (same as every other tile)
      tangent at a port: 45 deg if that diagonal neighbour is terrain (staircase continues,
      the neighbour cell beyond is a notch), axis-aligned if not (straight edge continues)
  Per corner orientation: {diag A, diag B, both} x {opposite corner set / notch} = 6 tiles,
  24 per variant, plus 12 diagonal end caps. Peering bits = reduced mask | the diagonal bits.

The 47 base tiles are unchanged (blob_autotile.field), so these sets mix with everything else.
"""
import math

import numpy as np

import blob_autotile as bt

T, M = bt.T, bt.M
N, NE, E, SE, S, SW, W, NW = bt.N, bt.NE, bt.E, bt.SE, bt.S, bt.SW, bt.W, bt.NW

# canonical orientation is NW (N and W open). (flip_x, flip_y), and actual bits for the canonical
# (diag_right, diag_bottom, opposite) = (NE, SW, SE)
ORIENT = {
    "NW": ((False, False), (NE, SW, SE), N | W),
    "NE": ((True, False), (NW, SE, SW), N | E),
    "SW": ((False, True), (SE, NW, NE), S | W),
    "SE": ((True, True), (SW, NE, NW), S | E),
}
ALL4 = N | E | S | W


def _bezier(p0, p1, p2, p3, n=64):
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3, t[:, 0]


def _offset(t, seed, amp, style):
    rng = np.random.default_rng(seed)
    win = np.sin(np.pi * t) ** 2
    if style == "bulge":
        return (1 if rng.random() < 0.5 else -1) * amp * (0.75 + 0.25 * rng.random()) * win
    p1, p2 = rng.random(2) * 2 * math.pi
    return amp * win * (0.8 * np.sin(2 * np.pi * t + p1) + 0.35 * np.sin(4 * np.pi * t + p2))


def _inside_poly(px, py, poly):
    """vectorised even-odd point in polygon."""
    x, y = poly[:, 0], poly[:, 1]
    xj, yj = np.roll(x, 1), np.roll(y, 1)
    ins = np.zeros(px.shape, bool)
    for i in range(len(x)):
        cond = ((y[i] > py) != (yj[i] > py))
        with np.errstate(divide="ignore", invalid="ignore"):
            xc = (xj[i] - x[i]) * (py - y[i]) / (yj[i] - y[i]) + x[i]
        ins ^= cond & (px < xc)
    return ins


def diag_curve(a, b, seed, amp, style):
    """canonical NW: polygon of the terrain region inside the tile."""
    p0, p3 = np.array([M, T], float), np.array([T, M], float)
    d45 = np.array([1, -1]) / math.sqrt(2)
    t0 = d45 if b else np.array([0, -1.0])
    t3 = d45 if a else np.array([1.0, 0])
    L = np.linalg.norm(p3 - p0)
    k0 = L / 3 if b else 5.5
    k3 = L / 3 if a else 5.5
    pts, t = _bezier(p0, p0 + k0 * t0, p3 - k3 * t3, p3)
    # organic offset along the outward normal (toward NW)
    tan = np.gradient(pts, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([tan[:, 1], -tan[:, 0]], 1)  # rotate -90: outward (NW side) for this travel direction
    pts = pts + nrm * _offset(t, seed, amp, style)[:, None]
    return np.vstack([pts, [[T + 0.01, T + 0.01]]])


def diag_field_canon(X, Y, a, b, notch, seed, amp, style):
    poly = diag_curve(a, b, seed, amp, style)
    inside = np.zeros(X.shape, bool)
    intile = (X >= 0) & (X <= T) & (Y >= 0) & (Y <= T)
    inside[intile] = _inside_poly(X[intile], Y[intile], poly)
    right = (X > T) & (Y <= T) & (Y >= 0)
    inside[right] = (np.hypot(X[right] - T, Y[right]) > M) if a else (Y[right] > M)
    bottom = (Y > T) & (X <= T) & (X >= 0)
    inside[bottom] = (np.hypot(X[bottom], Y[bottom] - T) > M) if b else (X[bottom] > M)
    corner = (X > T) & (Y > T)
    inside[corner] = True
    if notch:  # opposite corner open: notch in the tile, neighbours' straight M-px edges past it
        inside[intile] &= np.hypot(X[intile] - T, Y[intile] - T) > M
        inside[right] &= Y[right] < T - M
        inside[bottom] &= X[bottom] < T - M
        inside[corner] = False
    return np.where(inside, 1.0, -1.0)


# ---- end caps (one side neighbour) whose diagonal neighbours beside that side are terrain --
# canonical: side E. transform actual->canonical and the actual bits of canonical (NE, SE)
CAP = {
    "E": (lambda X, Y: (X, Y), (NE, SE), E),
    "W": (lambda X, Y: (T - X, Y), (NW, SW), W),
    "S": (lambda X, Y: (Y, X), (SW, SE), S),
    "N": (lambda X, Y: (T - Y, X), (NW, NE), N),
}
TIP_X = 4.5


def cap_curve(a, b):
    """canonical cap (side E): rounded tip at the W, ports (T, M) and (T, T-M)."""
    d = 1 / math.sqrt(2)
    # two 45 deg diagonals would meet at x = T - 3; round that apex instead of drawing a needle
    tipx = 12.0 if (a and b) else 6.5   # wedge: short round nub, not a spike
    hk = 3.4 if (a and b) else 3.0
    pa, pb, tip = np.array([T, M]), np.array([T, T - M]), np.array([tipx, T / 2])
    ta = np.array([-d, d]) if a else np.array([-1.0, 0])
    tb = np.array([-d, -d]) if b else np.array([-1.0, 0])
    ka = (1.2 if (a and b) else 2.0) if a else 4.5
    kb = (1.2 if (a and b) else 2.0) if b else 4.5
    s1, _ = _bezier(pa, pa + ka * ta, tip + np.array([0, -hk]), tip, 40)
    s2, _ = _bezier(tip, tip + np.array([0, hk]), pb + kb * tb, pb, 40)
    return np.vstack([s1, s2[1:], [[T + 0.01, T - M], [T + 0.01, M]]])


def cap_field_canon(X, Y, a, b):
    inside = np.zeros(X.shape, bool)
    intile = (X >= 0) & (X <= T) & (Y >= 0) & (Y <= T)
    inside[intile] = _inside_poly(X[intile], Y[intile], cap_curve(a, b))
    r = (X > T) & (Y >= 0) & (Y <= T)
    top = (np.hypot(X - T, Y) > M) if a else (Y > M)
    bot = (np.hypot(X - T, Y - T) > M) if b else (Y < T - M)
    inside[r] = (top & bot)[r]
    return np.where(inside, 1.0, -1.0)


def cap_orientation(mask8):
    r = bt.reduce_mask(mask8)
    for o, (fn, (da, db), side) in CAP.items():
        if (r & ALL4) == side:
            a, b = bool(mask8 & da), bool(mask8 & db)
            if a or b:
                return o, a, b
    return None


def cap_field(mask8, X, Y):
    o, a, b = cap_orientation(mask8)
    Xc, Yc = CAP[o][0](X, Y)
    return cap_field_canon(Xc, Yc, a, b)


def cap_masks():
    out = []
    for o, (fn, (da, db), side) in CAP.items():
        for bits in (da, db, da | db):
            out.append(side | bits)
    return out


def diag_orientation(mask8):
    """-> (orient, a, b, notch) if mask8 is an outer-corner tile with diagonal bits, else None."""
    r = bt.reduce_mask(mask8)
    sides = r & ALL4
    for o, ((fx, fy), (da, db, opp), open_) in ORIENT.items():
        if sides == (ALL4 & ~open_):
            a, b = bool(mask8 & da), bool(mask8 & db)
            if a or b:
                return o, a, b, not (r & opp)
    return None


def diag_field(mask8, X, Y, seed=0, style="wave", amp=None):
    o, a, b, notch = diag_orientation(mask8)
    (fx, fy), _, _ = ORIENT[o]
    Xc = T - X if fx else X
    Yc = T - Y if fy else Y
    amp = (bt.AMP if style == "wave" else bt.BULGE) if amp is None else amp
    return diag_field_canon(Xc, Yc, a, b, notch, seed, amp, style)


def diag_masks():
    """all extra masks: reduced corner mask | diagonal bits (24)."""
    out = []
    for o, ((fx, fy), (da, db, opp), open_) in ORIENT.items():
        base = ALL4 & ~open_
        for with_opp in (True, False):
            r = base | (opp if with_opp else 0)
            for bits in (da, db, da | db):
                out.append(r | bits)
    return out


def extra_masks():
    return diag_masks() + cap_masks()  # 24 + 12


def lookup_mask(mask8):
    """normalise a full 8-bit neighbour mask to the key used in the sets: a diag key if the
    tile needs a diagonal variant, else the reduced 47 mask."""
    c = cap_orientation(mask8)
    if c is not None:
        o, a, b = c
        _, (da, db), side = CAP[o]
        return side | (da if a else 0) | (db if b else 0), True
    d = diag_orientation(mask8)
    if d is None:
        return bt.reduce_mask(mask8), False
    o, a, b, notch = d
    _, (da, db, opp), _ = ORIENT[o]
    return bt.reduce_mask(mask8) | (da if a else 0) | (db if b else 0), True


# ---- organic edges for the base 47 (scaled amplitude) -------------------------------------
def field_amp(mask, X, Y, seed, style, scale):
    """blob_autotile.field with the edge wave / bulge amplitude scaled (organic sets)."""
    a0, b0 = bt.AMP, bt.BULGE
    bt.AMP, bt.BULGE = a0 * scale, b0 * scale
    try:
        return bt.field(mask, X, Y, seed, style)
    finally:
        bt.AMP, bt.BULGE = a0, b0


def tile_field(mask8, seed, style, scale=1.0):
    """field function for any key produced by lookup_mask / diag_masks / blob_masks."""
    if cap_orientation(mask8) is not None and mask8 != bt.reduce_mask(mask8):
        return lambda X, Y: cap_field(mask8, X, Y)
    if diag_orientation(mask8) is not None and mask8 != bt.reduce_mask(mask8):
        amp = (bt.AMP if style == "wave" else bt.BULGE) * scale
        return lambda X, Y: diag_field(mask8, X, Y, seed, style, amp)
    if scale == 1.0:
        return lambda X, Y: bt.field(mask8, X, Y, seed, style)
    return lambda X, Y: field_amp(mask8, X, Y, seed, style, scale)


# ---- wavy macro corner ---------------------------------------------------------------------
def macro_field_wavy(corner, X, Y, rb=20.0, seed=0, amp=1.5):
    """big-radius corner over a 2x2 block; the arc gets a soft wobble that is 0 at both tangent
    points, so it still meets the neighbours' M-px edges exactly."""
    x = X if corner[1] == "W" else 2 * T - X
    y = Y if corner[0] == "N" else 2 * T - Y
    gn, gw = y - M, x - M
    u = np.maximum(rb - gn, 0); v = np.maximum(rb - gw, 0)
    ang = np.arctan2(u, v)  # 0..pi/2 across the arc
    rng = np.random.default_rng(seed)
    p = rng.random() * 2 * math.pi
    wob = amp * np.sin(2 * ang) ** 2 * (0.8 * np.sin(3 * ang + p) + 0.5)
    return np.where((gn < rb) & (gw < rb), rb + wob - np.sqrt(u * u + v * v), np.minimum(gn, gw))


# ---- 2:1 slope macros ----------------------------------------------------------------------
# A 2:1 staircase cannot be smoothed by single tiles (the ports between its cells are not
# decidable from any one tile's 8 neighbours), so - like macro corners - it gets a 3-tile
# pattern laid along the step. Canonical (terrain below, descending to the east), cells in a row:
#   N = notch cell (its NE is open), A = straight top edge whose NW is terrain,
#   B = NE outer corner whose SE is terrain.
# The pattern draws the straight 2:1 line y = (x - 11) / 2 (block px), which enters N's top edge
# at x = 11 and leaves B's bottom edge at x = 11 - exactly the ports of the neighbouring
# pattern / tiles, so consecutive patterns form one continuous slope.
DIHEDRAL = [np.array(m) for m in ([[1, 0], [0, 1]], [[-1, 0], [0, 1]], [[1, 0], [0, -1]], [[-1, 0], [0, -1]],
                                  [[0, 1], [1, 0]], [[0, -1], [1, 0]], [[0, 1], [-1, 0]], [[0, -1], [-1, 0]])]
SLOPE_SPEC = [  # (canonical cell offset from N, must-be-terrain dirs, must-be-open dirs)
    ((0, 0), [(0, -1), (-1, 0), (0, 1), (-1, 1), (1, 1), (-1, -1), (1, 0)], [(1, -1)]),
    ((1, 0), [(-1, 0), (1, 0), (0, 1), (-1, -1)], [(0, -1), (1, -1)]),
    ((2, 0), [(-1, 0), (0, 1), (1, 1)], [(0, -1), (1, 0)]),
]
BW, BH = 3 * T, T


def slope_size(R):
    v = np.abs(R @ np.array([BW, BH]))
    return int(v[0]), int(v[1])


def _to_actual(R, c):
    """canonical block px -> actual block px."""
    w, h = slope_size(R)
    return R @ (np.array(c, float) - np.array([BW / 2, BH / 2])) + np.array([w / 2, h / 2])


def slope_cells(R):
    out = []
    for (cx, cy), _, _ in SLOPE_SPEC:
        p = _to_actual(R, (cx * T + 8, cy * T + 8))
        out.append((int(p[0] // T), int(p[1] // T)))
    return out


def slope_match(g, x, y, R):
    """if actual cell (x, y) is the N cell of a slope with orientation R -> (block cell x0, y0, cells)."""
    H, W = g.shape
    at = lambda cx, cy: 0 <= cy < H and 0 <= cx < W and g[cy, cx]
    d = lambda v: tuple(int(t) for t in (R @ np.array(v)))
    for (ox, oy), must, open_ in SLOPE_SPEC:
        cx, cy = x + d((ox, oy))[0], y + d((ox, oy))[1]
        if not at(cx, cy):
            return None
        if any(at(cx + d(v)[0], cy + d(v)[1]) for v in open_):
            return None
        if not all(at(cx + d(v)[0], cy + d(v)[1]) for v in must):
            return None
    cells = slope_cells(R)
    x0, y0 = x - cells[0][0], y - cells[0][1]
    return x0, y0, [(x0 + a, y0 + b) for a, b in cells]


def slope_field_canon(X, Y, seed=0, amp=0.8):
    t = np.clip((X - 11) / (2 * T), 0, 1)
    rng = np.random.default_rng(seed)
    ph = rng.random() * 2 * math.pi
    wob = amp * np.sin(np.pi * t) ** 2 * np.sin(2 * np.pi * t + ph)
    return (Y - (X - 11) / 2 - wob) * (2 / math.sqrt(5))


def slope_field(R, X, Y, seed=0, amp=0.8):
    w, h = slope_size(R)
    Ri = R.T
    Xc = Ri[0, 0] * (X - w / 2) + Ri[0, 1] * (Y - h / 2) + BW / 2
    Yc = Ri[1, 0] * (X - w / 2) + Ri[1, 1] * (Y - h / 2) + BH / 2
    return slope_field_canon(Xc, Yc, seed, amp)
