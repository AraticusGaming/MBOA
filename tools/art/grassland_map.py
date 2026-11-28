"""Build a custom map from the forest + grassland templates (art preview of what the Godot
TileMap layers do). A map is a list of equal-length strings:

  F  forest ground (forest grass; put forest trees here)       .  meadow
  =  dirt road / path (packed-earth atlas, x%4, y%4)            T  tall grass (over meadow)
  ~  pond (over meadow, blob tiles)

plus `prefabs` [(name, col, row)] stamped on the pond / tall layer (area must be meadow) and
`objects` [(sprite, cx, by)] in pixels (bottom-centre). Rules (same as in Godot):
  * forest grass is painted on F and a 1-cell ring; meadow cells in that ring use the BLEND set
  * keep F >= 2 cells from '=' (the blend ring must not touch dirt)
  * keep T and ~ >= 1 cell from '=' (they sit on full meadow)
Tile choice: full 8-bit neighbour mask -> blob_plus.lookup_mask (47 + diagonal tiles), macro
corners where they fit, variants A-D by a position hash.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import blob_autotile as bt
import blob_plus as bp
import edge_check as ec
import shadows as shd
from palette import IDX as I, RGB

T = 16
ROOT = Path(__file__).resolve().parent.parent.parent
GJ = json.loads((ROOT / "assets/tilesets/grassland_biome.json").read_text())
GS = json.loads((ROOT / "assets/sprites/grassland_sprites.json").read_text())
FJ = json.loads((ROOT / "assets/tilesets/forest_biome.json").read_text())
FS = json.loads((ROOT / "assets/sprites/forest_sprites.json").read_text())
BITS = ((1, 0, -1), (2, 1, -1), (4, 1, 0), (8, 1, 1), (16, 0, 1), (32, -1, 1), (64, -1, 0), (128, -1, -1))


def _h(*v):
    h = 2166136261
    for x in v:
        h = ((h ^ (int(x) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 16; h = (h * 0x85EBCA6B) & 0xFFFFFFFF; h ^= h >> 13
    return (h & 0xFFFFFF) / 0xFFFFFF


class Season:
    def __init__(self, s):
        L = lambda p: Image.open(ROOT / p).convert("RGBA")
        self.s = s
        self.sheet = L(f"assets/tilesets/grassland_biome_{s}.png")
        self.fsheet = L(f"assets/tilesets/forest_biome_{s}.png")
        self.trees = L(f"assets/sprites/grassland_trees_{s}.png")
        self.props = L(f"assets/sprites/grassland_props_{s}.png")
        self.ftrees = L(f"assets/sprites/forest_trees_{s}.png")
        self.fprops = L(f"assets/sprites/forest_props_{s}.png")
        self.shadows = L("assets/sprites/forest_shadows.png")

    def tile(self, cr, forest=False):
        c, r = cr
        return (self.fsheet if forest else self.sheet).crop((c * T, r * T, c * T + T, r * T + T))

    @staticmethod
    def _crop(im, rect):
        x, y, w, h = rect
        a = im.crop((x, y, x + w, y + h)); bb = a.getbbox()
        return None if bb is None else a.crop((bb[0], bb[1], bb[2], h))

    def spr(self, name):
        if name == "tree_apple":
            return self._crop(self.trees, GS["grassland_trees_{season}.png"][name])
        if name.startswith("forest:"):
            n = name[7:]
            if n.startswith("tree"):
                return self._crop(self.ftrees, FS["forest_trees_{season}.png"][n])
            return self._crop(self.fprops, FS["forest_props_{season}.png"][n])
        if name.startswith("shadow"):
            return self._crop(self.shadows, FS["forest_shadows.png"][name])
        return self._crop(self.props, GS["grassland_props_{season}.png"][name])


def mask8(g, x, y):
    H, W = g.shape
    m = 0
    for bit, dx, dy in BITS:
        j, i = min(max(y + dy, 0), H - 1), min(max(x + dx, 0), W - 1)
        if g[j, i]:
            m |= bit
    return m


def macro_plan(g, macros, blocked=frozenset()):
    H, W = g.shape
    used, plan = set(blocked), {}
    for y in range(H - 1):
        for x in range(W - 1):
            for corner, cells in bt.MACRO_CELLS.items():
                blk = [(x + cx, y + cy) for cx, cy in [(0, 0), (1, 0), (0, 1), (1, 1)]]
                if any(b in used for b in blk):
                    continue
                ok = all(g[y + cy, x + cx] and bt.reduce_mask(mask8(g, x + cx, y + cy)) == m and
                         not bp.lookup_mask(mask8(g, x + cx, y + cy))[1] for (cx, cy), m in cells.items())
                diag = [c for c in [(0, 0), (1, 0), (0, 1), (1, 1)] if c not in cells][0]
                ok = ok and g[y + diag[1], x + diag[0]] and mask8(g, x + diag[0], y + diag[1]) == 255
                if ok:
                    for (cx, cy) in cells:
                        plan[(x + cx, y + cy)] = macros[corner][f"{cx},{cy}"]["tile"]
                    used |= set(blk)
    return plan


def slope_plan(g, slopes):
    """2:1 slope patterns (3 cells) on LONG 2:1 edges only (a pattern needs a neighbouring
    pattern of the same orientation: x +- R(2,1)), so small blobs stay round."""
    H, W = g.shape
    plan, used = {}, set()
    for oi, R in enumerate(bp.DIHEDRAL):
        found = {}
        for y in range(H):
            for x in range(W):
                m = bp.slope_match(g, x, y, R)
                if m is not None:
                    found[(x, y)] = m
        step = tuple(int(t) for t in R @ np.array([2, 1]))
        for (x, y), m in found.items():
            if (x + step[0], y + step[1]) not in found and (x - step[0], y - step[1]) not in found:
                continue
            if True:
                x0, y0, cells = m
                if any(c in used for c in cells) or any(not (0 <= cx < W and 0 <= cy < H) for cx, cy in cells):
                    continue
                for c, t in zip(cells, slopes[oi]["tiles"]):
                    plan[c] = t
                used |= set(cells)
    return plan


def plans(g, setname):
    sp = slope_plan(g, GJ["sets"][setname]["slope"])
    mp = macro_plan(g, GJ["sets"][setname]["macro"], frozenset(sp))  # whole blocks only
    return {**mp, **sp}


def pick(setname, g, x, y, plan, full_names):
    if (x, y) in plan:
        return plan[(x, y)]
    m = mask8(g, x, y)
    key, _ = bp.lookup_mask(m)
    if key == 255:
        return GJ["full"][full_names[int(_h(x, y, 5) * len(full_names)) % len(full_names)]]
    v = "ABCD"[int(_h(x, y, len(setname)) * 4) % 4]
    return GJ["sets"][setname]["variants"][v][str(key)]


def parse(rows):
    a = np.array([list(r) for r in rows])
    return {k: a == ch for k, ch in (("forest", "F"), ("road", "="), ("tall", "T"), ("pond", "~"))} | \
        {"meadow": np.isin(a, list(".T~"))}


def render(S, rows, prefabs=(), objects=(), chars=None):
    L = parse(rows)
    H, W = L["road"].shape
    forest = L["forest"]
    ring = forest.copy()
    for y in range(H):
        for x in range(W):
            if forest[max(0, y - 1):y + 2, max(0, x - 1):x + 2].any():
                ring[y, x] = True
    assert not (ring & L["road"]).any(), "forest must be >= 2 cells from the road"
    lay = {k: Image.new("RGBA", (W * T, H * T)) for k in ("ground", "forest", "meadow", "blend", "tall", "pond")}
    d = GJ["dirt"]
    for y in range(H):
        for x in range(W):
            lay["ground"].paste(S.tile(d["tiles"][y % d["period"][1]][x % d["period"][0]]), (x * T, y * T))
            if ring[y, x]:
                n = ["grass_a", "grass_a", "grass_a", "grass_b", "grass_c"][int(_h(x, y, 9) * 5) % 5]
                lay["forest"].paste(S.tile(FJ["full"][n], forest=True), (x * T, y * T))
    meadow = L["meadow"]
    mf = ["meadow_a"] * 3 + ["meadow_b", "meadow_c", "meadow_d"]
    plan_m = plans(meadow, "meadow")
    plan_b = plans(meadow, "blend")
    for y in range(H):
        for x in range(W):
            if not meadow[y, x]:
                continue
            if ring[y, x]:
                lay["blend"].paste(S.tile(pick("blend", meadow, x, y, plan_b, mf)), (x * T, y * T))
            else:
                lay["meadow"].paste(S.tile(pick("meadow", meadow, x, y, plan_m, mf)), (x * T, y * T))
    for name, g, fn in (("tall", L["tall"], ["tall_a", "tall_a", "tall_b"]), ("pond", L["pond"], ["water_a", "water_b"])):
        plan = plans(g, name)
        for y in range(H):
            for x in range(W):
                if g[y, x]:
                    lay[name].paste(S.tile(pick(name, g, x, y, plan, fn)), (x * T, y * T))
    for name, c0, r0 in prefabs:
        pf = GJ["prefabs"][name]
        for j, rr in enumerate(pf["tiles"]):
            for i, cr in enumerate(rr):
                if cr is not None:
                    lay[pf["kind"]].alpha_composite(S.tile(cr), ((c0 + i) * T, (r0 + j) * T))
    img = lay["ground"].copy()
    for k in ("forest", "blend", "meadow", "tall", "pond"):
        img.alpha_composite(lay[k])
    items = []
    for n, cx, by in objects:
        sp = S.spr(n)
        if sp is None:
            continue
        if "tree" in n:
            kind = "pine" if "pine" in n else "round"
            shd.apply_shadow(img, S.spr(f"shadow_tree_{kind}"), cx, by)
        items.append((by, sp, cx))
    for im, cx, by in (chars or []):
        shd.apply_shadow(img, S.spr("shadow_small"), cx, by)
        items.append((by, im, cx))
    for by, im, cx in sorted(items, key=lambda t: t[0]):
        img.paste(im, (int(cx - im.width / 2), int(by - im.height)), im)
    return img, lay


# ---------------------------------------------------------------- checks
def _alpha(layer, drop=()):
    a = np.asarray(layer)
    m = a[..., 3] > 0
    for n in drop:
        c = RGB[I[n]]
        m &= ~((a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2]))
    return m


def _color(layer, names):
    a = np.asarray(layer)
    m = np.zeros(a.shape[:2], bool)
    for n in names:
        c = RGB[I[n]]
        m |= (a[..., 3] > 0) & (a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2])
    return m


def check(lay, season="summer"):
    """square corners + staircases per visible surface."""
    tall_lip = {"summer": "meadow_dark", "spring": "meadow_mid", "fall": "grass_fall"}.get(season)
    surfaces = {
        "meadow+blend": _alpha(lay["meadow"], ["earth_dark", "brown"]) | _alpha(lay["blend"]),
        "tall": _alpha(lay["tall"], [tall_lip] if tall_lip else []),
        "pond_shore": _alpha(lay["pond"]),
    }
    if season != "winter":  # geometry is identical in every season; ice colours overlap the snow shore
        rim = {"summer": "meadow_dark", "spring": "meadow_mid", "fall": "grass_fall"}[season]
        surfaces["pond_water"] = _alpha(lay["pond"], ["sand", "tan", "cream", rim])
    return {k: ec.check(v) for k, v in surfaces.items()}


