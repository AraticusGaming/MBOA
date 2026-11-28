"""Cinderkin calm 64x64 portrait (variant C, polished).
Base = reference-derived calm portrait from gen_cinderkin_portrait_ref.py; this file is the hand-edit layer on top
(eyes, muzzle, ear tips, wing membranes, lower third). Palette colours only, hard pixels, transparent bg.
Usage: python3 tools/art/gen_cinderkin_portrait.py [out.png]
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import gen_cinderkin_portrait_ref as R
from gen_cinderkin_portrait_ref import I, put, stamp, fill, to_image

DEFAULT_OUT = Path(__file__).resolve().parents[2] / "assets" / "portraits" / "cinderkin_portrait.png"

L = {  # one-letter legend
    "#": "outline", "d": "fur_grey_dark", "g": "fur_grey", "l": "fur_grey_light", "p": "stone_pale",
    "s": "fur_cream_shade", "n": "sand", "c": "cream", "w": "white_warm",
    "1": "ember_deep", "2": "ember_vein", "3": "ember_orange", "4": "ember_amber", "5": "ember_yellow", "6": "ember_cream",
    "P": "pink", "k": "skin", "K": "skin_shadow", "b": "brown_mid",
}

def S(idx, x0, y0, rows):
    """stamp rows with the legend; '.' = leave untouched, '_' = clear to transparent"""
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch == ".":
                continue
            put(idx, x0 + dx, y0 + dy, None if ch == "_" else L[ch])

# ------------------------------------------------------------------ 1. eyes: bright iris, thin dark rim
EYE = [
    "..####..",
    ".#3ww3#.",
    "#3ww##3#",
    "#34###4#",
    "#444444#",
    "#455554#",
    "#555556#",
    ".#5555#.",
    "..####..",
]

def edit_eyes(idx):
    for ex in (13, 28):
        # soften the old socket: clear the box + a margin to light fur
        fill(idx, ex - 1, 30, ex + 8, 40, "fur_grey")
        S(idx, ex, 31, EYE)
        for dx in range(1, 7):                        # lid shadow only one row above
            put(idx, ex + dx, 30, "fur_grey_dark" if dx in (1, 2, 5, 6) else "fur_grey")
        for dx in range(0, 8):                        # soft lit rim under the eye
            put(idx, ex + dx, 40, "fur_grey_light" if dx % 2 else "fur_grey")

# ------------------------------------------------------------------ 2. muzzle: rounded, lit from upper-left
MUZZLE = [   # x 17..31, y 40..47 ; centre column = x24
    "nccwwwwwwwwwccn",
    "cwwwwwwwwwwwwwc",
    "cwwwwwKPKwwwwwc",
    "cwwwwwwbwwwwwwc",
    "cwwwwKKwKKwwwwc",
    "cwwwwwcccwwwwwc",
    "nncwwwwwwwwwcnn",
    "snnnccwwwwcnnns",
]

def edit_muzzle(idx):
    S(idx, 17, 40, MUZZLE)

# ------------------------------------------------------------------ 3. ears: veined inner ear, rounded-pointed tips
EMB = {I[n] for n in ("ember_deep", "ember_vein", "ember_orange", "ember_amber", "ember_yellow", "ember_cream")}

def _nb_outline(idx, x, y):
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        xx, yy = x + dx, y + dy
        if 0 <= xx < 64 and 0 <= yy < 64 and idx[yy, xx] == I["outline"]:
            return True
    return False

def _nb_empty(idx, x, y):
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        xx, yy = x + dx, y + dy
        if not (0 <= xx < 64 and 0 <= yy < 64) or idx[yy, xx] < 0:
            return True
    return False

def _line(p, q):
    (x0, y0), (x1, y1) = p, q
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(int(round(x0 + (x1 - x0) * i / n)), int(round(y0 + (y1 - y0) * i / n))) for i in range(n + 1)]

def recolor_membrane(idx, region, root, targets, outer_amber, deep_len=5):
    """Soft membrane: orange base with a faint rim shade, amber glow toward the outer edge and a few thin
    hand-placed veins radiating from the root (ember_vein, deeper near the root). No dark masses."""
    x0, y0, x1, y1 = region
    rx, ry = root
    pts = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if idx[y, x] in EMB]
    ptset = set(pts)
    dmax = max(np.hypot(x - rx, y - ry) for x, y in pts)
    for x, y in pts:
        d = np.hypot(x - rx, y - ry) / dmax
        c = "ember_orange"
        if d > outer_amber:
            c = "ember_amber"
        if _nb_outline(idx, x, y) and d < 0.92:
            c = "ember_vein"
        put(idx, x, y, c)
    for t in targets:
        for i, (x, y) in enumerate(_line(root, t)):
            if (x, y) in ptset and i > 1 and not _nb_outline(idx, x, y):
                put(idx, x, y, "ember_deep" if i < deep_len else "ember_vein")
    return pts

def edit_ears(idx):
    recolor_membrane(idx, (3, 14, 13, 34), (11, 31), [(6, 17), (5, 21), (6, 25), (8, 20), (9, 24)], 0.85, 3)
    recolor_membrane(idx, (40, 14, 56, 37), (43, 33), [(51, 17), (53, 21), (51, 26), (48, 20), (49, 25)], 0.85, 3)
    # left ear tip: clear flat top, rebuild rounded-pointed tip
    fill(idx, 3, 14, 17, 19, None)
    S(idx, 3, 15, [
        "...##",
        "..#23#",
        ".#2332#",
        ".#23332#",
        ".#233332#",
    ])
    # right ear tip: remove the thick dark bar, rebuild
    fill(idx, 45, 14, 58, 19, None)
    put(idx, 45, 19, "fur_grey"); put(idx, 46, 19, "fur_grey")
    S(idx, 47, 15, [
        "....##",
        "...#23#",
        "..#2332#",
        ".#23332#",
        "#233332#",
    ])

# ------------------------------------------------------------------ 5. wings: soft membrane, no dark mass
def edit_wings(idx):
    # right wing: the reference left a fat black wedge under the top edge; open it up into membrane
    for y in range(40, 47):
        for x in range(44, 63):
            if idx[y, x] == I["outline"] and not _nb_empty(idx, x, y):
                put(idx, x, y, "ember_orange")
    pl = recolor_membrane(idx, (0, 38, 18, 52), (17, 46), [(0, 41), (1, 44), (3, 48), (6, 50), (0, 46)], 0.60, 6)
    pr = recolor_membrane(idx, (42, 38, 63, 54), (43, 44), [(63, 42), (62, 46), (58, 51), (52, 52), (62, 49)], 0.62, 6)
    # deep rim on exposed membrane edges (replaces hard black bars)
    for pts in (pl, pr):
        for x, y in pts:
            if idx[y, x] in EMB and _nb_empty(idx, x, y):
                put(idx, x, y, "ember_deep")

# ------------------------------------------------------------------ 4. lower third: readable fur clumps, clean silhouette
# zone map: (x0, x1, zone) per row. G grey fur, C cream chest ruff, T toe cream, '#' hand-placed line, d dark notch
ZONES = {
    48: [(18, 19, "G"), (20, 31, "C"), (32, 39, "G")],
    49: [(18, 19, "G"), (20, 31, "C"), (32, 39, "G")],
    50: [(18, 19, "G"), (20, 31, "C"), (32, 40, "G")],
    51: [(18, 20, "G"), (21, 30, "C"), (31, 40, "G")],
    52: [(18, 21, "G"), (22, 29, "C"), (30, 40, "G")],
    53: [(18, 21, "G"), (22, 29, "C"), (30, 45, "G")],
    54: [(18, 22, "G"), (23, 28, "C"), (29, 46, "G")],
    55: [(18, 22, "G"), (23, 28, "C"), (29, 46, "G")],
    56: [(18, 22, "G"), (23, 27, "C"), (28, 46, "G")],
    57: [(18, 23, "G"), (24, 27, "C"), (28, 46, "G")],
    58: [(18, 23, "G"), (24, 26, "C"), (27, 46, "G")],
}
for _y in range(59, 64):
    ZONES[_y] = [(17, 23, "G"), (24, 26, "C"), (27, 33, "G"), (35, 46, "G")]
for _y in (62, 63):
    ZONES[_y] = [(17, 23, "T"), (24, 26, "C"), (27, 33, "T"), (35, 46, "G")]
TAIL = {53: (59, 61), 54: (56, 63), 55: (53, 63), 56: (51, 63), 57: (49, 63)}
for _y in range(58, 64):
    TAIL[_y] = (48, 63)

TONES = {"G": ("fur_grey_light", "fur_grey", "fur_grey_dark", "stone_pale"),
         "C": ("white_warm", "cream", "sand", "white_warm"),
         "T": ("white_warm", "cream", "fur_cream_shade", "white_warm")}

def _hash(x, y, k=0):
    h = (x * 73856093) ^ (y * 19349663) ^ (k * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0

def fur_tone(x, y, zone, sx, sy, y0=47, bias=0.0):
    """rows of downward-pointing tufts: short chevron notch under some tufts, lit left edge, shaded lower right"""
    lit, mid, shade, spark = TONES[zone]
    r = (y - y0) // sy
    ly = (y - y0) - r * sy
    off = (sx / 2.0 if r % 2 else 0.0) + (_hash(0, r, 5) - 0.5) * 2.0
    k = round((x - off) / sx)
    cx = k * sx + off
    dx = x - cx
    th = _hash(k, r, 7)
    line = sy - 1 - int(abs(dx) * 0.8)
    if ly == line and abs(dx) <= sx / 2.0 - 0.5 and th > 0.35:
        return shade
    if ly > line:
        return mid
    if dx < -0.4 and ly <= 1 + int(th * 2):
        return lit if _hash(x, y, 3) > 0.25 else spark
    if dx < 0.6 and ly <= line - 1 and th > 0.6:
        return lit
    if bias + (y - y0) * 0.03 + max(dx, 0) * 0.1 > 0.85 and _hash(x, y, 4) > 0.4:
        return shade
    return mid

def edit_lower(idx):
    fill(idx, 14, 48, 41, 63, None)
    fill(idx, 42, 53, 47, 63, None)
    fill(idx, 47, 52, 63, 63, None)
    for y, segs in ZONES.items():
        for x0, x1, z in segs:
            for x in range(x0, x1 + 1):
                sx, sy = (5, 4) if z in "CT" else (6, 5)
                put(idx, x, y, fur_tone(x, y, z, sx, sy, bias=(x - 20) * 0.04))
    for y, (x0, x1) in TAIL.items():
        for x in range(x0, x1 + 1):
            put(idx, x, y, fur_tone(x, y, "G", 6, 5, bias=0.3))
    # tail/haunch separation line, toe splits
    for y in range(57, 64):
        put(idx, 47, y, "outline")
    for y in range(58, 64):
        put(idx, 34, y, "outline")
    for px in (17, 27):
        for y in (62, 63):
            put(idx, px + 1, y, "fur_grey_dark"); put(idx, px + 4, y, "fur_grey_dark")

def edit_cheek(idx):
    """right cheek: the reference left dark specks and see-through holes; make it one soft fur mass"""
    for y in range(41, 49):
        for x in range(33, 41):
            if x <= 34:
                c = "cream" if (x + y) % 2 else "white_warm"
            else:
                c = "fur_grey_light" if (x * 2 + y) % 4 == 0 else "fur_grey"
            if y >= 47:
                c = "fur_grey_light" if (x + y) % 3 == 0 else "fur_grey"
            put(idx, x, y, c)
    for y in range(41, 48):
        put(idx, 41, y, "outline")
    for y in range(44, 54):                       # close see-through gaps between cheek, haunch and wing root
        for x in range(36, 43):
            if idx[y, x] < 0:
                put(idx, x, y, "fur_grey_dark" if x >= 41 else "fur_grey")
    for dx, dy, c in ((36, 43, "fur_grey_dark"), (37, 44, "fur_grey_dark"), (38, 46, "fur_grey_dark"), (35, 42, "fur_cream_shade")):
        put(idx, dx, dy, c)

def build():
    idx = R.build("A", True)
    edit_eyes(idx)
    edit_muzzle(idx)
    edit_ears(idx)
    edit_wings(idx)
    edit_lower(idx)
    edit_cheek(idx)
    put(idx, 49, 43, "ember_orange")
    return R.outline_pass(idx)

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    im = to_image(build())
    assert im.size == (64, 64) and set(np.unique(np.array(im)[..., 3])) <= {0, 255}
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    print("wrote", out)
