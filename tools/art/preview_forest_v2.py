"""Forest v2 previews: composed scene (400x240, 1x + 3x), sheet overview 4x, corner test with an
automatic square-corner (90 degree) detector. Uses build_forest_v2_tiles/_sprites outputs."""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import blob_autotile as bt  # noqa: E402
from build_forest_v2_tiles import build, to_rgba  # noqa: E402

T = 16
OUT = Path("/workspace/preview")
sheet, index, tiles, full = build()
FULL = {n: to_rgba(t) for n, t in full.items()}
GT = {m: to_rgba(t) for m, t in tiles["grass"].items()}
GB = {m: to_rgba(t) for m, t in tiles["grass_b"].items()}
ST = {m: to_rgba(t) for m, t in tiles["shade"].items()}
SP = Image.open(ROOT / "assets/sprites/forest_props.png").convert("RGBA")
TR = Image.open(ROOT / "assets/sprites/forest_trees.png").convert("RGBA")
SH = Image.open(ROOT / "assets/sprites/forest_shadows.png").convert("RGBA")
import json  # noqa: E402
IDXJ = json.loads((ROOT / "assets/sprites/forest_sprites.json").read_text())


def spr(sheetname, name):
    x, y, w, h = IDXJ[sheetname][name]
    src = {"forest_props.png": SP, "forest_trees.png": TR, "forest_shadows.png": SH}[sheetname]
    im = src.crop((x, y, x + w, y + h)); bb = im.getbbox()
    return im.crop((bb[0], bb[1], bb[2], h)) if bb else im  # keep bottom anchor


def mask_at(grid, x, y):
    H, W = grid.shape
    g = lambda i, j: grid[min(max(j, 0), H - 1), min(max(i, 0), W - 1)]
    m = 0
    for bit, dx, dy in ((1, 0, -1), (2, 1, -1), (4, 1, 0), (8, 1, 1), (16, 0, 1), (32, -1, 1), (64, -1, 0), (128, -1, -1)):
        if g(x + dx, y + dy): m |= bit
    return bt.reduce_mask(m)


def ground(grass, shade, rnd):
    H, W = grass.shape
    im = Image.new("RGBA", (W * T, H * T))
    for y in range(H):
        for x in range(W):
            im.paste(FULL[rnd.choice(["dirt_a"] * 5 + ["dirt_b", "dirt_c"])], (x * T, y * T))
    for y in range(H):
        for x in range(W):
            if grass[y, x]:
                m = mask_at(grass, x, y)
                t = FULL[rnd.choice(["grass_a"] * 5 + ["grass_b", "grass_c"])] if m == 255 else \
                    (GT if rnd.random() < 0.5 else GB)[m]
                im.alpha_composite(t, (x * T, y * T))
    if shade is not None:
        for y in range(H):
            for x in range(W):
                if shade[y, x]:
                    m = mask_at(shade, x, y)
                    t = FULL[rnd.choice(["shade_a", "shade_b"])] if m == 255 else ST[m]
                    im.alpha_composite(t, (x * T, y * T))
    return im


def shadow_on(base, sh, cx, by, alpha=0.45):
    a = np.asarray(sh).copy(); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
    base.alpha_composite(Image.fromarray(a), (int(cx - sh.width / 2), int(by - sh.height / 2)))


def scene():
    rnd = random.Random(4)
    W, H = 25, 15
    grass = np.ones((H, W), bool)
    # winding paths from smooth curves (cells within ~1 cell of the curve) + an oval clearing
    import math
    for x in range(W):
        for yy in range(H):
            cy = 6.2 + 2.2 * math.sin(x / 3.4 + 0.6)          # main east-west path
            if abs(yy - cy) <= 1.0: grass[yy, x] = False
    for yy in range(H):
        for x in range(W):
            cx = 15.5 + 1.8 * math.sin(yy / 2.6 + 1.0)        # branch south
            if yy >= 6 and abs(x - cx) <= 0.95: grass[yy, x] = False
    for (cx, cy, rx, ry) in ((5.0, 11.3, 2.6, 1.9), (20.5, 2.5, 2.2, 1.5)):
        for j in range(H):
            for i in range(W):
                if ((i - cx) / rx) ** 2 + ((j - cy) / ry) ** 2 <= 1: grass[j, i] = False
    grass[11, 5] = True  # a little grass island in the clearing
    print("scene grass rows:"); [print("".join("#" if v else "." for v in r)) for r in grass]
    trees = [(2, 2, "round"), (9, 2, "pine"), (12, 3, "round"), (22, 8, "pine"), (19, 12, "round"),
             (10, 11, "pine"), (1, 8, "pine"), (24, 13, "round"), (16, 1, "pine")]
    shade = np.zeros((H, W), bool)
    for tx, ty, kind in trees:
        if kind == "round":
            for j in range(ty - 1, ty + 2):
                for i in range(tx - 1, tx + 2):
                    if 0 <= j < H and 0 <= i < W and grass[j, i] and abs(i - tx) + abs(j - ty) < 3:
                        shade[j, i] = True
    img = ground(grass, shade, rnd)
    items = []
    for tx, ty, kind in trees:
        cx, by = tx * T + 8, ty * T + 14
        sh = spr("forest_shadows.png", f"shadow_tree_{kind}")
        shadow_on(img, sh, cx, by)
        items.append((by, spr("forest_trees.png", f"tree_{kind}"), cx))
    props = [("bush_berry", 70, 60), ("bush_flower", 300, 40), ("bush", 230, 200), ("rock_large", 120, 150),
             ("rock_small", 330, 150), ("stump", 50, 200), ("log", 100, 190), ("mushrooms", 205, 70),
             ("fern", 270, 120), ("flowers_pink", 160, 40), ("flowers_blue", 365, 100),
             ("tall_grass", 30, 130), ("tall_grass_seed", 345, 215), ("flowers_pink", 290, 160),
             ("fern", 385, 60), ("tall_grass", 180, 225), ("mushrooms", 340, 205)]
    for n, cx, by in props:
        im = spr("forest_props.png", n)
        sname = {"bush_berry": "shadow_bush", "bush_flower": "shadow_bush", "bush": "shadow_bush",
                 "rock_large": "shadow_rock", "log": "shadow_log", "stump": "shadow_rock"}.get(n, "shadow_small")
        shadow_on(img, spr("forest_shadows.png", sname), cx, by - 1)
        items.append((by, im, cx))
    farmer = Image.open(ROOT / "assets/sprites/player_base.png").convert("RGBA").crop((0, 0, 16, 32))
    ck = Image.open(ROOT / "assets/sprites/cinderkin_overworld.png").convert("RGBA").crop((0, 0, 32, 32))
    ck = ck.crop((0, 0, 32, ck.getbbox()[3]))
    shadow_on(img, spr("forest_shadows.png", "shadow_small"), 186, 118)
    shadow_on(img, spr("forest_shadows.png", "shadow_small"), 210, 119)
    items += [(118, farmer, 186), (119, ck, 210)]
    for by, im, cx in sorted(items, key=lambda t: t[0]):
        img.alpha_composite(im, (0, 0), (0, 0)) if False else img.paste(im, (int(cx - im.width / 2), int(by - im.height)), im)
    img.save(OUT / "forest_v2_scene_1x.png")
    img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(OUT / "forest_v2_scene_3x.png")
    return img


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


def sweep(n=30):
    """detector over many random maps (raw noise + smoothed) -> (hits, distinct masks covered)."""
    total, seen = 0, set()
    for s in range(n):
        g, rnd = random_map(100 + s, 20, 14, p=0.5 + 0.02 * (s % 5), smooth=s % 2)
        seen |= {mask_at(g, x, y) for y in range(g.shape[0]) for x in range(g.shape[1]) if g[y, x]}
        a = np.asarray(ground(g, None, rnd)).astype(int)
        total += len(square_corners(a[..., 1] > a[..., 0] + 10))
    return total, len(seen)


def corner_test():
    rnd = random.Random(9)
    W, H = 18, 11
    g = np.array([[rnd.random() < 0.55 for _ in range(W)] for _ in range(H)])
    for _ in range(1):  # one smoothing pass keeps lots of odd corner configs
        g2 = g.copy()
        for y in range(H):
            for x in range(W):
                n = g[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2].sum()
                g2[y, x] = n >= 5
        g = g2
    g[0, :] = g[-1, :] = g[:, 0] = g[:, -1] = False
    img = ground(g, None, rnd)
    # detector input: green-family pixels of the composed image (= grass incl. rim/tufts)
    a = np.asarray(img).astype(int)
    gm = (a[..., 1] > a[..., 0] + 10)
    hits = square_corners(gm)
    S = 4
    big = img.resize((img.width * S, img.height * S), Image.NEAREST)
    d = ImageDraw.Draw(big)
    for x in range(0, img.width * S, T * S): d.line([(x, 0), (x, big.height)], fill=(255, 255, 255, 40))
    for y in range(0, img.height * S, T * S): d.line([(0, y), (big.width, y)], fill=(255, 255, 255, 40))
    for x, y, k in hits:
        d.rectangle([x * S - 6, y * S - 6, x * S + 6, y * S + 6], outline=(255, 0, 0, 255), width=2)
    out = Image.new("RGBA", (big.width, big.height + 30), (232, 222, 200, 255)); out.paste(big, (0, 0))
    ImageDraw.Draw(out).text((8, big.height + 8),
        f"random grass/dirt map, {len(set(mask_at(g, x, y) for y in range(H) for x in range(W) if g[y, x]))} distinct blob tiles used, "
        f"square 90-degree corners found (>=3px arms): {len(hits)}  (faint lines = 16px tile grid)", fill=(43, 29, 36))
    out.save(OUT / "forest_v2_corner_test.png")
    # also check every blob tile against every arrangement implicitly via full 47 contact sheet render
    return hits


def sheet_overview():
    S = 4
    bg = Image.new("RGBA", sheet.size, (110, 70, 50, 255)); bg.alpha_composite(sheet)
    a = bg.resize((sheet.width * S, sheet.height * S), Image.NEAREST)
    pr = Image.new("RGBA", SP.size, (200, 190, 170, 255)); pr.alpha_composite(SP)
    pr = pr.resize((SP.width * S, SP.height * S), Image.NEAREST)
    tr = Image.new("RGBA", TR.size, (200, 190, 170, 255)); tr.alpha_composite(TR)
    tr = tr.resize((TR.width * S, TR.height * S), Image.NEAREST)
    sh = Image.new("RGBA", SH.size, (200, 190, 170, 255)); sh.alpha_composite(SH)
    sh = sh.resize((SH.width * S // 2, SH.height * S // 2), Image.NEAREST)
    W = max(a.width + 16 + tr.width, pr.width) + 16
    H = max(a.height, tr.height) + 16 + pr.height + 16 + sh.height + 60
    out = Image.new("RGBA", (W, H), (232, 222, 200, 255)); d = ImageDraw.Draw(out)
    out.paste(a, (8, 8)); out.paste(tr, (a.width + 24, 8))
    y = max(a.height, tr.height) + 24; out.paste(pr, (8, y)); y += pr.height + 8
    out.paste(sh, (8, y))
    d.text((8, H - 44), "forest_biome.png (16px, 4x): rows 0-3 grass blob A, 4-7 grass blob B (47 each, overlay; brown = transparent here), "
           "rows 8-11 shade blob (47), row 12 grass A/B/C, dirt A/B/C, shade A/B", fill=(43, 29, 36))
    d.text((8, H - 28), "forest_trees.png (64x80 cells), forest_props.png (32x32 cells), forest_shadows.png (2x; drawn at 45% opacity)",
           fill=(43, 29, 36))
    out.save(OUT / "forest_v2_sheet_4x.png")


if __name__ == "__main__":
    scene(); hits = corner_test(); sheet_overview()
    print("square corners (shown map):", len(hits), hits[:10])
    print("sweep 30 random maps: square corners, distinct blob masks covered =", sweep())
