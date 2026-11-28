"""Rounded 47-tile blob autotile builder (Godot 4 terrain "Match Corners and Sides").

Shapes are analytic, never mask-cut squares, so no transition has a 90 degree corner:
  * open side (neighbour on that side is not this terrain): edge inset M px from the side,
    with a smooth wave (amplitude AMP) that fades to 0 at the tile ends so it always meets the
    next tile at exactly M px
  * outer corner (both sides open): exact quarter-circle round of radius R tangent to both edges
  * inner corner (both sides this terrain, diagonal not): quarter-circle notch of radius M
    centred on the tile corner - it is tangent to the neighbours' straight M-px edges, so the
    contour flows across tiles with no kink
Raster: 4x4 supersampled coverage, then a pixel pass with 2px of analytic context outside the
tile (rim, tufts, lip shadow) so neighbouring tiles agree at their borders.

Mask bits (8-neighbour, corner bits only count when both adjacent sides are set):
  N=1 NE=2 E=4 SE=8 S=16 SW=32 W=64 NW=128
"""
import math

import numpy as np

T = 16
N, NE, E, SE, S, SW, W, NW = 1, 2, 4, 8, 16, 32, 64, 128
M = 5.0      # inset of an open edge (px)
R = 10.0     # outer corner radius (px)
AMP = 1.5    # edge wave amplitude (px)
SS = 4       # supersampling


def reduce_mask(m):
    for c, a, b in ((NE, N, E), (SE, S, E), (SW, S, W), (NW, N, W)):
        if not (m & a and m & b):
            m &= ~c
    return m


def blob_masks():
    return sorted({reduce_mask(m) for m in range(256)})  # 47


def _wave(t, seed, amp=None):
    """smooth edge offset along a side, 0 (and flat) at both tile ends."""
    rng = np.random.default_rng(seed)
    p1, p2 = rng.random(2) * 2 * math.pi
    p3 = rng.random() * 2 * math.pi
    a1, a2, a3 = 0.7 + 0.3 * rng.random(), 0.3 + 0.2 * rng.random(), 0.0
    win = np.sin(np.pi * np.clip(t, 0, T) / T) ** 2
    u = 2 * np.pi * t / T
    return (AMP if amp is None else amp) * win * (a1 * np.sin(u + p1) + a2 * np.sin(2 * u + p2) + a3 * np.sin(3 * u + p3))


def _bulge(t, seed, amp):
    """single smooth hump (in or out) per side; flat and 0 at the tile ends."""
    rng = np.random.default_rng(seed)
    sgn = 1 if rng.random() < 0.5 else -1
    return sgn * amp * (0.75 + 0.25 * rng.random()) * np.sin(np.pi * np.clip(t, 0, T) / T) ** 2


STYLES = ("wave", "wave", "bulge", "bulge")  # edge style per blob variant A, B, C, D
BULGE = 2.4


def field(mask, xs, ys, seed=0, style="wave"):
    """signed field (>0 inside terrain) at pixel coords xs, ys (arrays, may extend past 0..16).
    style: "wave" (two soft harmonics) or "bulge" (one bigger hump in/out per side)."""
    m = mask
    INF = 1e9
    sides = [b for b in (N, E, S, W) if m & b]
    half = (T - 2 * M) / 2  # half-thickness of a 1-tile strip
    if not sides:  # isolated tile: a round tuft blob
        return (half + 1.5) - np.hypot(xs - T / 2, ys - T / 2)
    if len(sides) == 1:  # end cap: capsule (semicircle end) toward the one neighbour
        c = T / 2
        ex, ey = {N: (c, -T), S: (c, 2 * T), E: (2 * T, c), W: (-T, c)}[sides[0]]
        vx, vy = ex - c, ey - c
        tt = np.clip(((xs - c) * vx + (ys - c) * vy) / (vx * vx + vy * vy), 0, 1)
        return half - np.hypot(xs - (c + tt * vx), ys - (c + tt * vy))
    g = {}
    # thin strips (both opposite sides open) get half the wave so they stay plump and even
    av = AMP * (0.4 if not (m & N or m & S) else 1.0)
    ah = AMP * (0.4 if not (m & E or m & W) else 1.0)
    wf = _wave if style == "wave" else (lambda t, sd, a: _bulge(t, sd, a / AMP * BULGE))
    if not m & N: g["N"] = ys - (M + wf(xs, seed * 7 + 1, av))
    if not m & S: g["S"] = (T - ys) - (M + wf(xs, seed * 7 + 2, av))
    if not m & W: g["W"] = xs - (M + wf(ys, seed * 7 + 3, ah))
    if not m & E: g["E"] = (T - xs) - (M + wf(ys, seed * 7 + 4, ah))
    f = np.full(np.broadcast(xs, ys).shape, INF)
    for v in g.values():
        f = np.minimum(f, v)
    # rounded outer corners: exact circular intersection of the two half-planes
    opp = {"N": "S", "S": "N", "E": "W", "W": "E"}
    corner_pt = {("N", "E"): (T, 0), ("N", "W"): (0, 0), ("S", "E"): (T, T), ("S", "W"): (0, T)}
    notch_bit = {("N", "E"): SW, ("N", "W"): SE, ("S", "E"): NW, ("S", "W"): NE}
    for a, b in (("N", "E"), ("N", "W"), ("S", "E"), ("S", "W")):
        if a in g and b in g:
            # L-strip outer corner (diagonally opposite corner is an inner notch): concentric
            # ring around the opposite tile corner, outer radius T-M, so both arcs meet the
            # tile borders square-on to the neighbours' straight edges
            oa, ob = opp[a], opp[b]
            ox, oy = corner_pt[(oa, ob)]
            if (oa not in g and ob not in g and not m & notch_bit[(a, b)]
                    and m & {"N": N, "S": S, "E": E, "W": W}[oa] and m & {"N": N, "S": S, "E": E, "W": W}[ob]):
                f = np.minimum(f, (T - M) - np.hypot(xs - ox, ys - oy))
                continue
            # a narrow strip (opposite side also open) gets a half-thickness radius so its end is
            # a semicircle, never a pointed lens
            r = (T - 2 * M) / 2 if (opp[a] in g or opp[b] in g) else R
            u = np.maximum(r - g[a], 0); v = np.maximum(r - g[b], 0)
            fc = np.where((g[a] < r) & (g[b] < r), r - np.sqrt(u * u + v * v), np.minimum(g[a], g[b]))
            f = np.minimum(f, fc)
    # inner corner notches
    for c, a, b, (cx, cy) in ((NE, N, E, (T, 0)), (SE, S, E, (T, T)), (SW, S, W, (0, T)), (NW, N, W, (0, 0))):
        if m & a and m & b and not m & c:
            # circle inside this tile; past the tile border it continues as the neighbours'
            # straight M-px edges (so the 2px raster context sees what the neighbour really draws)
            lx, ly = np.abs(xs - cx), np.abs(ys - cy)
            outx = (xs < 0) | (xs > T); outy = (ys < 0) | (ys > T)
            nf = np.where(outx & ~outy, ly - M, np.where(outy & ~outx, lx - M, np.hypot(lx, ly) - M))
            f = np.minimum(f, nf)
    return f


def coverage_fn(fn, x0, y0, w, h):
    """bool [h, w]: supersampled inside test of field function fn(X, Y) over a pixel region."""
    o = (np.arange(SS) + 0.5) / SS
    xs = (x0 + np.arange(w)[:, None] + o[None, :]).reshape(-1)
    ys = (y0 + np.arange(h)[:, None] + o[None, :]).reshape(-1)
    X, Y = np.meshgrid(xs, ys)
    return (fn(X, Y) > 0).reshape(h, SS, w, SS).mean((1, 3)) >= 0.6  # trims partly-covered corner px


def coverage(mask, x0=0, y0=0, w=T, h=T, seed=0, style="wave"):
    """bool [h, w] inside-terrain for pixels starting at (x0, y0) in tile coords."""
    return coverage_fn(lambda X, Y: field(mask, X, Y, seed, style), x0, y0, w, h)


# ---- macro corners: a big-radius outer corner spread over a 2x2 tile block ------------------
RB = 20.0  # macro corner radius (px); tangent points land inside the neighbouring tiles


def macro_field(corner, X, Y):
    """field over a 32x32 block whose `corner` ("NW","NE","SW","SE") cell is the outer corner.
    Edges run straight at M px from the block's outer sides and round with radius RB."""
    x = X if corner[1] == "W" else 2 * T - X
    y = Y if corner[0] == "N" else 2 * T - Y
    gn, gw = y - M, x - M
    u = np.maximum(RB - gn, 0); v = np.maximum(RB - gw, 0)
    return np.where((gn < RB) & (gw < RB), RB - np.sqrt(u * u + v * v), np.minimum(gn, gw))


# block cell masks that a macro corner replaces (corner cell, the cell along x, the cell along y)
MACRO_CELLS = {
    "NW": {(0, 0): E | SE | S, (1, 0): W | SW | S | SE | E, (0, 1): N | NE | E | SE | S},
    "NE": {(1, 0): W | SW | S, (0, 0): E | SE | S | SW | W, (1, 1): N | NW | W | SW | S},
    "SW": {(0, 1): N | NE | E, (1, 1): W | NW | N | NE | E, (0, 0): S | SE | E | NE | N},
    "SE": {(1, 1): N | NW | W, (0, 1): E | NE | N | NW | W, (1, 0): S | SW | W | NW | N},
}


def _l_hits(b):
    """exact 90 degree corners (both arms >= 3px) in bool array b: (x, y, dx, dy, polarity)."""
    H, W = b.shape; hits = []
    for grid, pol in ((b, 1), (~b, 0)):
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                for dx in (1, -1):
                    for dy in (1, -1):
                        xs = [x + dx * k for k in range(3)]; ys = [y + dy * k for k in range(3)]
                        if min(xs + ys) < 0 or max(xs) >= W or max(ys) >= H: continue
                        if not all(grid[j, i] for j in ys for i in xs): continue
                        if any(grid[y - dy, i] for i in xs + [x - dx]): continue
                        if any(grid[j, x - dx] for j in ys): continue
                        hits.append((x, y, dx, dy, pol))
    return hits


def _hash(*v):
    h = 2166136261
    for x in v:
        h = ((h ^ (int(x) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    # murmur3 finaliser: plain FNV leaves the high bits correlated with x -> visible streaks
    h ^= h >> 16; h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13; h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 0xFFFFFFFF


def render_fn(fn, x0, y0, w, h, inner, roles, key=0, dither=False):
    """Render a region (tile or macro block) of an overlay terrain to palette indices (-1 = clear).
    fn: field function in region pixel coords; inner(x, y) -> texture index (periodic, 16px).
    roles: dict rim, fringe_dark, fringe_mid, fringe_tip, lip (palette indices or None).
    Fringe blades and tips never touch a tile's outer ring so tiles always match their neighbours."""
    P = 2
    ext = coverage_fn(fn, x0 - P, y0 - P, w + 2 * P, h + 2 * P)
    k = ext[P:P + h, P:P + w]
    out = np.full((h, w), -1, int)
    for y in range(h):
        for x in range(w):
            if k[y, x]:
                out[y, x] = inner(x0 + x, y0 + y)
    if dither:
        for y in range(h):
            for x in range(w):
                Y, X = y + P, x + P
                if k[y, x] and not ext[Y - 1:Y + 2, X - 1:X + 2].all() and (x + y) % 2:
                    out[y, x] = -1
        return out
    inside_tile = lambda x, y: 1 <= (x0 + x) % T <= T - 2 and 1 <= (y0 + y) % T <= T - 2
    # chamfer: a wave can bend a rasterised arc into a tiny 3x3 L - shave/fill the corner pixel
    # (tile interior only, so borders still match the neighbours)
    for _ in range(6):
        fixed = False
        for x, y, dx, dy, pol in _l_hits(ext):
            tx, ty = x - P, y - P
            if 0 <= tx < w and 0 <= ty < h and inside_tile(tx, ty):
                ext[y, x] = not pol; fixed = True
        if not fixed:
            break
    k = ext[P:P + h, P:P + w]
    for y in range(h):
        for x in range(w):
            out[y, x] = inner(x0 + x, y0 + y) if k[y, x] else -1
    E_ = lambda x, y: ext[y + P, x + P]
    for y in range(h):
        for x in range(w):
            g = k[y, x]
            n, s_, wv, e = E_(x, y - 1), E_(x, y + 1), E_(x - 1, y), E_(x + 1, y)
            if g and not (n and s_ and wv and e):
                out[y, x] = roles["rim"]
            elif not g:
                if roles.get("lip") is not None and n:
                    out[y, x] = roles["lip"]  # dirt lip shadow under a grass edge
                hsh = _hash(key, x0 + x, y0 + y)
                if not inside_tile(x, y):
                    continue
                if n and hsh < 0.42:            # blade hanging over the dirt below a grass edge
                    out[y, x] = roles["fringe_dark"]
                elif s_ and hsh < 0.5:          # blades standing up on a grass top edge
                    out[y, x] = roles["fringe_mid"]
                    if y - 1 >= 0 and not k[y - 1, x] and inside_tile(x, y - 1) and hsh < 0.22:
                        out[y - 1, x] = roles["fringe_tip"]
                elif (wv or e) and hsh < 0.3:   # side blades
                    out[y, x] = roles["fringe_dark"]
    # blades must not build square steps either: drop fringe pixels that form a 3x3 L
    # (checked with the 2px analytic context around the region, so cross-border Ls count too)
    lip = roles.get("lip")
    for _ in range(10):
        solid = ext.copy()
        solid[P:P + h, P:P + w] = (out >= 0) & (out != (lip if lip is not None else -2))
        fr = solid[P:P + h, P:P + w] & ~k
        removed = False
        for x, y, dx, dy, pol in _l_hits(solid):
            xs = [x + dx * i for i in range(3)]; ys = [y + dy * i for i in range(3)]
            if pol:
                cells = [(i, j) for j in ys for i in xs]
            else:
                cells = [(i, y - dy) for i in xs + [x - dx]] + [(x - dx, j) for j in ys]
            for i, j in cells:
                i, j = i - P, j - P
                if 0 <= i < w and 0 <= j < h and fr[j, i]:
                    out[j, i] = lip if (lip is not None and j > 0 and k[j - 1, i]) else -1
                    removed = True
        if not removed:
            break
    return out


def render_overlay(mask, inner, rim, tuft, lip=None, dither=False, seed=0, style="wave", roles=None):
    """Tile as palette-index array (-1 = transparent). inner: [16,16] periodic index texture."""
    roles = roles or {"rim": rim, "fringe_dark": tuft, "fringe_mid": tuft, "fringe_tip": tuft, "lip": lip}
    return render_fn(lambda X, Y: field(mask, X, Y, seed, style), 0, 0, T, T,
                     lambda x, y: inner[y % T, x % T], roles, key=mask * 31 + seed, dither=dither)


def render_macro(corner, inner, roles):
    """the three replaced tiles of a macro corner -> {(cx, cy): tile}."""
    blk = render_fn(lambda X, Y: macro_field(corner, X, Y), 0, 0, 2 * T, 2 * T,
                    lambda x, y: inner[y % T, x % T], roles, key={"NW": 101, "NE": 102, "SW": 103, "SE": 104}[corner])
    return {c: blk[c[1] * T:(c[1] + 1) * T, c[0] * T:(c[0] + 1) * T] for c in MACRO_CELLS[corner]}
