"""Hand-tuned season treatments (v5) for forest art. Summer stays the master.

Everything works on palette-index arrays (-1 = transparent). Treatments are shape-aware
(snow sits on upward-facing surfaces, blossoms on lit canopy, litter on interiors) instead of
plain colour swaps, so the non-summer seasons read as drawn, not recoloured."""
import numpy as np

from palette import IDX

I = IDX
OUTL = {I["outline"], I["lush_shadow"], I["canopy_deep"]}


def _h(*v):
    h = 2166136261
    for x in v:
        h = ((h ^ (int(x) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 16; h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13; h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 0xFFFFFFFF


def smooth1d(n, seed, period=7.0):
    """smooth 0..1 curve over n samples (sum of 2 sines, deterministic)."""
    x = np.arange(n)
    p1, p2 = _h(seed, 1) * 6.28, _h(seed, 2) * 6.28
    v = 0.6 * np.sin(x / period * 6.28 / 2 + p1) + 0.4 * np.sin(x / (period * 0.53) * 6.28 / 2 + p2)
    return (v + 1) / 2


def remap(a, m):
    o = a.copy()
    for k, v in m.items():
        o[a == I[k]] = I[v]
    return o


def snow_cap(idx, receives, exposed_by=None, seed=0, tmax=2, keep_outline=True, min_run=2):
    """Rounded snow on upward-facing surfaces.

    receives: set of indices that can carry snow. A pixel is an exposed top when the pixel
    above is transparent/outline (or in `exposed_by`, e.g. dark foliage shadow of the tier
    above). Thickness 1..tmax from a smooth curve per column, runs shorter than `min_run` are
    dropped and run ends are thinned -> soft rounded drifts, never blocky squares."""
    H, W = idx.shape
    exposed_by = set(exposed_by or ())
    top = np.zeros((H, W), bool)
    for y in range(H):
        for x in range(W):
            v = idx[y, x]
            if v < 0 or v not in receives:
                continue
            a = idx[y - 1, x] if y > 0 else -1
            if a < 0 or a in OUTL or a in exposed_by:
                top[y, x] = True
    # drop short runs (horizontal) -> no single-pixel snow dots
    for y in range(H):
        x = 0
        while x < W:
            if top[y, x]:
                x2 = x
                while x2 + 1 < W and top[y, x2 + 1]:
                    x2 += 1
                if x2 - x + 1 < min_run:
                    top[y, x:x2 + 1] = False
                x = x2 + 1
            else:
                x += 1
    curve = smooth1d(W, seed)
    out = idx.copy()
    for y in range(H):
        for x in range(W):
            if not top[y, x]:
                continue
            l = top[y, x - 1] if x > 0 else False
            r = top[y, x + 1] if x + 1 < W else False
            t = 1 + int(curve[x] * tmax) if (l and r) else 1  # run ends stay 1px (rounded)
            t = min(t, tmax)
            for k in range(t):
                yy = y + k
                if yy >= H or idx[yy, x] < 0 or idx[yy, x] not in receives:
                    break
                out[yy, x] = I["white_warm"] if k == 0 else I["snow"]
            # soft blue shade line right under the snow
            yy = y + t
            if yy < H and idx[yy, x] >= 0 and idx[yy, x] in receives and _h(seed, x, y) < 0.7:
                out[yy, x] = I["snow_shade"]
    return out


def sprinkle(idx, on, colors, density, seed, cluster=False, interior=True):
    """small blossoms/flowers/specks on pixels of `on`; cluster=True -> 3px plus shape."""
    H, W = idx.shape
    out = idx.copy()
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if idx[y, x] not in on:
                continue
            if interior and any(idx[y + dy, x + dx] < 0 for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                continue
            h = _h(seed, x, y)
            if h < density:
                c = colors[int(_h(seed, y, x, 9) * len(colors)) % len(colors)]
                out[y, x] = I[c]
                if cluster and h < density * 0.45:
                    for dy, dx in ((0, 1), (1, 0)):
                        if idx[y + dy, x + dx] in on:
                            out[y + dy, x + dx] = I[c]
    return out


def patch_field(H, W, seed, scale=9.0):
    """smooth 0..1 2D field for large-area variation (e.g. which leaf clusters turn red)."""
    y, x = np.mgrid[0:H, 0:W]
    v = (np.sin(x / scale + _h(seed, 1) * 6.28) * np.cos(y / (scale * 0.8) + _h(seed, 2) * 6.28)
         + 0.5 * np.sin((x + y) / (scale * 0.6) + _h(seed, 3) * 6.28))
    return (v - v.min()) / (v.max() - v.min() + 1e-9)


FOL = ["canopy_deep", "lush_shadow", "lush_dark", "lush_mid", "lush_light", "lush_hi"]
# fall canopy ramps (dark..light, same 6 steps as FOL); picked per leaf cluster by patch_field
FALL_RAMPS = {
    "orange": ["red_dark", "red_dark", "rust", "orange", "gold", "yellow"],
    "red": ["red_dark", "red_dark", "crimson", "red", "orange", "ember_amber"],
    "gold": ["red_dark", "red_dark", "gold_dark", "gold", "yellow", "yellow_pale"],
}


def fall_canopy(idx, seed, mix=(("red", 0.22), ("orange", 0.72), ("gold", 1.0)), scale=4.5):
    """autumn canopy: tonal structure of summer kept (6 steps), hue family varies per leaf
    cluster (red / orange / gold) with a smooth field -> rich, never muddy."""
    H, W = idx.shape
    f = patch_field(H, W, seed, scale)
    out = idx.copy()
    for y in range(H):
        for x in range(W):
            v = idx[y, x]
            if v < 0:
                continue
            for k, n in enumerate(FOL):
                if v == I[n]:
                    for name, cut in mix:
                        if f[y, x] <= cut:
                            out[y, x] = I[FALL_RAMPS[name][k]]
                            break
                    break
    return out
