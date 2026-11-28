"""Ground trees and props so they sit in the terrain instead of floating.

Targeted pixel edits at the sprite base only (no regeneration, no restyle):
  * drop the hard 1px outline along the underside of roots / bases
  * bake a tight dark contact shadow hugging the footprint (1-2px, rounded ends)
  * stamp a few season-coloured grass blades (snow drift in winter, plus leaf litter
    in fall) so they overlap the front of the root flare / bush base

Soft canopy / ambient shadows stay as a separate sheet (`forest_shadows.png`); draw them
UNDER the sprite with the sprite sitting ON the shadow (see `shadow_pos`).
"""
import numpy as np

from palette import IDX as I

# colours used as silhouette outline at the base, across all four seasons
OUTLINE = {I[n] for n in (
    "outline", "lush_shadow", "canopy_deep", "green_dark", "green_forest",
    "red_dark", "loam_dark", "pine",
)}

# short front tufts: rows top -> bottom, roles D/L/H (root / blade / tip)
TUFTS = (
    [".L.",
     "LDL",
     ".D."],
    ["L.L",
     "LDL"],
    [".L.L.",
     "LDLDL"],
    ["L.L.L",
     ".DLD."],
)
# winter: rounded 2px snow drifts (S shade, W white, N snow)
DRIFTS = (
    [".W.",
     "SNS"],
    [".WW.",
     "SNNS"],
    ["W.W",
     "SNS"],
)
LEAVES = (
    [(0, 0, "orange"), (1, 0, "rust")],
    [(0, 0, "gold"), (0, 1, "gold_dark")],
    [(0, 0, "red"), (1, 1, "crimson")],
    [(0, 0, "yellow")],
)

GRASS_ROLE = {
    "summer": {"D": "lush_dark", "L": "lush_light", "H": "lush_hi"},
    "spring": {"D": "green", "L": "green_light", "H": "green_pale"},
    "fall": {"D": "grass_fall_dark", "L": "grass_fall_light", "H": "gold"},
    "winter": {"D": "snow_shade", "L": "snow", "H": "white_warm"},
}

# how many front tufts, and how far up the sprite we may edit (px from the bottom)
KIND = {
    "tree_round": dict(tufts=4, reach=8, widen=0, depth=2),
    "tree_pine": dict(tufts=3, reach=7, widen=0, depth=2),
    "bush_berry": dict(tufts=2, reach=5, widen=0, depth=2),
    "bush_flower": dict(tufts=2, reach=5, widen=0, depth=2),
    "bush": dict(tufts=2, reach=5, widen=0, depth=2),
    "rock_large": dict(tufts=2, reach=4, widen=0, depth=2),
    "rock_small": dict(tufts=1, reach=4, widen=0, depth=1),
    "stump": dict(tufts=2, reach=5, widen=0, depth=2),
    "log": dict(tufts=2, reach=4, widen=0, depth=2),
    "fern": dict(tufts=2, reach=4, widen=0, depth=1),
    "mushrooms": dict(tufts=1, reach=4, widen=0, depth=1),
    # grassland biome
    "tree_apple": dict(tufts=4, reach=8, widen=0, depth=2),
    "boulder": dict(tufts=2, reach=4, widen=0, depth=2),
    "stones": dict(tufts=1, reach=4, widen=0, depth=1),
    "shrub": dict(tufts=2, reach=5, widen=0, depth=2),
    "wildflowers_mixed": dict(tufts=1, reach=4, widen=0, depth=1),
    "wildflowers_pink": dict(tufts=1, reach=4, widen=0, depth=1),
    "wildflowers_gold": dict(tufts=1, reach=4, widen=0, depth=1),
}

# soft-shadow draw: sprite sits ON the shadow (top of the opaque shadow 2px above the origin)
SHADOW_OVERLAP = 2
SHADOW_ALPHA = 0.45
# tighter prop ellipses (w, h); trees keep their wider canopy-shadow sizes
SOFT_SHADOWS = {
    "shadow_tree_round": (44, 12),
    "shadow_tree_pine": (30, 9),
    "shadow_bush": (18, 5),
    "shadow_rock": (16, 5),
    "shadow_small": (10, 3),
    "shadow_log": (22, 5),
}


def shadow_pos(cx, by, sh, overlap=SHADOW_OVERLAP):
    """top-left of a (already tightly cropped) soft-shadow image so the sprite
    whose bottom-center is (cx, by) sits on it. `sh` is a PIL image."""
    return int(cx - sh.width / 2), int(by - overlap)


def _h(*v):
    h = 2166136261
    for x in v:
        if isinstance(x, str):
            for ch in x:
                h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
            continue
        h = ((h ^ (int(x) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 16; h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13; h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 0xFFFFFFFF


def _bottom(idx):
    """last row that has any opaque pixel, or -1."""
    rows = np.where((idx >= 0).any(1))[0]
    return int(rows[-1]) if len(rows) else -1


def _fill_neighbour(idx, y, x):
    H, W = idx.shape
    for dy, dx in ((-1, 0), (-1, -1), (-1, 1), (0, -1), (0, 1), (-2, 0)):
        ny, nx = y + dy, x + dx
        if 0 <= ny < H and 0 <= nx < W and idx[ny, nx] >= 0 and idx[ny, nx] not in OUTLINE:
            return idx[ny, nx]
    return None


def remove_base_outline(idx, reach):
    """recolour underside outline to the inward fill (roots taper into the ground);
    drop hanging outline tips that have no fill neighbour."""
    out = idx.copy()
    H, W = out.shape
    yb = _bottom(out)
    if yb < 0:
        return out
    for y in range(max(0, yb - reach), H):
        for x in range(W):
            if out[y, x] < 0 or out[y, x] not in OUTLINE:
                continue
            below = out[y + 1, x] if y + 1 < H else -1
            if below >= 0:
                continue  # not an underside pixel
            fill = _fill_neighbour(out, y, x)
            out[y, x] = fill if fill is not None else -1
    return out


def contact_color(season):
    return I[{"summer": "lush_shadow", "spring": "lush_shadow",
              "fall": "loam_dark", "winter": "brown_dark"}[season]]


def contact_shadow(idx, widen=0, depth=2, color=None, reach=8):
    """tight dark ellipse hugging the footprint, painted only in empty pixels under
    (and, for a 1px mid-line, between) the roots. Ends are 1px; the middle is `depth` px."""
    color = I["lush_shadow"] if color is None else color
    out = idx.copy()
    H, W = out.shape
    # footprint = columns that have pixels in the lower `reach` rows (not the canopy)
    low = np.full(W, -1)
    yb = _bottom(out)
    band0 = 0 if reach is None else max(0, yb - reach)
    for x in range(W):
        ys = np.where(out[band0:, x] >= 0)[0]
        if len(ys):
            low[x] = int(ys[-1]) + band0
    xs = np.where(low >= 0)[0]
    if len(xs) == 0:
        return out
    x0, x1 = int(xs[0]) - widen, int(xs[-1]) + widen
    x0, x1 = max(0, x0), min(W - 1, x1)
    y_bot = int(low[low >= 0].max())
    cx = (x0 + x1) / 2
    rx = max((x1 - x0) / 2 * 0.92, 1.0)  # slightly inside the outermost root tips
    for x in range(x0, x1 + 1):
        if ((x - cx) / rx) ** 2 > 1.0:
            continue
        # hug this column's underside; in a gap between roots, a 1px connector at the ground line
        if low[x] >= 0:
            start = low[x] + 1
            thick = depth if abs((x - cx) / rx) < 0.55 else 1
        else:
            start, thick = y_bot, 1
        for k in range(thick):
            y = start + k
            if 0 <= y < H and out[y, x] < 0:
                out[y, x] = color
    return out


def _stamp(idx, rows, x0, y0, role, allow=None):
    """y0 is the bottom of the stamp. `allow` is a bool mask of pixels we may write
    (body of the object plus a short band in front of the footprint)."""
    H, W = idx.shape
    out = idx.copy()
    h, w = len(rows), len(rows[0])
    top = y0 - h + 1
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in " .":
                continue
            y, x = top + j, x0 + i - w // 2
            if 0 <= y < H and 0 <= x < W and (allow is None or allow[y, x]):
                out[y, x] = I[role[ch]]
    return out


def overlap_tufts(idx, season, name, n_tufts, reach, seed, grass_role=None):
    """a few tufts / drifts along the front of the base, overlapping the flare."""
    out = idx.copy()
    H, W = out.shape
    yb = _bottom(out)
    if yb < 0:
        return out
    # columns that have content in the lower reach
    xs = [x for x in range(W) if (out[max(0, yb - reach):yb + 1, x] >= 0).any()]
    if not xs:
        return out
    x0, x1 = xs[0], xs[-1]
    # inset so tufts sit on the flare, not in empty air to the sides
    span = x1 - x0
    if span < 3:
        sites = [(x0 + x1) // 2]
    else:
        inset = max(1, span // 6)
        lo, hi = x0 + inset, x1 - inset
        if n_tufts == 1:
            sites = [(lo + hi) // 2]
        else:
            sites = [int(lo + i * (hi - lo) / (n_tufts - 1)) for i in range(n_tufts)]
    # tufts may overlap the body or sit in a 2px band in front of the footprint — never as side wings
    allow = out >= 0
    for x in xs:
        yfill = int(np.where(out[:, x] >= 0)[0][-1])
        for y in range(yfill, min(H, yfill + 3)):
            allow[y, x] = True
    # smaller tufts on props (the 5-wide ones sprout past a 16px bush)
    palette_t = TUFTS if name.startswith("tree") else TUFTS[:2]
    role = (grass_role or GRASS_ROLE)[season]
    for i, x in enumerate(sites):
        if season == "winter":
            rows = DRIFTS[int(_h(seed, name, i) * len(DRIFTS)) % len(DRIFTS)]
            out = _stamp(out, rows, x, yb, {"W": "white_warm", "S": "snow_shade", "N": "snow"}, allow)
        else:
            rows = palette_t[int(_h(seed, name, i) * len(palette_t)) % len(palette_t)]
            out = _stamp(out, rows, x, yb, role, allow)
            if season == "fall" and _h(seed, i, 9) < 0.7:
                leaf = LEAVES[int(_h(seed, i, 3) * len(LEAVES)) % len(LEAVES)]
                for dx, dy, c in leaf:
                    yy, xx = yb - 1 + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and allow[yy, xx]:
                        out[yy, xx] = I[c]
    return out


def ground_sprite(idx, season, name, grass_role=None):
    """return a grounded copy of a palette-index sprite. Unknown names pass through."""
    if name not in KIND or idx is None:
        return idx
    cfg = KIND[name]
    out = remove_base_outline(idx, cfg["reach"])
    out = overlap_tufts(out, season, name, cfg["tufts"], cfg["reach"], seed=21, grass_role=grass_role)
    out = contact_shadow(out, widen=cfg["widen"], depth=cfg["depth"], color=contact_color(season), reach=cfg["reach"])
    return out
