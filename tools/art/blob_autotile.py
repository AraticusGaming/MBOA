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


def field(mask, xs, ys, seed=0):
    """signed field (>0 inside terrain) at pixel coords xs, ys (arrays, may extend past 0..16)."""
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
    if not m & N: g["N"] = ys - (M + _wave(xs, seed * 7 + 1, av))
    if not m & S: g["S"] = (T - ys) - (M + _wave(xs, seed * 7 + 2, av))
    if not m & W: g["W"] = xs - (M + _wave(ys, seed * 7 + 3, ah))
    if not m & E: g["E"] = (T - xs) - (M + _wave(ys, seed * 7 + 4, ah))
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
            f = np.minimum(f, np.hypot(xs - cx, ys - cy) - M)
    return f


def coverage(mask, x0=0, y0=0, w=T, h=T, seed=0):
    """bool [h, w] inside-terrain for pixels starting at (x0, y0) in tile coords."""
    o = (np.arange(SS) + 0.5) / SS
    xs = (x0 + np.arange(w)[:, None] + o[None, :]).reshape(-1)
    ys = (y0 + np.arange(h)[:, None] + o[None, :]).reshape(-1)
    X, Y = np.meshgrid(xs, ys)
    f = field(mask, X, Y, seed)
    return (f > 0).reshape(h, SS, w, SS).mean((1, 3)) >= 0.6  # trims partly-covered corner px


def _hash(*v):
    h = 2166136261
    for x in v:
        h = ((h ^ (int(x) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return h / 0xFFFFFFFF


def render_overlay(mask, inner, rim, tuft, lip=None, dither=False, seed=0):
    """Tile as palette-index array, -1 = transparent (shows the layer below).
    inner: [16,16] index texture inside the terrain (periodic base)."""
    P = 2
    ext = coverage(mask, -P, -P, T + 2 * P, T + 2 * P, seed)
    k = ext[P:P + T, P:P + T]
    out = np.where(k, inner, -1)
    if dither:  # soft overlay edge: checker out the outermost ring of the shape
        for y in range(T):
            for x in range(T):
                Y, X = y + P, x + P
                if k[y, x] and not ext[Y - 1:Y + 2, X - 1:X + 2].all() and (x + y) % 2:
                    out[y, x] = -1
        return out
    for y in range(T):
        for x in range(T):
            Y, X = y + P, x + P
            nb4 = (ext[Y - 1, X], ext[Y + 1, X], ext[Y, X - 1], ext[Y, X + 1])
            if k[y, x] and not all(nb4):
                out[y, x] = rim
            elif not k[y, x]:
                # lip shadow: dirt right under a grass edge
                if lip is not None and ext[Y - 1, X]:
                    out[y, x] = lip
                # tufts overhanging the dirt (never on the tile's outer ring)
                if any(nb4) and 1 <= x <= T - 2 and 1 <= y <= T - 2:
                    if _hash(mask, x, y, seed) < 0.34 and not (out[y, x - 1] == tuft if x else False):
                        out[y, x] = tuft
    return out
