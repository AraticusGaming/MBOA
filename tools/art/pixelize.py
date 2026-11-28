"""MBOA pixelize: turn a generated (painted / fake-pixel) image into a game-ready sprite.

Pipeline (see docs/art/STYLE_PROMPT.md):
  1. remove the flat chroma background (colour sampled from the image border, Lab distance)
  2. crop to the subject bounding box
  3. downscale to the target content height with a block method (--method)
  4. quantise to palette.py colours (Lab / perceptual distance, no dithering),
     optionally limited to the N most used colours (--max-colors) for a tighter look
  4b. --ramp/--only restrict to an asset colour ramp (RAMPS below)
  5. alpha forced to 0/255
  6. cleanup: drop orphan pixels, optional outer outline (--outline)
  7. optional hand-fix list (--fix JSON: {"x,y": "palette_name" | null})
  8. paste into the cell (--cell WxH) with bottom-center anchor; write PNG + 8x preview

Usage:
  python3 tools/art/pixelize.py IN.png OUT.png --height 18 --cell 32x32 \
      [--method mode|box|edge] [--max-colors 14] [--outline keep|close|wrap] \
      [--fix fixes.json] [--preview-scale 8] [--exclude green,blue,...]

Methods:
  box  - area-average each block in RGB, then quantise (soft, can blur small features)
  mode - quantise at full res first, then take the most common palette colour per block
  edge - like mode, but a block whose share of the outline colour >= --edge-share
         becomes outline (keeps the 1px plum line through the downscale).
  feature - edge, but outline never wins a fill block by plurality: blocks become outline
         only when the line covers >= --edge-share, else the commonest non-line colour.
         Cleanest on fake-pixel generator output; pair with --outline wrap.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from palette import PALETTE, RGB, IDX  # noqa: E402

OUTLINE = IDX["outline"]

KEEP = {IDX[n] for n in ("white_warm", "pink", "ember_amber")}  # never despeckled

# Per-asset colour ramps: an asset may only use its ramp, so every frame / pose / later
# re-generation lands on exactly the same colours. Add a ramp here for each new asset.
RAMPS = {
    "cinderkin": ["outline", "fur_grey_dark", "fur_grey", "fur_grey_light", "fur_cream_shade",
                  "cream", "white_warm", "pink", "ember_deep", "ember_vein", "ember_orange",
                  "ember_amber", "ember_glow"],
    # forest biome (tiles + props); trees use "pine"
    "forest_grass": ["green_forest", "green", "green_grass", "green_light", "brown", "brown_mid"],
    "forest_dirt": ["soil_dark", "soil_wet", "brown_dark", "brown", "brown_mid", "brown_light",
                    "tan", "sand", "loam", "loam_dark"],
    "forest_props": ["outline", "green_dark", "green_forest", "green", "green_grass",
                     "green_light", "green_pale", "moss", "canopy_deep", "brown_dark", "brown",
                     "brown_mid", "brown_light", "tan", "sand", "stone_dark", "stone",
                     "stone_light", "stone_pale", "pink", "white_warm", "yellow", "red"],
    # forest v2 (lush)
    "lush_grass": ["lush_dark", "lush_mid", "lush_light", "lush_hi"],
    "earth": ["earth_dark", "earth", "earth_light", "tan", "brown_mid"],
    "leaf": ["lush_shadow", "lush_dark", "lush_mid", "lush_light", "lush_hi", "canopy_deep",
             "brown_dark", "brown", "brown_mid", "brown_light", "earth", "earth_dark"],
    "props2": ["lush_shadow", "lush_dark", "lush_mid", "lush_light", "lush_hi", "canopy_deep",
               "brown_dark", "brown", "brown_mid", "brown_light", "tan", "sand", "earth",
               "earth_dark", "earth_light", "stone_dark", "stone", "stone_light", "stone_pale",
               "red_dark", "red", "pink", "white_warm", "cream", "yellow", "blue", "blue_light",
               "gold", "outline"],
    # starter crops (carrot, strawberry, potato, cabbage, waxweed) + their harvest icons
    "crops": ["lush_shadow", "lush_dark", "lush_mid", "lush_light", "lush_hi", "canopy_deep",
              "meadow_dark", "meadow_mid", "meadow_light", "meadow_hi", "green_pale",
              "soil_dark", "soil_wet", "brown_dark", "brown", "brown_mid", "brown_light", "tan",
              "sand", "cream", "white_warm", "yellow", "yellow_pale", "gold", "gold_dark",
              "orange", "rust", "ember_orange", "red_dark", "red", "crimson", "pink"],
    "pine": ["outline", "canopy_deep", "pine", "pine_light", "green_forest", "green_dark",
             "green", "brown_dark", "brown", "brown_mid", "red_dark", "rust"],
}


# ---------- colour maths ----------
def srgb_to_lab(rgb):
    a = np.asarray(rgb, dtype=np.float64) / 255.0
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = a @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    L = 116 * f[..., 1] - 16
    A = 500 * (f[..., 0] - f[..., 1])
    B = 200 * (f[..., 1] - f[..., 2])
    return np.stack([L, A, B], -1)


PAL_LAB = srgb_to_lab(np.array(RGB))


def quantise(rgb, allowed):
    """rgb (...,3) -> palette index array, nearest in Lab among `allowed` indices."""
    lab = srgb_to_lab(rgb)
    pl = PAL_LAB[allowed]
    d = ((lab[..., None, :] - pl) ** 2).sum(-1)
    return np.asarray(allowed)[d.argmin(-1)]


# ---------- steps ----------
def chroma_mask(rgb, tol):
    h, w, _ = rgb.shape
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    bg = np.median(border, 0)
    d = np.sqrt(((srgb_to_lab(rgb) - srgb_to_lab(bg)) ** 2).sum(-1))
    return d > tol, bg


def block_edges(n_src, n_dst):
    e = np.linspace(0, n_src, n_dst + 1)
    return np.round(e).astype(int)


def set_outline(name):
    global OUTLINE
    OUTLINE = IDX[name]


def downscale(rgb, mask, qidx, H, W, method, edge_share, cover, contrast=0.0):
    ys, xs = block_edges(rgb.shape[0], H), block_edges(rgb.shape[1], W)
    out = np.full((H, W), -1, int)
    for j in range(H):
        for i in range(W):
            y0, y1, x0, x1 = ys[j], max(ys[j + 1], ys[j] + 1), xs[i], max(xs[i + 1], xs[i] + 1)
            m = mask[y0:y1, x0:x1]
            if m.mean() < cover:
                continue
            if method == "box":
                out[j, i] = -2  # filled later
                continue
            vals = qidx[y0:y1, x0:x1][m]
            cnt = np.bincount(vals, minlength=len(RGB))
            if method in ("edge", "feature") and cnt[OUTLINE] >= edge_share * len(vals):
                out[j, i] = OUTLINE
            elif method == "feature":
                cnt = cnt.astype(np.float64)
                cnt[OUTLINE] = 0  # thin source lines never win a fill block
                if contrast and cnt.sum():
                    # salient colours (far from the local average, e.g. eye amber, catchlight,
                    # nose) get a boost so tiny features survive the reduction
                    Y0, Y1 = ys[max(j - 1, 0)], ys[min(j + 2, H)]
                    X0, X1 = xs[max(i - 1, 0)], xs[min(i + 2, W)]
                    nm = mask[Y0:Y1, X0:X1]
                    local = PAL_LAB[qidx[Y0:Y1, X0:X1][nm]].mean(0)
                    dist = np.sqrt(((PAL_LAB - local) ** 2).sum(-1))
                    cnt = cnt * (1 + contrast * dist / 100.0)
                out[j, i] = cnt.argmax() if cnt.sum() else OUTLINE
            else:
                out[j, i] = cnt.argmax()
    if method == "box":
        small = np.asarray(Image.fromarray(rgb).resize((W, H), Image.BOX), dtype=np.float64)
        return out, small
    return out, None


def limit_colours(idx, allowed, max_colors):
    used = idx[idx >= 0]
    cnt = np.bincount(used, minlength=len(RGB))
    keep = [i for i in np.argsort(-cnt) if cnt[i] > 0][:max_colors]
    if OUTLINE in allowed and OUTLINE not in keep and cnt[OUTLINE] > 0:
        keep[-1] = OUTLINE
    keep = np.array(sorted(keep))
    lab = PAL_LAB[idx.clip(0)]
    d = ((lab[..., None, :] - PAL_LAB[keep]) ** 2).sum(-1)
    new = keep[d.argmin(-1)]
    return np.where(idx >= 0, new, -1)


def neighbours(idx, j, i):
    H, W = idx.shape
    for dj, di in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        y, x = j + dj, i + di
        yield (idx[y, x] if 0 <= y < H and 0 <= x < W else -1)


def cleanup(idx, outline):
    H, W = idx.shape
    # orphan opaque pixels (no opaque 4-neighbour) -> transparent
    for j in range(H):
        for i in range(W):
            if idx[j, i] >= 0 and all(n < 0 for n in neighbours(idx, j, i)):
                idx[j, i] = -1
    # single-pixel holes inside the silhouette -> fill with the commonest neighbour
    for j in range(H):
        for i in range(W):
            if idx[j, i] < 0:
                nb = [n for n in neighbours(idx, j, i)]
                if all(n >= 0 for n in nb):
                    idx[j, i] = max(set(nb), key=nb.count)
    if outline == "close":
        # silhouette-edge pixels that are a light colour next to background -> outline,
        # only where the edge pixel has >=2 opaque neighbours (keeps 1px tips readable)
        src = idx.copy()
        for j in range(H):
            for i in range(W):
                if src[j, i] < 0 or src[j, i] == OUTLINE:
                    continue
                nb = list(neighbours(src, j, i))
                if any(n < 0 for n in nb) and sum(n >= 0 for n in nb) >= 3:
                    idx[j, i] = OUTLINE
    elif outline == "wrap":
        src = idx.copy()
        for j in range(H):
            for i in range(W):
                if src[j, i] < 0 and any(n >= 0 and n != OUTLINE for n in neighbours(src, j, i)):
                    idx[j, i] = OUTLINE
    return idx


def despeckle_pass(idx):
    """A lone fill pixel whose 4 neighbours all share one other fill colour takes that colour
    (kills fur salt-and-pepper). Outline pixels and salient colours listed in KEEP survive."""
    src = idx.copy()
    H, W = idx.shape
    for j in range(1, H - 1):
        for i in range(1, W - 1):
            v = src[j, i]
            if v < 0 or v == OUTLINE or v in KEEP:
                continue
            nb = list(neighbours(src, j, i))
            if len(set(nb)) == 1 and nb[0] >= 0 and nb[0] != OUTLINE and nb[0] != v:
                idx[j, i] = nb[0]
    return idx


def apply_fixes(idx, fixes, offset=(0, 0)):
    for k, v in fixes.items():
        x, y = (int(t) for t in k.split(","))
        idx[y, x] = -1 if v is None else IDX[v]
    return idx


def to_image(idx):
    H, W = idx.shape
    arr = np.zeros((H, W, 4), np.uint8)
    for j in range(H):
        for i in range(W):
            if idx[j, i] >= 0:
                arr[j, i, :3] = RGB[idx[j, i]]
                arr[j, i, 3] = 255
    return Image.fromarray(arr, "RGBA")


def pixelize(src, height, method="edge", max_colors=14, outline="keep", tol=28.0,
             edge_share=0.3, cover=0.5, exclude=(), fixes=None, width=None, only=None, contrast=1.0, despeckle=True):
    rgb = np.asarray(Image.open(src).convert("RGB"))
    mask, _ = chroma_mask(rgb, tol)
    ys, xs = np.where(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb, mask = rgb[y0:y1, x0:x1], mask[y0:y1, x0:x1]
    pad = 1 if outline == "wrap" else 0  # wrap adds 1px all round; keep total = height
    H = height - 2 * pad
    W = (width - 2 * pad) if width else max(1, round(rgb.shape[1] * H / rgb.shape[0]))
    allowed = [i for i, (n, _) in enumerate(PALETTE) if n not in exclude]
    if only:
        allowed = [IDX[n] for n in only]
    qidx = quantise(rgb.astype(np.float64), allowed) if method != "box" else None
    idx, small = downscale(rgb, mask, qidx, H, W, method, edge_share, cover, contrast)
    if method == "box":
        q = quantise(small, allowed)
        idx = np.where(idx == -2, q, -1)
    if max_colors:
        idx = limit_colours(idx, allowed, max_colors)
    if despeckle:
        idx = despeckle_pass(idx)
    if pad:
        idx = np.pad(idx, pad, constant_values=-1)
    idx = cleanup(idx, outline)
    if fixes:
        idx = apply_fixes(idx, fixes)
    return idx


def place(img, cell):
    cw, ch = cell
    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    w, h = img.size
    out.paste(img, ((cw - w) // 2, ch - h - 1 if h < ch else 0), img)  # 1px foot margin
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("src"); p.add_argument("out")
    p.add_argument("--height", type=int, required=True, help="content height in px (incl. ears)")
    p.add_argument("--width", type=int, default=None, help="force content width (default: keep aspect)")
    p.add_argument("--cell", default="32x32")
    p.add_argument("--method", default="feature", choices=["feature", "edge", "mode", "box"])
    p.add_argument("--max-colors", type=int, default=14)
    p.add_argument("--outline", default="keep", choices=["keep", "close", "wrap"])
    p.add_argument("--tol", type=float, default=28.0, help="chroma Lab distance")
    p.add_argument("--edge-share", type=float, default=0.3)
    p.add_argument("--cover", type=float, default=0.5, help="block opacity threshold")
    p.add_argument("--exclude", default="", help="comma list of palette names to forbid")
    p.add_argument("--only", default="", help="comma list of palette names to allow (asset colour ramp)")
    p.add_argument("--ramp", default=None, help="named ramp from RAMPS (e.g. cinderkin)")
    p.add_argument("--fix", default=None, help="JSON {\"x,y\": name|null} in content coords")
    p.add_argument("--contrast", type=float, default=1.0, help="feature method salience boost (0=off)")
    p.add_argument("--no-despeckle", action="store_true")
    p.add_argument("--outline-color", default="outline", help="palette name used as the line colour")
    p.add_argument("--preview-scale", type=int, default=8)
    a = p.parse_args(argv)
    fixes = json.loads(Path(a.fix).read_text()) if a.fix else None
    set_outline(a.outline_color)
    idx = pixelize(a.src, a.height, a.method, a.max_colors, a.outline, a.tol, a.edge_share,
                   a.cover, tuple(filter(None, a.exclude.split(","))), fixes, a.width,
                   RAMPS[a.ramp] if a.ramp else (list(filter(None, a.only.split(","))) or None),
                   a.contrast, not a.no_despeckle)
    cell = tuple(int(v) for v in a.cell.lower().split("x"))
    sprite = place(to_image(idx), cell)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sprite.save(out)
    s = a.preview_scale
    if s:
        sprite.resize((cell[0] * s, cell[1] * s), Image.NEAREST).save(out.with_name(out.stem + f"_{s}x.png"))
    used = sorted({PALETTE[i][0] for i in idx.flatten() if i >= 0})
    print(f"{out}: content {idx.shape[1]}x{idx.shape[0]} in {cell[0]}x{cell[1]}, {len(used)} colours: {', '.join(used)}")


if __name__ == "__main__":
    main()
