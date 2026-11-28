"""Grassland v1 previews: grass_v1_scene_3x.png (summer 400x240 with a forest-edge corner),
grass_v1_sheet_4x.png (tileset + sprites), grass_v1_seasons.png (2x2), plus the corner check
(scene layers + a 30-map sweep per blob set)."""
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
import preview_forest_v3 as f3  # noqa: E402
import shadows as shd  # noqa: E402
from palette import IDX as I, RGB  # noqa: E402

T = 16
OUT = Path("/workspace/preview")
GJ = json.loads((ROOT / "assets/tilesets/grassland_biome.json").read_text())
GS = json.loads((ROOT / "assets/sprites/grassland_sprites.json").read_text())
FJ = json.loads((ROOT / "assets/tilesets/forest_biome.json").read_text())
FS = json.loads((ROOT / "assets/sprites/forest_sprites.json").read_text())
INK, PAPER = (43, 29, 36), f3.PAPER
SEASONS = ("spring", "summer", "fall", "winter")


class S:
    def __init__(self, s):
        self.s = s
        L = lambda p: Image.open(ROOT / p).convert("RGBA")
        self.sheet = L(f"assets/tilesets/grassland_biome_{s}.png")
        self.fsheet = L(f"assets/tilesets/forest_biome_{s}.png")
        self.trees = L(f"assets/sprites/grassland_trees_{s}.png")
        self.props = L(f"assets/sprites/grassland_props_{s}.png")
        self.ftrees = L(f"assets/sprites/forest_trees_{s}.png")
        self.shadows = L("assets/sprites/forest_shadows.png")

    def tile(self, cr, forest=False):
        c, r = cr
        return (self.fsheet if forest else self.sheet).crop((c * T, r * T, c * T + T, r * T + T))

    def _crop(self, im, rect):
        x, y, w, h = rect
        a = im.crop((x, y, x + w, y + h)); bb = a.getbbox()
        return None if bb is None else a.crop((bb[0], bb[1], bb[2], h))

    def spr(self, name):
        if name == "tree_apple":
            return self._crop(self.trees, GS["grassland_trees_{season}.png"][name])
        if name.startswith("forest:"):
            return self._crop(self.ftrees, FS["forest_trees_{season}.png"][name[7:]])
        if name.startswith("shadow"):
            return self._crop(self.shadows, FS["forest_shadows.png"][name])
        return self._crop(self.props, GS["grassland_props_{season}.png"][name])


def mask_at(g, x, y):
    return f3.mask_at(g, x, y)


def macro_plan(g, key="macro"):
    H, W = g.shape
    used, plan = set(), {}
    for y in range(H - 1):
        for x in range(W - 1):
            for corner, cells in bt.MACRO_CELLS.items():
                blk = [(x + cx, y + cy) for cx, cy in [(0, 0), (1, 0), (0, 1), (1, 1)]]
                if any(b in used for b in blk):
                    continue
                ok = all(g[y + cy, x + cx] and mask_at(g, x + cx, y + cy) == m for (cx, cy), m in cells.items())
                diag = [c for c in [(0, 0), (1, 0), (0, 1), (1, 1)] if c not in cells][0]
                ok = ok and g[y + diag[1], x + diag[0]] and mask_at(g, x + diag[0], y + diag[1]) == 255
                if ok:
                    for (cx, cy) in cells:
                        plan[(x + cx, y + cy)] = GJ[key][corner][f"{cx},{cy}"]["tile"]
                    used |= set(blk)
    return plan


def opening(g):
    """keep only cells that sit in a full 2x2 block (no 1-cell arms or stalks)."""
    H, W = g.shape
    keep = np.zeros_like(g)
    for y in range(H - 1):
        for x in range(W - 1):
            if g[y:y + 2, x:x + 2].all():
                keep[y:y + 2, x:x + 2] = True
    return g & keep


def layout(W=25, H=15):
    road = np.zeros((H, W), bool)
    for x in range(W):  # wide wagon road, gently curving, 2 tiles
        c = 9.6 + 1.3 * math.sin(x / 4.0 + 0.4)
        for y in range(H):
            if abs(y + 0.5 - c) <= 1.15:
                road[y, x] = True
    for y in range(H):  # side track up to the north edge
        if y < 9:
            c = 17.5 + 1.0 * math.sin(y / 2.5)
            for x in range(W):
                if abs(x + 0.5 - c) <= 0.75:
                    road[y, x] = True
    forest = np.zeros((H, W), bool)  # forest corner (top-left), 2-cell steps so the blend flows
    forest[0:3, 0:6] = True; forest[0:5, 0:4] = True; forest[0:7, 0:2] = True
    fring = forest.copy()
    for y in range(H):
        for x in range(W):
            if forest[max(0, y - 1):y + 2, max(0, x - 1):x + 2].any():
                fring[y, x] = True
    pond = np.zeros((H, W), bool)  # 5x4 pond: macro corners make it round
    if W >= 25 and H >= 6:
        pond[1:5, 19:24] = True
    tall = np.zeros((H, W), bool)
    for (cx, cy, rx, ry) in ((9.5, 3.0, 2.4, 1.7), (5.0, 13.4, 3.0, 1.6), (21.5, 13.6, 2.8, 1.6)):
        for y in range(H):
            for x in range(W):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    tall[y, x] = True
    tall = opening(tall)
    meadow = ~road & ~forest
    trees = [("forest:tree_pine", 1, 1), ("forest:tree_round", 3, 2), ("forest:tree_pine", 0, 4),
             ("tree_apple", 13, 6)]
    props = [("wildflowers_mixed", 120, 120), ("wildflowers_pink", 250, 70), ("wildflowers_gold", 70, 100),
             ("wildflowers_mixed", 300, 230), ("wildflowers_pink", 160, 236), ("boulder", 250, 125),
             ("stones", 370, 108), ("shrub", 105, 60), ("shrub", 380, 200), ("tall_grass", 150, 70),
             ("tall_grass_seed", 230, 200), ("tall_grass", 290, 120), ("boulder", 30, 236),
             ("wildflowers_gold", 262, 30), ("tall_grass_seed", 48, 70), ("stones", 60, 118)]
    props = [p for p in props if p[1] < W * T and p[2] <= H * T]
    trees = [t for t in trees if t[1] < W and t[2] < H]
    return dict(road=road, forest=forest, fring=fring, pond=pond, tall=tall, meadow=meadow,
                trees=trees, props=props)


def ground(Sx, L, rnd, layers=None):
    road, fring, meadow, tall, pond = L["road"], L["fring"], L["meadow"], L["tall"], L["pond"]
    H, W = road.shape
    lay = {k: Image.new("RGBA", (W * T, H * T)) for k in ("meadow", "edge", "tall", "pond")}
    im = Image.new("RGBA", (W * T, H * T))
    d = GJ["dirt"]
    for y in range(H):
        for x in range(W):
            im.paste(Sx.tile(d["tiles"][y % d["period"][1]][x % d["period"][0]]), (x * T, y * T))
            if fring[y, x]:
                im.paste(Sx.tile(FJ["full"][rnd.choice(["grass_a"] * 3 + ["grass_b", "grass_c"])], forest=True), (x * T, y * T))
    plan = {k: v for k, v in macro_plan(meadow).items() if not fring[k[1], k[0]]}
    full = GJ["full"]
    for y in range(H):
        for x in range(W):
            if not meadow[y, x]:
                continue
            if fring[y, x]:
                cr = GJ["edge_blob"][str(mask_at(meadow, x, y))]
                lay["edge"].paste(Sx.tile(cr), (x * T, y * T))
                continue
            m = mask_at(meadow | L["forest"], x, y)
            if (x, y) in plan:
                cr = plan[(x, y)]
            elif m == 255:
                cr = full[rnd.choice(["meadow_a"] * 3 + ["meadow_b", "meadow_c", "meadow_d"])]
            else:
                cr = GJ["meadow_blob"][rnd.choice("ABCD")][str(m)]
            lay["meadow"].paste(Sx.tile(cr), (x * T, y * T))
    pplan = macro_plan(pond, "pond_macro")
    for name, g in (("tall", tall), ("pond", pond)):
        for y in range(H):
            for x in range(W):
                if g[y, x]:
                    m = mask_at(g, x, y)
                    if name == "pond" and (x, y) in pplan:
                        cr = pplan[(x, y)]
                    elif m == 255:
                        cr = full[rnd.choice(["tall_a", "tall_a", "tall_b"] if name == "tall" else ["water_a", "water_b"])]
                    else:
                        cr = GJ[f"{name}_blob"][str(m)]
                    lay[name].paste(Sx.tile(cr), (x * T, y * T))
    for k in ("edge", "meadow", "tall", "pond"):
        im.alpha_composite(lay[k])
    return im, lay, plan


def compose(Sx, W=25, H=15, chars=True):
    L = layout(W, H)
    img, lay, plan = ground(Sx, L, random.Random(4))
    items = []
    for n, tx, ty in L["trees"]:
        cx, by = tx * T + 8, ty * T + 14
        kind = "pine" if "pine" in n else "round"
        shd.apply_shadow(img, Sx.spr(f"shadow_tree_{kind}"), cx, by)
        items.append((by, Sx.spr(n), cx))
    for n, cx, by in L["props"]:
        sp = Sx.spr(n)
        if sp is not None:
            items.append((by, sp, cx))
    if chars:
        farmer = Image.open(ROOT / "assets/sprites/player_base.png").convert("RGBA").crop((0, 0, 16, 32))
        ck = Image.open(ROOT / "assets/sprites/cinderkin_overworld.png").convert("RGBA").crop((0, 0, 32, 32))
        ck = ck.crop((0, 0, 32, ck.getbbox()[3]))
        fy = 170
        for cx in (118, 142):
            shd.apply_shadow(img, Sx.spr("shadow_small"), cx, fy)
        items += [(fy, farmer, 118), (fy + 1, ck, 142)]
    for by, im, cx in sorted(items, key=lambda t: t[0]):
        if im is not None:
            img.paste(im, (int(cx - im.width / 2), int(by - im.height)), im)
    return img, lay, plan


# ---------------------------------------------------------------- corner check
LIP = {RGB[I["earth_dark"]], RGB[I["meadow_dark"]], RGB[I["brown"]]}


def alpha_mask(layer, drop=()):
    a = np.asarray(layer)
    m = a[..., 3] > 0
    for c in drop:
        m &= ~((a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2]))
    return m


def color_mask(layer, names):
    a = np.asarray(layer)
    m = np.zeros(a.shape[:2], bool)
    for n in names:
        c = RGB[I[n]]
        m |= (a[..., 3] > 0) & (a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2])
    return m


def check_layers(lay):
    """returns {name: hits}. Meadow/edge: overlay incl. fringe minus the dirt lip.
    Tall: overlay incl. fringe minus its meadow-dark lip. Pond: shore silhouette + water body."""
    out = {}
    lips = [RGB[I["earth_dark"]], RGB[I["brown"]]]  # dirt lip under the edge is shadow, not terrain
    out["meadow"] = len(f3.square_corners(alpha_mask(lay["meadow"], lips) | alpha_mask(lay["edge"])))
    a = np.asarray(lay["tall"]).copy()
    out["tall"] = len(f3.square_corners(alpha_mask(lay["tall"], [RGB[I["meadow_dark"]]]) & ~_lip_only(a)))
    out["pond_shore"] = len(f3.square_corners(alpha_mask(lay["pond"])))
    out["pond_water"] = len(f3.square_corners(color_mask(lay["pond"], ["water", "water_deep", "water_light", "white_warm"])))
    return out


def _lip_only(a):
    return np.zeros(a.shape[:2], bool)


def sweep(Sx, n=30):
    tot = {}
    for seed in range(n):
        g, rnd = f3.random_map(seed, 18, 11)
        L = dict(road=~g, forest=np.zeros_like(g), fring=np.zeros_like(g), meadow=g,
                 tall=np.zeros_like(g), pond=np.zeros_like(g))
        # tall + pond: same random shapes, drawn over full meadow
        g2, _ = f3.random_map(seed + 100, 18, 11)
        L2 = dict(road=np.zeros_like(g), forest=np.zeros_like(g), fring=np.zeros_like(g), meadow=np.ones_like(g),
                  tall=g2, pond=np.zeros_like(g))
        L3 = dict(L2, tall=np.zeros_like(g), pond=g2)
        # edge set: meadow over forest grass everywhere
        L4 = dict(road=np.zeros_like(g), forest=~g, fring=np.ones_like(g), meadow=g,
                  tall=np.zeros_like(g), pond=np.zeros_like(g))
        for LL in (L, L2, L3, L4):
            _, lay, _ = ground(Sx, LL, rnd)
            for k, v in check_layers(lay).items():
                tot[k] = tot.get(k, 0) + v
    return tot


def label(im, text, scale):
    big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    out = Image.new("RGBA", (big.width, big.height + 22), PAPER)
    out.paste(big, (0, 0)); ImageDraw.Draw(out).text((6, big.height + 5), text, fill=INK)
    return out


def sheet_preview(Sx):
    ts = Sx.sheet
    bg = Image.new("RGBA", ts.size, (60, 44, 38, 255)); bg.alpha_composite(ts)
    sp = Image.new("RGBA", (64 + 8 + Sx.props.width, 80), (60, 44, 38, 255))
    sp.alpha_composite(Sx.trees, (0, 0)); sp.alpha_composite(Sx.props, (72, 0))
    a, b = label(bg, "grassland_biome_summer.png @4x", 4), label(sp, "trees + props (summer) @4x", 4)
    out = Image.new("RGBA", (a.width + b.width + 36, max(a.height, b.height + 300) + 24), PAPER)
    out.paste(a, (12, 12)); out.paste(b, (a.width + 24, 12))
    d = ImageDraw.Draw(out)
    notes = ["rows 0-15  meadow over dirt (A-D)", "rows 16-19 tall grass over meadow",
             "rows 20-23 meadow over forest grass (blend)", "rows 24-27 pond (shore + water)",
             "row 28 full tiles, row 29 macro corners", "rows 30-31 road atlas (same field as forest)", "row 32 pond macro corners"]
    for k, t in enumerate(notes):
        d.text((a.width + 24, b.height + 30 + k * 16), t, fill=INK)
    return out


def main():
    summer = S("summer")
    img, lay, plan = compose(summer)
    img.save(OUT / "grass_v1_scene_1x.png")
    img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(OUT / "grass_v1_scene_3x.png")
    print("scene corner check:", check_layers(lay), "macros:", len(plan) // 3)
    sheet_preview(summer).save(OUT / "grass_v1_sheet_4x.png")
    tiles = []
    for s in SEASONS:
        im, lay_s, _ = compose(S(s))
        print(s, "corner check:", check_layers(lay_s))
        tiles.append((s, im.resize((im.width * 2, im.height * 2), Image.NEAREST)))
    w, h = tiles[0][1].size
    out = Image.new("RGBA", (2 * w + 24, 2 * h + 56), PAPER); d = ImageDraw.Draw(out)
    for k, (s, im) in enumerate(tiles):
        x, y = 8 + (k % 2) * (w + 8), 8 + (k // 2) * (h + 20)
        out.paste(im, (x, y)); d.text((x + 2, y + h + 3), s.upper(), fill=INK)
    out.save(OUT / "grass_v1_seasons.png")
    if "--sweep" in sys.argv:
        print("sweep (30 maps x 4 sets, summer):", sweep(summer))
        print("sweep winter (30):", sweep(S("winter")))


if __name__ == "__main__":
    main()
