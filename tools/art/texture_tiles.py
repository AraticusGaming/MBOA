"""MBOA texture tiles: generated ground swatch -> seamless 16x16 palette tiles + path autotile.

Seamless method (no blur, keeps pixel contrast):
  * the swatch region is box-downscaled to its native pixel grid (--native, source px per
    game px, measured ~3.3 for our generator) and quantised to a palette ramp (Lab, no dither)
  * BASE tile: a 16x16 crop made periodic with a separable stochastic offset blend: near the
    tile edges pixels come from the crop rolled by 8 (continuous across the wrap), near the
    centre from the crop itself; the hand-off is a random per-pixel pick, not an average
  * VARIANT tiles: other crops whose outer 2px ring is replaced (stochastically, 2-4px band)
    by the BASE tile, so every variant shares the BASE border -> any mix of base/variants
    tiles seamlessly in any arrangement
  * PATH autotile (4-bit mask N=1,E=2,S=4,W=8): dirt BASE over grass BASE by a mask whose arms
    always cross tile borders at x/y in [PATH_LO, PATH_HI); the edge is jittered only inside the
    tile, then a 1px dark dirt rim and sparse grass overhang are added (edge-clamped context)

Usage (look test):
  python3 tools/art/texture_tiles.py SWATCH.jpg OUTDIR --grass x0,y0,x1,y1 --dirt x0,y0,x1,y1
Writes OUTDIR/forest_ground.png (variants in a row) and OUTDIR/forest_path.png (16 masks).
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from palette import IDX, RGB  # noqa: E402
from pixelize import RAMPS, quantise  # noqa: E402

T = 16
PATH_LO, PATH_HI = 2, 14  # path arm span at tile borders (12px wide path)


def native(img, box, scale, ramp):
    reg = img.crop(box)
    w, h = round(reg.width / scale), round(reg.height / scale)
    small = np.asarray(reg.resize((w, h), Image.BOX), dtype=np.float64)
    return quantise(small, [IDX[n] for n in RAMPS[ramp]])


def native_ranked(img, box, scale, names, fractions, blur=0.0):
    """Like native() but maps luminance rank -> ramp (dark..light) with fixed area fractions,
    so a low-contrast generated texture keeps a lively, controlled tonal spread."""
    reg = img.crop(box)
    w, h = round(reg.width / scale), round(reg.height / scale)
    small = np.asarray(reg.resize((w, h), Image.BOX), dtype=np.float64)
    lum = small @ np.array([0.299, 0.587, 0.114])
    if blur:  # cluster the noise into soft clumps (tuft clusters) before ranking
        r = int(3 * blur) + 1
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / blur) ** 2); k /= k.sum()
        li = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="reflect"), k, "valid"), 1, lum)
        li = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="reflect"), k, "valid"), 0, li)
        lum = 0.5 * lum + 0.5 * li
    cuts = np.quantile(lum, np.cumsum(fractions)[:-1])
    return np.array([IDX[n] for n in names])[np.searchsorted(cuts, lum)]


def native_lum(img, box, scale, blur=0.0):
    """luminance at the native grid (optionally clumped), for per-tile ranking."""
    reg = img.crop(box)
    w, h = round(reg.width / scale), round(reg.height / scale)
    small = np.asarray(reg.resize((w, h), Image.BOX), dtype=np.float64)
    lum = small @ np.array([0.299, 0.587, 0.114])
    if blur:
        r = int(3 * blur) + 1
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / blur) ** 2); k /= k.sum()
        li = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="reflect"), k, "valid"), 1, lum)
        li = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="reflect"), k, "valid"), 0, li)
        lum = 0.5 * lum + 0.5 * li
    return lum


def rank_tile(lum, names, fractions):
    """map a luminance patch to a ramp with fixed area fractions (same tonal mix every tile)."""
    cuts = np.quantile(lum, np.cumsum(fractions)[:-1])
    return np.array([IDX[n] for n in names])[np.searchsorted(cuts, lum)]


def ramp_w(n, band):
    """0 at the border, 1 from `band` px inward (per axis)."""
    d = np.minimum(np.arange(n), np.arange(n)[::-1]).astype(float)
    return np.clip(d / band, 0, 1)


def make_periodic(t, rng, band=5):
    w = ramp_w(T, band)
    r = np.roll(t, T // 2, axis=1)
    h = np.where(w[None, :] > rng.random((T, T)), t, r)
    r = np.roll(h, T // 2, axis=0)
    return np.where(w[:, None] > rng.random((T, T)), h, r)


def ring_from(base, t, rng, inner=2, band=4):
    d = np.minimum.outer(np.minimum(np.arange(T), np.arange(T)[::-1]),
                         np.minimum(np.arange(T), np.arange(T)[::-1])).astype(float)
    w = np.clip((d - inner + 1) / (band - inner + 1), 0, 1)
    w[d < inner] = 0
    return np.where(w > rng.random((T, T)), t, base)


def path_mask(m, rng):
    """bool 16x16, True = dirt."""
    k = np.zeros((T, T), bool)
    c0, c1 = PATH_LO, PATH_HI
    k[c0:c1, c0:c1] = True
    if m & 1: k[0:c1, c0:c1] = True
    if m & 4: k[c0:T, c0:c1] = True
    if m & 8: k[c0:c1, 0:c1] = True
    if m & 2: k[c0:c1, c0:T] = True
    # jitter inside the tile only (never on rows/cols 0 and 15): grow/shrink 1px at random
    j = k.copy()
    for y in range(2, T - 2):
        for x in range(2, T - 2):
            nb = k[y - 1:y + 2, x - 1:x + 2]
            if 0 < nb.sum() < 9 and rng.random() < 0.22:
                j[y, x] = not k[y, x]
    if m == 0:  # lone patch: round the corners
        for y, x in ((c0, c0), (c0, c1 - 1), (c1 - 1, c0), (c1 - 1, c1 - 1)):
            j[y, x] = False
    return j


def path_tile(m, grass, dirt, rng):
    k = path_mask(m, rng)
    out = np.where(k, dirt, grass)
    pk = np.pad(k, 1, mode="edge")  # straight continuation across borders
    rim, light = IDX["soil_wet"], IDX["green_light"]
    for y in range(T):
        for x in range(T):
            n = pk[y:y + 3, x:x + 3]
            if k[y, x] and not n.all():
                # dirt next to grass: dark rim on the top/left edges (shadow under grass lip)
                if not pk[y, x + 1] or not pk[y + 1, x]:
                    out[y, x] = rim
                elif rng.random() < 0.35:
                    out[y, x] = light  # grass blade overhang on the lit bottom/right edges
    return out



def _smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _value_noise(h, w, cell, rng):
    """seamless value noise with period (h, w); cell must divide both."""
    ny, nx = h // cell, w // cell
    g = rng.random((ny, nx))
    ys, xs = np.arange(h)[:, None], np.arange(w)[None, :]
    fy, fx = ys / cell, xs / cell
    y0, x0 = fy.astype(int) % ny, fx.astype(int) % nx
    y1, x1 = (y0 + 1) % ny, (x0 + 1) % nx
    ty, tx = _smoothstep(fy - np.floor(fy)), _smoothstep(fx - np.floor(fx))
    return (g[y0, x0] * (1 - tx) * (1 - ty) + g[y0, x1] * tx * (1 - ty)
            + g[y1, x0] * (1 - tx) * ty + g[y1, x1] * tx * ty)


def _sample_periodic(field, Y, X):
    h, w = field.shape
    y0, x0 = np.floor(Y).astype(int) % h, np.floor(X).astype(int) % w
    y1, x1 = (y0 + 1) % h, (x0 + 1) % w
    ty, tx = _smoothstep(Y - np.floor(Y)), _smoothstep(X - np.floor(X))
    return (field[y0, x0] * (1 - tx) * (1 - ty) + field[y0, x1] * tx * (1 - ty)
            + field[y1, x0] * (1 - tx) * ty + field[y1, x1] * tx * ty)


def _n8(m):
    s = np.zeros(m.shape, int)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            if a or b:
                s += np.roll(np.roll(m, a, 0), b, 1)
    return s


def _components(mask):
    H, W = mask.shape
    seen = np.zeros_like(mask)
    comps = []
    for y in range(H):
        for x in range(W):
            if not mask[y, x] or seen[y, x]:
                continue
            stack, cells = [(y, x)], []
            seen[y, x] = True
            while stack:
                cy, cx = stack.pop()
                cells.append((cy, cx))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = (cy + dy) % H, (cx + dx) % W
                    if mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
            comps.append(cells)
    return comps


def _keep_blobs(mask, min_size):
    out = np.zeros_like(mask)
    for cells in _components(mask):
        if len(cells) >= min_size:
            for y, x in cells:
                out[y, x] = True
    return out


def _fill_small_holes(mask, max_size=20):
    m = mask.copy()
    for cells in _components(~mask):
        if len(cells) <= max_size:
            for y, x in cells:
                m[y, x] = True
    return m


def _nibble(mask, rng, p=0.28):
    """eat/grow 1px on the border so soft patches are not perfect ovals."""
    border = mask & (_n8(~mask) > 0)
    empty_b = (~mask) & (_n8(mask) > 0)
    m = mask.copy()
    ys, xs = np.where(border)
    for y, x in zip(ys, xs):
        if rng.random() < p:
            m[y, x] = False
    ys, xs = np.where(empty_b)
    for y, x in zip(ys, xs):
        if rng.random() < p * 0.4:
            m[y, x] = True
    m = m & (_n8(m) >= 2)
    return _fill_small_holes(m)


# 2-3px packed-earth pebbles (warm; one grey stone used sparingly) and short crooked cracks
_PEBBLES = (
    ((0, 0, "earth_dark"), (1, 0, "earth_dark"), (1, -1, "earth_light")),
    ((0, 0, "earth_dark"), (1, 0, "tan")),
    ((0, 0, "earth_dark"), (1, 0, "earth_dark"), (2, 0, "earth"), (1, -1, "tan")),
    ((0, 0, "earth_dark"), (0, -1, "earth_light")),
    ((0, 0, "earth_dark"), (1, -1, "tan"), (0, 1, "earth")),
    ((0, 0, "stone_dark"), (1, 0, "stone"), (1, -1, "stone_light")),
)
_CRACKS = (
    ((0, 0), (1, 0), (2, 1), (3, 1), (4, 2)),
    ((0, 0), (0, 1), (-1, 2), (-1, 3), (0, 4)),
    ((0, 0), (1, 1), (2, 1), (3, 2), (4, 2)),
    ((0, 0), (-1, 1), (-2, 1), (-3, 2)),
    ((0, 0), (1, 0), (1, 1), (2, 2)),
)


def packed_earth(pw=64, ph=64, seed=11, n_pebbles=8, n_cracks=4):
    """Smooth packed-earth field (palette indices), periodic in both axes.

    Mostly flat mid-tone (`earth`) with large soft light/shade patches that span
    several 16px tiles, plus very sparse pebbles and short cracks. Split with
    `split_tiles` and stamp Ground at (x % nx, y % ny) so the 16px grid never
    shows — do not mix the tiles at random (edges only match their period neighbours).
    """
    rng = np.random.default_rng(seed)
    base = _value_noise(ph, pw, 16, rng) + 0.45 * _value_noise(ph, pw, 32, rng)
    wx, wy = _value_noise(ph, pw, 16, rng) - 0.5, _value_noise(ph, pw, 16, rng) - 0.5
    Y, X = np.mgrid[0:ph, 0:pw]
    v = _sample_periodic(base, Y + 8 * wy, X + 8 * wx)
    v = (v - v.mean()) / (v.std() + 1e-6)
    out = np.full((ph, pw), IDX["earth"], int)
    light = _keep_blobs(_nibble(v > np.quantile(v, 0.91), rng), 10)
    dark = _keep_blobs(_nibble(v < np.quantile(v, 0.03), rng), 8)
    for cells in _components(dark):  # shade smudges stay modest, not mud-puddle blobs
        if len(cells) > 80:
            for y, x in cells:
                dark[y, x] = False
    out[light] = IDX["earth_light"]
    out[dark & ~light] = IDX["earth_dark"]
    placed = []
    tries = 0
    while len(placed) < n_pebbles and tries < 500:
        tries += 1
        x, y = int(rng.integers(0, pw)), int(rng.integers(0, ph))
        if any(min((x - px) % pw, (px - x) % pw) ** 2 + min((y - py) % ph, (py - y) % ph) ** 2 < 12 ** 2
               for px, py in placed):
            continue
        # mostly warm pebbles; occasional grey stone (~1/5)
        stamps = _PEBBLES if rng.random() < 0.25 else _PEBBLES[:-1]
        for dx, dy, c in stamps[int(rng.integers(0, len(stamps)))]:
            out[(y + dy) % ph, (x + dx) % pw] = IDX[c]
        placed.append((x, y))
    placed_c, tries = [], 0
    while len(placed_c) < n_cracks and tries < 500:
        tries += 1
        x, y = int(rng.integers(0, pw)), int(rng.integers(0, ph))
        if x % T in (0, T - 1) or y % T in (0, T - 1):
            continue  # don't park a crack on a 16px tile border (would look like a grid)
        if any(min((x - px) % pw, (px - x) % pw) ** 2 + min((y - py) % ph, (py - y) % ph) ** 2 < 13 ** 2
               for px, py in placed + placed_c):
            continue
        for dx, dy in _CRACKS[int(rng.integers(0, len(_CRACKS)))]:
            out[(y + dy) % ph, (x + dx) % pw] = IDX["earth_dark"]
        placed_c.append((x, y))
    return out


def split_tiles(field, t=T):
    """split a periodic field into a [ny][nx] list of t x t tiles."""
    h, w = field.shape
    return [[field[y:y + t, x:x + t].copy() for x in range(0, w, t)] for y in range(0, h, t)]



def save(tiles, path):
    arr = np.zeros((T, T * len(tiles), 4), np.uint8)
    for i, t in enumerate(tiles):
        for y in range(T):
            for x in range(T):
                arr[y, i * T + x, :3] = RGB[t[y, x]]
    arr[..., 3] = 255
    Image.fromarray(arr, "RGBA").save(path)
    print("wrote", path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("swatch"); p.add_argument("outdir")
    p.add_argument("--grass", required=True); p.add_argument("--dirt", required=True)
    p.add_argument("--native", type=float, default=3.33)
    p.add_argument("--variants", type=int, default=3)
    p.add_argument("--seed", type=int, default=7)
    a = p.parse_args()
    rng = np.random.default_rng(a.seed)
    img = Image.open(a.swatch).convert("RGB")
    box = lambda s: tuple(int(v) for v in s.split(","))
    g = native(img, box(a.grass), a.native, "forest_grass")
    d = native(img, box(a.dirt), a.native, "forest_dirt")
    out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)

    def crops(src, n):
        H, W = src.shape
        ys = np.linspace(0, H - T, n + 1).astype(int); xs = np.linspace(0, W - T, n + 1).astype(int)
        return [src[ys[i]:ys[i] + T, xs[(i * 2 + 1) % (n + 1)]:xs[(i * 2 + 1) % (n + 1)] + T]
                for i in range(n + 1)]

    gc = crops(g, a.variants)
    gbase = make_periodic(gc[0], rng)
    ground = [gbase] + [ring_from(gbase, c, rng) for c in gc[1:a.variants]]
    dbase = make_periodic(crops(d, 1)[0], rng)
    save(ground, out / "forest_ground.png")
    save([dbase], out / "forest_dirt.png")
    save([path_tile(m, gbase, dbase, rng) for m in range(16)], out / "forest_path.png")


if __name__ == "__main__":
    main()
