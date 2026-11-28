"""Forest v3 previews from the built season sheets:
forest_v3_scene_3x.png (summer 400x240), forest_v3_grass_8x.png (blade closeup + edges),
forest_v3_seasons.png (same small scene x4 seasons), forest_v3_corner_test.png (+ detector sweep)."""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import blob_autotile as bt  # noqa: E402

T = 16
OUT = Path("/workspace/preview")
IDXJ = json.loads((ROOT / "assets/tilesets/forest_biome.json").read_text())
SPJ = json.loads((ROOT / "assets/sprites/forest_sprites.json").read_text())
PAPER = (232, 222, 200, 255)


class Season:
    def __init__(self, s):
        self.s = s
        self.sheet = Image.open(ROOT / f"assets/tilesets/forest_biome_{s}.png").convert("RGBA")
        self.trees = Image.open(ROOT / f"assets/sprites/forest_trees_{s}.png").convert("RGBA")
        self.props = Image.open(ROOT / f"assets/sprites/forest_props_{s}.png").convert("RGBA")
        self.shadows = Image.open(ROOT / "assets/sprites/forest_shadows.png").convert("RGBA")

    def tile(self, cr):
        c, r = cr
        return self.sheet.crop((c * T, r * T, c * T + T, r * T + T))

    def spr(self, kind, name):
        key = {"trees": "forest_trees_{season}.png", "props": "forest_props_{season}.png",
               "shadows": "forest_shadows.png"}[kind]
        x, y, w, h = SPJ[key][name]
        im = getattr(self, kind).crop((x, y, x + w, y + h)); bb = im.getbbox()
        return im.crop((bb[0], bb[1], bb[2], h))


def square_corners(b):
    """count exact 90 degree corners with both arms >= 3 px in a boolean image (both polarities)."""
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


def mask_at(grid, x, y):
    H, W = grid.shape
    g = lambda i, j: grid[min(max(j, 0), H - 1), min(max(i, 0), W - 1)]
    m = 0
    for bit, dx, dy in ((1, 0, -1), (2, 1, -1), (4, 1, 0), (8, 1, 1), (16, 0, 1), (32, -1, 1), (64, -1, 0), (128, -1, -1)):
        if g(x + dx, y + dy): m |= bit
    return bt.reduce_mask(m)


def macro_plan(grass):
    """cells -> macro tile coords where a big-radius corner pattern fits (non-overlapping)."""
    H, W = grass.shape
    used, plan = set(), {}
    for y in range(H - 1):
        for x in range(W - 1):
            for corner, cells in bt.MACRO_CELLS.items():
                blk = [(x + cx, y + cy) for cx, cy in [(0, 0), (1, 0), (0, 1), (1, 1)]]
                if any(b in used for b in blk):
                    continue
                ok = all(grass[y + cy, x + cx] and mask_at(grass, x + cx, y + cy) == m for (cx, cy), m in cells.items())
                diag = [c for c in [(0, 0), (1, 0), (0, 1), (1, 1)] if c not in cells][0]
                ok = ok and grass[y + diag[1], x + diag[0]] and mask_at(grass, x + diag[0], y + diag[1]) == 255
                if ok:
                    for (cx, cy) in cells:
                        plan[(x + cx, y + cy)] = IDXJ["macro"][corner][f"{cx},{cy}"]["tile"]
                    used |= set(blk)
    return plan


def ground(S, grass, shade, rnd, macros=True):
    H, W = grass.shape
    im = Image.new("RGBA", (W * T, H * T))
    full = IDXJ["full"]
    dinfo = IDXJ["dirt"]
    dperiod = dinfo["period"]  # [nx, ny]
    dtiles = dinfo["tiles"]    # [y][x] -> [col, row]
    for y in range(H):
        for x in range(W):
            im.paste(S.tile(dtiles[y % dperiod[1]][x % dperiod[0]]), (x * T, y * T))
    plan = macro_plan(grass) if macros else {}
    for y in range(H):
        for x in range(W):
            if not grass[y, x]:
                continue
            m = mask_at(grass, x, y)
            if (x, y) in plan:
                cr = plan[(x, y)]
            elif m == 255:
                cr = full[rnd.choice(["grass_a"] * 3 + ["grass_b", "grass_c", "grass_d"])]
            else:
                cr = IDXJ["grass_blob"][rnd.choice("ABCD")][str(m)]
            im.alpha_composite(S.tile(cr), (x * T, y * T))
    if shade is not None:
        for y in range(H):
            for x in range(W):
                if shade[y, x]:
                    m = mask_at(shade, x, y)
                    cr = full[rnd.choice(["shade_a", "shade_b"])] if m == 255 else IDXJ["shade_blob"][str(m)]
                    im.alpha_composite(S.tile(cr), (x * T, y * T))
    return im, plan


def shadow_on(base, sh, cx, by, alpha=0.45):
    a = np.asarray(sh).copy(); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
    base.alpha_composite(Image.fromarray(a), (int(cx - sh.width / 2), int(by - sh.height / 2)))


def layout(W=25, H=15, seed=4):
    rnd = random.Random(seed)
    grass = np.ones((H, W), bool)
    for x in range(W):
        for yy in range(H):
            if abs(yy - (6.2 + 2.2 * math.sin(x / 3.4 + 0.6))) <= 1.0: grass[yy, x] = False
    for yy in range(6, H):
        for x in range(W):
            if abs(x - (15.5 + 1.8 * math.sin(yy / 2.6 + 1.0))) <= 0.95: grass[yy, x] = False
    for (cx, cy, rx, ry) in ((5.0, 11.3, 2.6, 1.9), (20.5, 2.5, 2.4, 1.6)):
        for j in range(H):
            for i in range(W):
                if ((i - cx) / rx) ** 2 + ((j - cy) / ry) ** 2 <= 1: grass[j, i] = False
    if H > 11: grass[11, 5] = True
    if W >= 25 and H >= 15:  # a dirt clearing with a 4x4 grass island -> shows the 4 macro corners
        grass[9:15, 18:25] = False
        grass[10:14, 19:23] = True
    trees = [(2, 2, "round"), (9, 2, "pine"), (12, 3, "round"), (22, 8, "pine"), (19, 12, "round"),
             (10, 11, "pine"), (1, 8, "pine"), (24, 13, "round"), (16, 1, "pine")]
    trees = [t for t in trees if t[0] < W and t[1] < H + 2]
    shade = np.zeros((H, W), bool)
    for tx, ty, kind in trees:
        if kind == "round":
            for j in range(ty - 1, ty + 2):
                for i in range(tx - 1, tx + 2):
                    if 0 <= j < H and 0 <= i < W and grass[j, i] and abs(i - tx) + abs(j - ty) < 3:
                        shade[j, i] = True
    props = [("bush_berry", 70, 60), ("bush_flower", 300, 40), ("bush", 230, 200), ("rock_large", 120, 150),
             ("rock_small", 330, 150), ("stump", 50, 200), ("log", 100, 190), ("mushrooms", 205, 70),
             ("fern", 270, 120), ("flowers_pink", 160, 40), ("flowers_blue", 365, 100),
             ("tall_grass", 30, 130), ("tall_grass_seed", 345, 215), ("flowers_pink", 290, 160),
             ("fern", 385, 60), ("tall_grass", 180, 225), ("mushrooms", 340, 205), ("tall_grass", 140, 100),
             ("tall_grass_seed", 250, 90), ("tall_grass", 60, 236)]
    props = [p for p in props if p[1] < W * T and p[2] <= H * T]
    return grass, shade, trees, props, rnd


def compose(S, W=25, H=15, seed=4, chars=True):
    grass, shade, trees, props, rnd = layout(W, H, seed)
    img, plan = ground(S, grass, shade, rnd)
    items = []
    for tx, ty, kind in trees:
        cx, by = tx * T + 8, ty * T + 14
        shadow_on(img, S.spr("shadows", f"shadow_tree_{kind}"), cx, by)
        items.append((by, S.spr("trees", f"tree_{kind}"), cx))
    for n, cx, by in props:
        sname = {"bush_berry": "shadow_bush", "bush_flower": "shadow_bush", "bush": "shadow_bush",
                 "rock_large": "shadow_rock", "log": "shadow_log", "stump": "shadow_rock"}.get(n, "shadow_small")
        shadow_on(img, S.spr("shadows", sname), cx, by - 1)
        items.append((by, S.spr("props", n), cx))
    if chars:
        farmer = Image.open(ROOT / "assets/sprites/player_base.png").convert("RGBA").crop((0, 0, 16, 32))
        ck = Image.open(ROOT / "assets/sprites/cinderkin_overworld.png").convert("RGBA").crop((0, 0, 32, 32))
        ck = ck.crop((0, 0, 32, ck.getbbox()[3]))
        for cx in (186, 210):
            shadow_on(img, S.spr("shadows", "shadow_small"), cx, 118)
        items += [(118, farmer, 186), (119, ck, 210)]
    for by, im, cx in sorted(items, key=lambda t: t[0]):
        img.paste(im, (int(cx - im.width / 2), int(by - im.height)), im)
    return img, plan


def random_map(seed, W, H, p=0.55, smooth=1):
    rnd = random.Random(seed)
    g = np.array([[rnd.random() < p for _ in range(W)] for _ in range(H)])
    for _ in range(smooth):
        g2 = g.copy()
        for y in range(H):
            for x in range(W):
                g2[y, x] = g[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2].sum() >= 5
        g = g2
    g[0, :] = g[-1, :] = g[:, 0] = g[:, -1] = False
    return g, rnd


def greenmask(img):
    """terrain as the eye sees it: every green pixel, blade fringe included (no smoothing)."""
    a = np.asarray(img).astype(int)
    return a[..., 1] > a[..., 0] + 10


def main():
    summer = Season("summer")
    img, plan = compose(summer)
    img.save(OUT / "forest_v3_scene_1x.png")
    img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(OUT / "forest_v3_scene_3x.png")
    print("scene macro corners placed:", len(plan) // 3)
    # seasons: same small scene
    tiles = []
    for s in ("spring", "summer", "fall", "winter"):
        im, _ = compose(Season(s), W=16, H=10, seed=4)
        tiles.append((s, im.resize((im.width * 2, im.height * 2), Image.NEAREST)))
    w, h = tiles[0][1].size
    out = Image.new("RGBA", (2 * w + 24, 2 * h + 56), PAPER); d = ImageDraw.Draw(out)
    for k, (s, im) in enumerate(tiles):
        x, y = 8 + (k % 2) * (w + 8), 8 + (k // 2) * (h + 20)
        out.paste(im, (x, y)); d.text((x + 2, y + h + 3), s.upper() + (" (built)" if s == "summer" else " (palette remap + extras, proof)"), fill=(43, 29, 36))
    out.save(OUT / "forest_v3_seasons.png")
    # grass closeup: a patch with interior blades, edges, a macro corner and tall grass
    g = np.zeros((6, 8), bool); g[1:5, 1:7] = True; g[1, 6] = False; g[4, 1] = False; g[2:4, 3] = True
    rnd = random.Random(2)
    im, _ = ground(summer, g, None, rnd)
    for n, x in (("tall_grass", 40), ("tall_grass_seed", 72), ("tall_grass", 100)):
        p = summer.spr("props", n); im.paste(p, (x, 58 - p.height), p)
    S = 8
    big = im.resize((im.width * S, im.height * S), Image.NEAREST)
    out = Image.new("RGBA", (big.width, big.height + 26), PAPER); out.paste(big, (0, 0))
    ImageDraw.Draw(out).text((8, big.height + 8), "8x: blade-cluster grass (4 seamless variants), blade fringe over dirt, macro big corners, bladed tall-grass props", fill=(43, 29, 36))
    out.save(OUT / "forest_v3_grass_8x.png")
    # corner test + sweep
    g, rnd = random_map(9, 18, 11)
    im, plan = ground(summer, g, None, rnd)
    hits = square_corners(greenmask(im))
    S = 4
    big = im.resize((im.width * S, im.height * S), Image.NEAREST); d = ImageDraw.Draw(big)
    for x in range(0, big.width, T * S): d.line([(x, 0), (x, big.height)], fill=(255, 255, 255, 40))
    for y in range(0, big.height, T * S): d.line([(0, y), (big.width, y)], fill=(255, 255, 255, 40))
    for x, y, k in hits:
        d.rectangle([x * S - 6, y * S - 6, x * S + 6, y * S + 6], outline=(255, 0, 0, 255), width=2)
    total, seen, nmac = 0, set(), 0
    for s in range(30):
        gg, rr = random_map(100 + s, 20, 14, p=0.5 + 0.02 * (s % 5), smooth=s % 2)
        seen |= {mask_at(gg, x, y) for y in range(gg.shape[0]) for x in range(gg.shape[1]) if gg[y, x]}
        ii, pl = ground(summer, gg, None, rr); nmac += len(pl) // 3
        total += len(square_corners(greenmask(ii)))
    out = Image.new("RGBA", (big.width, big.height + 30), PAPER); out.paste(big, (0, 0))
    ImageDraw.Draw(out).text((8, big.height + 8), f"shown map: {len(hits)} square corners | sweep of 30 random maps (all 4 edge variants random, "
                             f"{nmac} macro corners, {len(seen)}/47 masks): {total} square corners", fill=(43, 29, 36))
    out.save(OUT / "forest_v3_corner_test.png")
    print("corner test: shown", len(hits), "sweep", total, "masks", len(seen), "macros", nmac)


if __name__ == "__main__":
    main()
