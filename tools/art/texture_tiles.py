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
