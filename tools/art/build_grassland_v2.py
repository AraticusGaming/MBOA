"""Grassland biome v2 - modular terrain templates for custom maps.

Changes from v1: every overlay set (meadow, forest blend, tall grass, pond) has
  * 4 edge variants A-D (organic amplitude per set)
  * the 47 blob tiles + 36 extra DIAGONAL tiles (blob_plus: smooth 1-tile staircases and
    diagonal end caps; Godot 4 "Match Corners and Sides" picks them via their corner bits)
  * big-radius macro corners (wavy arcs)
plus organic prefab stamps (3 ponds, 2 tall-grass patches), calmer wildflowers, a winter apple
tree, and hand-tuned seasons.

Writes assets/tilesets/grassland_biome_{season}.png + grassland_biome.json,
assets/sprites/grassland_trees_{season}.png, grassland_props_{season}.png, grassland_sprites.json.
Run: python3 tools/art/build_grassland_v2.py   (layout: see grassland_biome.json + docs)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import blob_autotile as bt  # noqa: E402
import blob_plus as bp  # noqa: E402
import build_forest_v2_sprites as v2s  # noqa: E402
import build_forest_v3 as v3  # noqa: E402
import build_forest_v5 as v5  # noqa: E402
import build_grassland_v1 as g1  # noqa: E402
import grounding as gd  # noqa: E402
import meadow_blades as mb  # noqa: E402
import pixelize as px  # noqa: E402
import season_art as sa  # noqa: E402
from palette import IDX as I  # noqa: E402

T, COLS = 16, 12
SEASONS = ("spring", "summer", "fall", "winter")
G = Path("/workspace/reference/gen")
SHORE = 3.0
MASKS = bt.blob_masks() + bp.extra_masks()      # 47 + 36 = 83 per variant
ROWS_PER_VARIANT = 7                             # 84 slots

# per set: variants (style, seed, amplitude scale)
VARIANTS = {
    "meadow": [("wave", 1, 1.0), ("wave", 3, 1.0), ("bulge", 5, 1.0), ("bulge", 7, 1.0)],
    "blend": [("wave", 11, 1.3), ("bulge", 13, 1.2), ("wave", 15, 1.5), ("bulge", 17, 1.4)],
    "tall": [("bulge", 21, 1.3), ("wave", 23, 1.5), ("bulge", 25, 1.6), ("wave", 27, 1.4)],
    "pond": [("bulge", 31, 1.5), ("wave", 33, 1.8), ("bulge", 35, 1.9), ("wave", 37, 1.6)],
}
MACRO_RB = {"meadow": 20.0, "blend": 22.0, "tall": 22.0, "pond": 24.0}

# ------------------------------------------------------------------ season colours
MEADOW_MAP = {
    "summer": {},
    # spring keeps the meadow sunnier than the spring forest (forest body = green_grass)
    "spring": {"lush_dark": "meadow_dark", "meadow_dark": "meadow_mid", "meadow_mid": "meadow_light",
               "meadow_light": "green_pale", "meadow_hi": "yellow_pale"},
    # fall: golden straw meadow (forest fall body = grass_fall, so the blend rim matches it)
    "fall": {"lush_dark": "grass_fall_dark", "meadow_dark": "grass_fall", "meadow_mid": "grass_fall_light",
             "meadow_light": "yellow_pale", "meadow_hi": "cream"},
}
TALL_MAP = {
    "summer": {},
    "spring": {"lush_dark": "meadow_dark", "meadow_dark": "meadow_mid", "meadow_mid": "meadow_light",
               "meadow_light": "green_pale", "meadow_hi": "yellow_pale"},
    "fall": {"lush_dark": "grass_fall_dark", "meadow_dark": "grass_fall", "meadow_mid": "grass_fall_light",
             "meadow_light": "gold", "meadow_hi": "yellow_pale", "tan": "cream"},
    "winter": g1.TALL_MAP["winter"],
}


def remap(a, m):
    return sa.remap(a, m) if m else a.copy()


SPRING_BLOOM = [  # meadow spring flowers: 1 colour family each, clear 3-5px shapes
    [(0, 0, "yellow"), (-1, 0, "white_warm"), (1, 0, "white_warm"), (0, -1, "white_warm"), (0, 1, "white_warm")],
    [(0, 0, "yellow_pale"), (-1, 0, "pink"), (1, 0, "pink"), (0, -1, "pink")],
    [(0, 0, "yellow")],
    [(0, 0, "white_warm"), (1, 0, "white_warm")],
    [(0, 0, "blue_light"), (0, -1, "blue_light")],
]
SEEDS_FALL = [[(0, 0, "cream"), (0, 1, "grass_fall")], [(0, 0, "gold")], [(0, 0, "orange"), (1, 0, "rust")]]


def meadow_tex(season):
    base = mb.meadow_tiles(4)
    if season == "summer":
        return base
    if season == "winter":
        return [g1.meadow_winter(t, 7) for t in base]
    g = [remap(t, MEADOW_MAP[season]) for t in base]
    lawn = {I[MEADOW_MAP[season]["meadow_mid"]]}
    if season == "spring":
        return [v5.stamp_interior(t, SPRING_BLOOM, 0.05, 30 + k, ok=lambda v: v in lawn) for k, t in enumerate(g)]
    return [v5.stamp_interior(t, SEEDS_FALL, 0.03, 50 + k, ok=lambda v: v in lawn) for k, t in enumerate(g)]


def tall_tex(season):
    base = mb.tall_tiles(2)
    if season == "winter":
        return g1.tall_tex("winter")
    out = [remap(t, TALL_MAP[season]) for t in base]
    if season == "spring":  # a few buds in the fresh stand
        out = [v5.stamp_interior(t, [[(0, 0, "white_warm")], [(0, 0, "pink")]], 0.03, 60 + k, lo=1, hi=14)
               for k, t in enumerate(out)]
    return out


ICE_CRACKS = [[(0, 0, "blue_light"), (1, 1, "blue_light"), (2, 1, "blue_light"), (3, 2, "blue_light")],
              [(0, 0, "blue_light"), (1, 0, "blue_light"), (2, 1, "blue_light")],
              [(0, 0, "white_warm"), (1, 0, "white_warm")]]


def water_tex(season):
    w = mb.water_tiles(2)
    if season == "winter":  # frozen: pale ice, cracks, glints, a little drifted snow
        out = []
        for k, t in enumerate(w):
            a = np.full(t.shape, I["snow_shade"])
            a[t == I["water_light"]] = I["snow"]
            a = v5.stamp_interior(a, ICE_CRACKS, 0.03, 70 + k, wrap=True)
            out.append(a)
        return out
    if season == "fall":
        return [v5.stamp_interior(t, v5.LEAVES[:4], 0.012, 80 + k, wrap=True) for k, t in enumerate(w)]
    return w


def sand_tex(season):
    s = mb.sand_tile()
    return remap(s, g1.POND_MAP["winter"]) if season == "winter" else s


# ------------------------------------------------------------------ roles
def meadow_roles(season):
    return g1.meadow_roles(season) if season in ("summer", "winter") else _mroles(season)


def _mroles(season):
    m = MEADOW_MAP[season]; c = lambda n: I[m.get(n, n)]
    return dict(rim=c("meadow_dark"), fringe_dark=c("meadow_dark"), fringe_mid=c("meadow_mid"),
                fringe_tip=c("meadow_light"), lip=I["earth_dark"])


def blend_roles(season):
    if season == "winter":
        return dict(rim=I["snow"], fringe_dark=-1, fringe_mid=-1, fringe_tip=-1, lip=None)
    r = meadow_roles(season); r["lip"] = None
    return r


def tall_roles(season):
    if season == "winter":
        return g1.tall_roles("winter")
    m = TALL_MAP[season]; c = lambda n: I[m.get(n, n)]
    return dict(rim=c("lush_dark"), fringe_dark=c("meadow_dark"), fringe_mid=c("meadow_light"),
                fringe_tip=c("meadow_hi"), lip=c("meadow_dark"))


# ------------------------------------------------------------------ geometry
def eroded(fn, r, n=16, box=None):
    """inside iff fn > 0 at the point and on a ring of radius r (+ r/2): disk erosion, analytic
    enough that neighbouring tiles agree (each tile samples the same global field)."""
    offs = [(0.0, 0.0)] + [(rr * math.cos(2 * math.pi * k / n), rr * math.sin(2 * math.pi * k / n))
                           for rr in (r, r / 2) for k in range(n)]

    def f(X, Y):
        ok = np.ones(np.broadcast(X, Y).shape, bool)
        for dx, dy in offs:
            xs, ys = X + dx, Y + dy
            if box is not None:  # tile fields are only exact inside their own tile: extend the border
                xs, ys = np.clip(xs, 0.01, box[0] - 0.01), np.clip(ys, 0.01, box[1] - 0.01)
            ok &= fn(xs, ys) > 0
        return np.where(ok, 1.0, -1.0)
    return f


GEOM = {}


ROUND_ENDS = ("tall", "pond")  # small blobs: only staircase interiors go diagonal


def is_one_diag(mask):
    d = bp.diag_orientation(mask) if mask != bt.reduce_mask(mask) else None
    c = bp.cap_orientation(mask) if mask != bt.reduce_mask(mask) else None
    if d is not None:
        return not (d[1] and d[2])
    if c is not None:
        return not (c[1] and c[2])
    return False


def set_fn(name, mask, v):
    """tall / pond: a lone diagonal step keeps the round corner (tile = the 47 tile), so patches
    and ponds stay blobby; meadow / blend: every diagonal step is smoothed."""
    style, seed, scale = VARIANTS[name][v]
    if name in ROUND_ENDS and is_one_diag(mask):
        mask = bt.reduce_mask(mask)
    return bp.tile_field(mask, seed, style, scale)


def macro_fn(name, corner, v=0):
    seed = VARIANTS[name][v][1] * 10 + "NW NE SW SE".split().index(corner)
    return lambda X, Y: bp.macro_field_wavy(corner, X, Y, MACRO_RB[name], seed, 1.6)


def pond_render(fn, w, h, key, season, rim_edge):
    sand, water = sand_tex(season), water_tex(season)[0]
    shore = bt.render_fn(fn, 0, 0, w, h, lambda x, y: sand[y % T, x % T],
                         dict(rim=rim_edge, fringe_dark=-1, fringe_mid=-1, fringe_tip=-1, lip=None), key=key)
    gk = ("wet", key, w, h)
    if gk not in GEOM:
        GEOM[gk] = (bt.coverage_fn(eroded(fn, SHORE - 1.2, box=(w, h)), 0, 0, w, h), eroded(fn, SHORE, box=(w, h)))
    wet, wfn = GEOM[gk]
    water_rim = I["white_warm"] if season == "winter" else I["water_light"]
    wat = bt.render_fn(wfn, 0, 0, w, h, lambda x, y: water[y % T, x % T],
                       dict(rim=water_rim, fringe_dark=-1, fringe_mid=-1, fringe_tip=-1, lip=None), key=key + 1)
    out = shore.copy()
    wet_c = I["snow_shade"] if season == "winter" else I["tan"]
    out[wet & (shore >= 0) & (shore != rim_edge)] = wet_c
    out[wat >= 0] = wat[wat >= 0]
    return out


def pond_edge(season):
    return I["snow_shade"] if season == "winter" else meadow_roles(season)["rim"]


# ------------------------------------------------------------------ prefabs (organic stamps)
PREFABS = {  # name: (cols, rows, kind, seed, lobes)
    "pond_round": (4, 3, "pond", 3, ((2, 0.10, 0.4), (3, 0.06, 1.3))),
    "pond_bean": (5, 4, "pond", 7, ((2, 0.16, 2.2), (3, 0.08, 0.3), (5, 0.04, 1.0))),
    "pond_long": (6, 4, "pond", 11, ((2, 0.12, 0.9), (3, 0.10, 2.5), (4, 0.05, 0.2))),
    "tall_patch_s": (3, 2, "tall", 5, ((2, 0.10, 1.0), (3, 0.12, 0.2), (5, 0.06, 2.0))),
    "tall_patch_l": (5, 3, "tall", 9, ((2, 0.14, 0.4), (3, 0.10, 1.9), (4, 0.07, 0.7))),
}


def prefab_fn(cols, rows, lobes, margin=2.5):
    W, H = cols * T, rows * T
    cx, cy = W / 2, H / 2
    rx, ry = W / 2 - margin, H / 2 - margin
    amp = sum(a for _, a, _ in lobes)

    def f(X, Y):
        dx, dy = (X - cx) / rx, (Y - cy) / ry
        th = np.arctan2(dy, dx)
        r = 1.0 - amp
        for k, a, p in lobes:
            r = r + a * (0.5 + 0.5 * np.sin(k * th + p))
        return (r - np.hypot(dx, dy)) * min(rx, ry)
    return f


def render_prefab(name, season):
    cols, rows, kind, seed, lobes = PREFABS[name]
    fn = prefab_fn(cols, rows, lobes)
    w, h = cols * T, rows * T
    if kind == "pond":
        blk = pond_render(fn, w, h, 500 + seed, season, pond_edge(season))
    else:
        tex = tall_tex(season)[0]
        blk = bt.render_fn(fn, 0, 0, w, h, lambda x, y: tex[y % T, x % T], tall_roles(season), key=600 + seed)
    return blk


# ------------------------------------------------------------------ tiles
def build_tiles(season):
    meadow, tall = meadow_tex(season), tall_tex(season)
    water, sand = water_tex(season), sand_tex(season)
    if season == "summer":
        dirt = [[v3.season_tile(t, "dirt", "summer", 0) for t in row] for row in v3.textures()[1]]
    else:
        dirt = v5.season_dirt(season)
    roles = {"meadow": meadow_roles(season), "blend": blend_roles(season), "tall": tall_roles(season)}
    inner = {"meadow": meadow[0], "blend": meadow[0], "tall": tall[0]}
    over = {"meadow": "dirt", "blend": "forest grass", "tall": "meadow", "pond": "meadow"}
    tiles, row = {}, 0
    index = {"tile": T, "columns": COLS,
             "mask_bits": {"N": 1, "NE": 2, "E": 4, "SE": 8, "S": 16, "SW": 32, "W": 64, "NW": 128},
             "sets": {}}
    for name in ("meadow", "blend", "tall", "pond"):
        sd = index["sets"][name] = {"over": over[name], "variants": {}, "macro": {}}
        for v in range(4):
            key = "ABCD"[v]; sd["variants"][key] = {}
            for i, m in enumerate(MASKS):
                c, r = i % COLS, row + i // COLS
                fn = set_fn(name, m, v)
                if name == "pond":
                    t = pond_render(fn, T, T, m * 31 + 7 * v, season, pond_edge(season))
                else:
                    tex = inner[name]
                    t = bt.render_fn(fn, 0, 0, T, T, lambda x, y, tex=tex: tex[y % T, x % T], roles[name],
                                     key=m * 31 + VARIANTS[name][v][1])
                tiles[(c, r)] = t; sd["variants"][key][m] = [c, r]
            row += ROWS_PER_VARIANT
    # full tiles
    full = [("meadow_a", meadow[0]), ("meadow_b", meadow[1]), ("meadow_c", meadow[2]), ("meadow_d", meadow[3]),
            ("tall_a", tall[0]), ("tall_b", tall[1]), ("water_a", water[0]), ("water_b", water[1]), ("sand", sand)]
    index["full"] = {}
    for k, (n, t) in enumerate(full):
        tiles[(k, row)] = t; index["full"][n] = [k, row]
    row += 1
    # macro corners (one row per set)
    for name in ("meadow", "blend", "tall", "pond"):
        k = 0
        for corner in ("NW", "NE", "SW", "SE"):
            fn = macro_fn(name, corner)
            key = {"NW": 101, "NE": 102, "SW": 103, "SE": 104}[corner] + 10 * len(name)
            if name == "pond":
                blk = pond_render(fn, 2 * T, 2 * T, key, season, pond_edge(season))
            else:
                tex = inner[name]
                blk = bt.render_fn(fn, 0, 0, 2 * T, 2 * T, lambda x, y, tex=tex: tex[y % T, x % T], roles[name], key=key)
            index["sets"][name]["macro"][corner] = {}
            for cell, mask in bt.MACRO_CELLS[corner].items():
                tiles[(k, row)] = blk[cell[1] * T:(cell[1] + 1) * T, cell[0] * T:(cell[0] + 1) * T]
                index["sets"][name]["macro"][corner][f"{cell[0]},{cell[1]}"] = {"tile": [k, row], "mask": mask}
                k += 1
        row += 1
    # 2:1 slope patterns (3 tiles each, 8 orientations) - 2 rows per set
    for name in ("meadow", "blend", "tall", "pond"):
        index["sets"][name]["slope"] = []
        k = 0
        for oi, R in enumerate(bp.DIHEDRAL):
            w, h = bp.slope_size(R)
            fn = lambda X, Y, R=R, oi=oi: bp.slope_field(R, X, Y, seed=oi + 3 * len(name))
            key = 900 + oi * 7 + len(name)
            if name == "pond":
                blk = pond_render(fn, w, h, key, season, pond_edge(season))
            else:
                tex = inner[name]
                blk = bt.render_fn(fn, 0, 0, w, h, lambda x, y, tex=tex: tex[y % T, x % T], roles[name], key=key)
            ent = {"rot": R.tolist(), "size": [w // T, h // T], "cells": [], "tiles": []}
            for (cx, cy) in bp.slope_cells(R):
                c, r = k % COLS, row + k // COLS
                tiles[(c, r)] = blk[cy * T:(cy + 1) * T, cx * T:(cx + 1) * T]
                ent["cells"].append([cx, cy]); ent["tiles"].append([c, r]); k += 1
            index["sets"][name]["slope"].append(ent)
        row += 2
    # road atlas (same packed-earth field as the forest)
    index["dirt"] = {"period": [len(dirt[0]), len(dirt)], "tiles": [], "note": "same field as forest_biome dirt"}
    k = 0
    for gy, rr in enumerate(dirt):
        index["dirt"]["tiles"].append([])
        for gx, t in enumerate(rr):
            c, r = k % COLS, row + k // COLS
            tiles[(c, r)] = t; index["dirt"]["tiles"][gy].append([c, r]); k += 1
    row += 2
    # prefabs: packed left to right, each keeps its own rectangle
    index["prefabs"] = {}
    x0, top, hmax = 0, row, 0
    for name, (cols, rows, kind, seed, lobes) in PREFABS.items():
        if x0 + cols > COLS:
            x0, top, hmax = 0, top + hmax, 0
        blk = render_prefab(name, season)
        cells = []
        for j in range(rows):
            cells.append([])
            for i in range(cols):
                t = blk[j * T:(j + 1) * T, i * T:(i + 1) * T]
                if (t >= 0).any():
                    tiles[(x0 + i, top + j)] = t; cells[-1].append([x0 + i, top + j])
                else:
                    cells[-1].append(None)
        index["prefabs"][name] = {"size": [cols, rows], "over": "meadow", "kind": kind, "tiles": cells}
        x0 += cols; hmax = max(hmax, rows)
    return tiles, index


def sheet_image(tiles):
    rows = 1 + max(r for _, r in tiles)
    sheet = Image.new("RGBA", (COLS * T, rows * T), (0, 0, 0, 0))
    for (c, r), t in tiles.items():
        sheet.paste(v3.to_rgba(t), (c * T, r * T))
    return sheet


# ------------------------------------------------------------------ sprites
FLOWER_FAMILIES = {  # petals, centre
    "wildflowers_daisy": ("white_warm", "yellow"),
    "wildflowers_gold": ("yellow", "gold_dark"),
    "wildflowers_blue": ("blue_light", "blue"),
    "wildflowers_pink": ("pink", "cream"),
}
FLOWER_SPOTS = [(4, 4), (9, 2), (11, 6), (6, 8)]  # plus-shaped heads (centre), inside the clump


def calm_clump(a, petal, centre):
    """one colour family per clump: old flower pixels -> leaves, leaf noise -> 3 tones, then
    3-4 clear plus-shaped heads."""
    out = a.copy()
    flower = np.isin(a, [I[n] for n in ("yellow", "blue", "blue_light", "white_warm", "pink", "gold", "cream",
                                        "outline", "red", "blue_dark")])
    H, W = a.shape
    edge = np.zeros_like(flower)
    for y in range(H):
        for x in range(W):
            if a[y, x] >= 0 and any(not (0 <= y + dy < H and 0 <= x + dx < W) or a[y + dy, x + dx] < 0
                                    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                edge[y, x] = True
    out[flower & ~edge] = I["meadow_mid"]
    out[flower & edge] = I["lush_shadow"]
    tone = {I["lush_shadow"]: I["meadow_dark"], I["lush_dark"]: I["meadow_dark"], I["lush_mid"]: I["meadow_mid"],
            I["meadow_mid"]: I["meadow_mid"], I["lush_light"]: I["meadow_light"], I["lush_hi"]: I["meadow_light"],
            I["meadow_dark"]: I["meadow_dark"], I["meadow_light"]: I["meadow_light"], I["meadow_hi"]: I["meadow_light"]}
    for y in range(H):
        for x in range(W):
            if out[y, x] >= 0 and not edge[y, x]:
                out[y, x] = tone.get(out[y, x], out[y, x])
    ys, xs = np.nonzero(a >= 0)
    oy, ox = ys.min(), xs.min()
    for (fx, fy) in FLOWER_SPOTS:
        cx, cy = ox + fx, oy + fy
        pts = [(cx, cy), (cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)]
        if all(0 <= x < W and 0 <= y < H and out[y, x] >= 0 for x, y in pts):
            for x, y in pts[1:]:
                out[y, x] = I[petal]
            out[cy, cx] = I[centre]
            if cy + 2 < H and out[cy + 2, cx] >= 0:
                out[cy + 2, cx] = I["meadow_dark"]  # stem shadow under the head
    return out


ORDER = ["boulder", "shrub", "wildflowers_daisy", "wildflowers_gold", "wildflowers_blue", "wildflowers_pink",
         "stones", "tall_grass", "tall_grass_seed"]


def winter_apple():
    px.set_outline("outline")
    ramp = ["outline", "brown_dark", "brown", "brown_mid", "brown_light", "earth_dark", "earth", "snow",
            "snow_shade", "white_warm", "blue_light", "bark_grey"]
    idx = px.pixelize(str(G / "grass2_tree_apple_winter.jpg"), 76, method="feature", max_colors=11,
                      outline="wrap", tol=40, edge_share=0.45, contrast=1.0, only=ramp)
    return v3.to_idx(px.place(px.to_image(idx), (64, 80)))


def build_sprites():
    base = g1.build_sprites()
    out = {k: base[k] for k in ("tree_apple", "boulder", "shrub", "stones", "tall_grass", "tall_grass_seed")}
    for n, (p, c) in FLOWER_FAMILIES.items():
        out[n] = calm_clump(base["wildflowers_mixed"], p, c)
    return out


ALIAS = dict(g1.ALIAS, wildflowers_daisy="flowers_blue", wildflowers_gold="flowers_blue",
             wildflowers_blue="flowers_blue", wildflowers_pink="flowers_pink")
SPRING_MEADOW_SPR = {"meadow_dark": "meadow_mid", "meadow_mid": "meadow_light", "meadow_light": "green_pale",
                     "meadow_hi": "yellow_pale"}
FALL_SPR = {"meadow_dark": "grass_fall", "meadow_mid": "grass_fall_light", "meadow_light": "yellow_pale",
            "meadow_hi": "cream", "lush_dark": "grass_fall_dark"}


def season_sprite(name, a, season, cache={}):
    if season == "summer":
        return a
    if name == "tree_apple":
        if season == "winter":
            if "w" not in cache:
                cache["w"] = winter_apple()
            return cache["w"]
        b = sa.remap(a, g1.TO_LUSH)
        if season == "spring":  # blossom: apples -> pink/white flowers, sunny fresh leaves
            b = sa.remap(b, {"red": "pink", "red_dark": "pink"})
            g = sa.remap(b, v5.SPRING_FOL)
            lit = {I["green_light"], I["green_pale"], I["green_grass"]}
            return sa.sprinkle(g, lit, ["white_warm", "pink", "white_warm", "cream"], 0.07, 3, cluster=True)
        return sa.fall_canopy(b, 5)  # apples stay red among the gold/orange
    if name.startswith("wildflowers"):
        if season == "spring":
            return sa.remap(a, SPRING_MEADOW_SPR)
        if season == "fall":  # gone to seed: heads -> seed fluff / dry, golden leaves
            fam = FLOWER_FAMILIES[name]
            return sa.remap(a, dict(FALL_SPR, **{fam[0]: "tan", fam[1]: "brown_mid"}))
        return None
    if name in ("tall_grass", "tall_grass_seed"):
        if season == "spring":
            return sa.remap(a, SPRING_MEADOW_SPR)
        if season == "fall":
            return sa.remap(a, dict(FALL_SPR, meadow_light="gold", tan="cream"))
        return sa.snow_cap(sa.remap(a, {"meadow_dark": "brown_mid", "meadow_mid": "tan", "meadow_light": "sand",
                                        "meadow_hi": "cream", "lush_dark": "brown"}),
                           {I["tan"], I["sand"], I["cream"]}, seed=4, tmax=1)
    if name == "shrub":
        if season == "spring":
            return sa.sprinkle(sa.remap(a, SPRING_MEADOW_SPR), {I["meadow_light"], I["green_pale"]},
                               ["pink", "white_warm"], 0.06, 9, cluster=True)
        if season == "fall":
            return sa.fall_canopy(sa.remap(a, g1.TO_LUSH), 17)
        return v5.season_sprite("bush", sa.remap(a, g1.TO_LUSH), "winter")
    b = sa.remap(a, g1.TO_LUSH)
    if season == "spring":
        return sa.remap(a, SPRING_MEADOW_SPR)
    if season == "fall":
        return sa.remap(a, FALL_SPR)
    return v5.season_sprite(ALIAS[name], b, season)


GROUND_ROLE = dict(gd.GRASS_ROLE,
                   summer={"D": "meadow_dark", "L": "meadow_light", "H": "meadow_hi"},
                   spring={"D": "meadow_mid", "L": "green_pale", "H": "yellow_pale"},
                   fall={"D": "grass_fall", "L": "yellow_pale", "H": "cream"})
for _n in FLOWER_FAMILIES:
    gd.KIND.setdefault(_n, dict(tufts=1, reach=4, widen=0, depth=1))


def sprite_sheets(spr, season):
    imgs = {}
    for n, a in spr.items():
        r = season_sprite(n, a, season)
        if r is not None:
            r = gd.ground_sprite(r, season, n, grass_role=GROUND_ROLE)
        imgs[n] = Image.new("RGBA", (a.shape[1], a.shape[0]), (0, 0, 0, 0)) if r is None else v3.to_rgba(r)
    trees, ti = v2s.sheet([("tree_apple", imgs["tree_apple"])], (64, 80), 1)
    props, pi = v2s.sheet([(n, imgs[n]) for n in ORDER], (32, 32), 5)
    return trees, props, {"grassland_trees_{season}.png": ti, "grassland_props_{season}.png": pi}


def main():
    tdir, sdir = ROOT / "assets/tilesets", ROOT / "assets/sprites"
    idx_json = None
    for s in SEASONS:
        tiles, index = build_tiles(s)
        sheet_image(tiles).save(tdir / f"grassland_biome_{s}.png")
        if s == "summer":
            idx_json = index
        print("tiles", s, flush=True)
    (tdir / "grassland_biome.json").write_text(json.dumps(idx_json, indent=1))
    spr = build_sprites()
    rects = None
    for s in SEASONS:
        trees, props, r = sprite_sheets(spr, s)
        trees.save(sdir / f"grassland_trees_{s}.png"); props.save(sdir / f"grassland_props_{s}.png"); rects = r
    fj = json.loads((sdir / "forest_sprites.json").read_text())
    rects["shadows"] = {"sheet": "forest_shadows.png", "rects": fj["forest_shadows.png"],
                        "use": {"tree_apple": "shadow_tree_round", "characters": "shadow_small"},
                        "skip_draw": list(ORDER)}
    rects["shadow_draw"] = fj["shadow_draw"]
    (sdir / "grassland_sprites.json").write_text(json.dumps(rects, indent=1))
    print("ok")


if __name__ == "__main__":
    main()
