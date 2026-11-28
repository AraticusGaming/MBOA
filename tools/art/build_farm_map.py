"""Farm rebuild (grassland v2 look) + woodland trees for maps.

1. Woodland tree sheets for maps: assets/sprites/woodland_trees_{season}.png (192x80, one
   48x80 cell per species: oak, maple, birch, pine). Each cell is the approved GROWN frame
   of tree_{species}.png (commit 56afd80, row = season, col 3) run through grounding.py
   (base outline dropped, tight contact shadow, meadow-coloured front tufts). No other pixel
   changes. Rects + shadow names: assets/sprites/woodland_sprites.json.
2. Farm ground: the ASCII map below is autotiled with the grassland v2 rules
   (grassland_map.py: meadow over dirt, forest ring + blend set, tall grass, pond, slope +
   macro patterns, prefabs) and BAKED to assets/maps/farm_ground.json:
   per layer a list of [x, y, col, row] atlas cells (atlas "grassland" or "forest"),
   plus tree / prop placements and water collision rects. scripts/world/baked_biome_map.gd
   paints it in Godot and swaps season textures.

Run: python3 tools/art/build_farm_map.py [--preview DIR]
Edit FARM rows / PREFABS / TREES / PROPS to change the farm; re-run, commit the json.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grassland_map as gm  # noqa: E402
import grounding as gd  # noqa: E402
import build_forest_v3 as v3  # noqa: E402
import build_forest_v5 as v5  # noqa: E402
import texture_tiles as tt  # noqa: E402
import season_art as sa  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent
from palette import IDX, RGB  # noqa: E402
SEASONS = ("spring", "summer", "fall", "winter")
SPECIES = ("oak", "maple", "birch", "pine")
CELL = (48, 80)
GROUND_ROLE = dict(gd.GRASS_ROLE,
                   summer={"D": "meadow_dark", "L": "meadow_light", "H": "meadow_hi"},
                   spring={"D": "meadow_mid", "L": "green_pale", "H": "yellow_pale"},
                   fall={"D": "grass_fall", "L": "yellow_pale", "H": "cream"})
SHADOW_OF = {"oak": "shadow_tree_round", "maple": "shadow_tree_round",
             "birch": "shadow_tree_round", "pine": "shadow_tree_pine"}
# trunk collision boxes (w, h) at the base
TRUNK = {"oak": [14, 6], "maple": [12, 6], "birch": [8, 5], "pine": [10, 5]}


def woodland_sheets():
    meta = {"woodland_trees_{season}.png": {}, "shadow_use": {}, "trunk": {},
            "source": "tree_{oak,maple,birch,pine}.png GROWN frame (col 3, row = season), commit 56afd80, "
                      "grounded with tools/art/grounding.py (build_farm_map.py)",
            "anchor": "bottom-center of the cell (24, 80) = trunk base"}
    for i, sp in enumerate(SPECIES):
        meta["woodland_trees_{season}.png"][f"tree_{sp}"] = [i * CELL[0], 0, CELL[0], CELL[1]]
        meta["shadow_use"][f"tree_{sp}"] = SHADOW_OF[sp]
        meta["trunk"][f"tree_{sp}"] = TRUNK[sp]
    for r, season in enumerate(SEASONS):
        sheet = Image.new("RGBA", (CELL[0] * len(SPECIES), CELL[1]), (0, 0, 0, 0))
        for i, sp in enumerate(SPECIES):
            src = Image.open(ROOT / f"assets/sprites/tree_{sp}.png").convert("RGBA")
            cell = src.crop((3 * CELL[0], r * CELL[1], 4 * CELL[0], (r + 1) * CELL[1]))
            idx = v3.to_idx(cell)
            kind = "tree_pine" if sp == "pine" else "tree_round"
            idx = gd.ground_sprite(idx, season, kind, grass_role=GROUND_ROLE)
            sheet.alpha_composite(v3.to_rgba(idx), (i * CELL[0], 0))
        sheet.save(ROOT / f"assets/sprites/woodland_trees_{season}.png")
    (ROOT / "assets/sprites/woodland_sprites.json").write_text(json.dumps(meta, indent=1))
    return meta


# ------------------------------------------------------------------ farm layout (40 x 23)
# F forest  . meadow  = dirt (roads + crop field)  T tall grass  ~ pond
# Gameplay positions this keeps (farm.tscn): crop field 12x8 at cells (14,9); crop fence
# (13,8,14,10) gaps (13,12),(19..20,8); barn (280,24) door (19,6); nursery (392,24);
# bed (96,112); assessment door (96,270); habitat fence (28,9,11,5); pasture (28,15,11,6).
FARM = [
    # 0         1         2         3
    # 0123456789012345678901234567890123456789
    "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF",  # 0
    "FFFF........FFFF.....................FFF",  # 1
    "FFF.........FFFF......................FF",  # 2
    "FF.....................................F",  # 3
    "F......................................F",  # 4
    "F......................................F",  # 5
    "FF.................================....F",  # 6
    "FF.................==..................F",  # 7
    "F....==............==..................F",  # 8
    "F....==.......==============...........F",  # 9
    "FF...==.......==============...........F",  # 10
    "FF...==.......==============...........F",  # 11
    "F....=======================...........F",  # 12
    "F....=======================...........F",  # 13
    "F....==.......==============...........F",  # 14
    "F....==.......==============...........F",  # 15
    "F.............==============...........F",  # 16
    "FF........................==...........F",  # 17
    "FF.....................................F",  # 18
    "FFF....................................F",  # 19
    "FFFF..................................FF",  # 20
    "FFFFF.......FFFFFF............FFFFFFFFFF",  # 21
    "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF",  # 22
]
PREFABS = [("pond_bean", 7, 16), ("tall_patch_l", 6, 2), ("tall_patch_s", 33, 2),
           ("tall_patch_s", 16, 18)]
# water collision (px rects inside the pond prefab, inset from the shore)
WATER = [[7 * 16 + 14, 16 * 16 + 10, 5 * 16 - 26, 4 * 16 - 22]]
# trees: (species, cx, by) px, bottom-center = trunk base
TREES = [
    # north tree line (canopies run off the top edge), clusters with gaps
    ("pine", 10, 22), ("oak", 38, 30), ("pine", 64, 18), ("birch", 92, 26),
    ("maple", 200, 28), ("oak", 228, 20), ("pine", 254, 30),
    ("birch", 366, 22),
    ("oak", 488, 26), ("maple", 516, 18), ("pine", 548, 24),
    ("birch", 600, 20), ("pine", 628, 28),
    # west edge
    ("oak", 10, 82), ("pine", 14, 168), ("birch", 22, 186), ("maple", 8, 252),
    ("oak", 14, 330), ("pine", 44, 348),
    # east edge
    ("maple", 632, 120), ("pine", 636, 196), ("oak", 630, 340),
    # south tree line
    ("birch", 74, 366), ("maple", 196, 360), ("oak", 228, 370), ("pine", 258, 362),
    ("oak", 360, 372), ("birch", 484, 362), ("pine", 512, 370), ("maple", 548, 360),
    ("oak", 590, 368),
    # yard trees: by the pond, near the field's west side, near the nursery
    ("birch", 54, 306), ("maple", 186, 120), ("oak", 484, 86),
]
# small grassland props (no soft shadow, no collision): (kind, cx, by)
PROPS = [
    ("wildflowers_daisy", 50, 120), ("wildflowers_blue", 152, 92), ("wildflowers_gold", 70, 232),
    ("stones", 132, 172), ("wildflowers_pink", 232, 312), ("wildflowers_daisy", 360, 140),
    ("stones", 420, 92), ("wildflowers_gold", 590, 70), ("wildflowers_blue", 312, 314),
    ("wildflowers_pink", 600, 232), ("shrub", 168, 340), ("stones", 432, 330),
    ("wildflowers_daisy", 260, 104),
]



# ------------------------------------------------------------------ farm dirt (calm tiles + interior pebbles)
# Large light/dark blotches made the field look tiled. The farm dirt is a small
# set of 16x16 tiles: a mostly uniform earth base with subtle 1-step grain, plus
# a few small pebbles kept at least 3px inside every edge so nothing crosses a
# border. Edges are solid body colour, so any rotation or flip still seams.
# Placement is a seeded variant + one of the 8 dihedral transforms per cell
# (baked as atlas columns). Fall litter and winter snow use the same margin.

DIRT_N = 6          # variants (row): 0 is plain, 1-5 have pebbles
DIRT_ORIENTS = 8    # columns: identity, rot 90/180/270, and those flipped
DIRT_SEED = 23
DIRT_MARGIN = 3     # pebbles, grain, litter and snow stay in [3, 12]
DIRT_BODY = {"spring": "earth", "summer": "earth", "fall": "earth", "winter": "brown_mid"}
# 1-step grain on the body (never earth_light / earth_dark: those were the blotches).
DIRT_GRAIN = {
    "spring": ("brown_mid", "brown_light"),
    "summer": ("brown_mid", "brown_light"),
    "fall":   ("brown_mid", "brown_light"),
    "winter": ("brown", "brown"),
}
# 1-3px pebbles from the packed-earth stamps (warm brown + a grey stone),
# 2-tone body with a tiny highlight. All offsets fit inside a 3px margin.
DIRT_PEBBLES = (
    ((0, 0, "earth_dark"), (1, 0, "earth_dark"), (1, -1, "tan")),
    ((0, 0, "earth_dark"), (1, 0, "tan")),
    ((0, 0, "earth_dark"), (0, -1, "tan")),
    ((0, 0, "brown"), (1, 0, "brown_mid"), (0, -1, "brown_light")),
    ((0, 0, "brown"), (1, -1, "brown_light")),
    ((0, 0, "stone_dark"), (1, 0, "stone"), (1, -1, "stone_light")),
    ((0, 0, "stone"), (0, -1, "stone_light")),
    ((0, 0, "earth_dark"),),
)
DIRT_SNOW = (
    ((0, 0, "snow"), (1, 0, "snow_shade")),
    ((0, 0, "snow"), (0, 1, "snow_shade")),
    ((0, 0, "snow"),),
)


def _in_margin(x, y, dx=0, dy=0):
    return DIRT_MARGIN <= x + dx <= 15 - DIRT_MARGIN and DIRT_MARGIN <= y + dy <= 15 - DIRT_MARGIN


def _pebble_ok(x, y, stamp):
    return all(_in_margin(x, y, dx, dy) for dx, dy, _ in stamp)


def _stamp(tile, x, y, stamp):
    for dx, dy, c in stamp:
        tile[y + dy, x + dx] = IDX[c]


def _dirt_variant(season, variant):
    """One 16x16 base tile (identity orientation) for `season` and variant 0..5."""
    body = IDX[DIRT_BODY[season]]
    tile = np.full((16, 16), body, int)
    rng = np.random.default_rng(DIRT_SEED * 100 + variant * 10 + (SEASONS.index(season) + 1))
    # Subtle interior grain (1-step palette, never on the 3px edge).
    dark, light = (IDX[n] for n in DIRT_GRAIN[season])
    for y in range(DIRT_MARGIN, 16 - DIRT_MARGIN):
        for x in range(DIRT_MARGIN, 16 - DIRT_MARGIN):
            r = rng.random()
            if r < 0.03:
                tile[y, x] = dark
            elif r < 0.04:
                tile[y, x] = light
    # Variant 0 stays plain (grain only). Others get 1-3 interior pebbles.
    # Prefer the 2-3px stamps so rocks read at 1x; skip the 1px-only stamp as a solo rock.
    n_pebbles = 0 if variant == 0 else [0, 1, 2, 2, 3, 2][variant]
    placed = []
    tries = 0
    while len(placed) < n_pebbles and tries < 80:
        tries += 1
        stamps = DIRT_PEBBLES if n_pebbles > 1 else DIRT_PEBBLES[:-1]
        stamp = stamps[int(rng.integers(0, len(stamps)))]
        x, y = int(rng.integers(0, 16)), int(rng.integers(0, 16))
        if not _pebble_ok(x, y, stamp):
            continue
        cells = [(x + dx, y + dy) for dx, dy, _ in stamp]
        if any(min(abs(cx - px) + abs(cy - py) for px, py in placed) < 4 for cx, cy in cells) if placed else False:
            continue
        _stamp(tile, x, y, stamp)
        placed.extend(cells)
    if season == "fall":
        # Leaf litter, same stamps as the forest dirt, kept inside the margin.
        tile = v5.stamp_interior(tile, v5.LEAVES, 0.05, 77 + variant,
                                 lo=DIRT_MARGIN, hi=15 - DIRT_MARGIN,
                                 ok=lambda v: v == body, wrap=False)
    if season == "winter":
        # Tiny snow flecks + a cap on the top pixel of each pebble; no big patches.
        pebble = {IDX[n] for n in ("earth_dark", "tan", "brown", "brown_mid", "brown_light",
                                   "stone", "stone_dark", "stone_light")}
        peb = [(x, y) for y in range(16) for x in range(16) if tile[y, x] in pebble]
        if peb:
            # snow cap just above the top-most pebble pixel; the rock stays visible
            tx, ty = min(peb, key=lambda p: (p[1], p[0]))
            if ty - 1 >= DIRT_MARGIN:
                tile[ty - 1, tx] = IDX["snow"]
            elif _in_margin(tx, ty):
                tile[ty, tx] = IDX["snow"]
        n_fleck = 0 if variant == 0 else 1
        tries = 0
        while n_fleck > 0 and tries < 40:
            tries += 1
            stamp = DIRT_SNOW[int(rng.integers(0, len(DIRT_SNOW)))]
            x, y = int(rng.integers(0, 16)), int(rng.integers(0, 16))
            if not _pebble_ok(x, y, stamp):
                continue
            if any(tile[y + dy, x + dx] in pebble for dx, dy, _ in stamp):
                continue
            _stamp(tile, x, y, stamp)
            n_fleck -= 1
    # Re-assert the edge is solid body (rotation-safe seams).
    tile[:DIRT_MARGIN, :] = body
    tile[-DIRT_MARGIN:, :] = body
    tile[:, :DIRT_MARGIN] = body
    tile[:, -DIRT_MARGIN:] = body
    return tile


def _d4(tile, i):
    """The 8 dihedral orientations: 0-3 are rotations, 4-7 are those of a horizontal flip."""
    t = np.fliplr(tile) if i >= 4 else tile
    return np.rot90(t, i % 4)


def dirt_atlases():
    """Write farm_dirt_{season}.png: 8 orientation columns x 6 variant rows."""
    tdir = ROOT / "assets/tilesets"
    for season in SEASONS:
        sheet = np.full((DIRT_N * 16, DIRT_ORIENTS * 16), IDX[DIRT_BODY[season]], int)
        for v in range(DIRT_N):
            base = _dirt_variant(season, v)
            for o in range(DIRT_ORIENTS):
                sheet[v * 16:(v + 1) * 16, o * 16:(o + 1) * 16] = _d4(base, o)
        v3.to_rgba(sheet).save(tdir / f"farm_dirt_{season}.png")


def dirt_cell(x, y):
    """Atlas [col, row] = [orientation, variant], seeded and deterministic."""
    variant = int(gm._h(x, y, DIRT_SEED) * DIRT_N) % DIRT_N
    orient = int(gm._h(x, y, DIRT_SEED + 9) * DIRT_ORIENTS) % DIRT_ORIENTS
    return [orient, variant]


def bake(rows, prefabs):
    """same tile choice as grassland_map.render, recorded as atlas coords per layer."""
    L = gm.parse(rows)
    H, W = L["road"].shape
    forest = L["forest"]
    ring = forest.copy()
    for y in range(H):
        for x in range(W):
            if forest[max(0, y - 1):y + 2, max(0, x - 1):x + 2].any():
                ring[y, x] = True
    assert not (ring & L["road"]).any(), "forest must be >= 2 cells from the road"
    layers = {k: [] for k in ("ground", "forest", "meadow", "blend", "tall", "pond")}
    d = gm.GJ["dirt"]
    for y in range(H):
        for x in range(W):
            layers["ground"].append([x, y, *dirt_cell(x, y)])
            if ring[y, x]:
                n = ["grass_a", "grass_a", "grass_a", "grass_b", "grass_c"][int(gm._h(x, y, 9) * 5) % 5]
                layers["forest"].append([x, y, *gm.FJ["full"][n]])
    meadow = L["meadow"]
    mf = ["meadow_a"] * 3 + ["meadow_b", "meadow_c", "meadow_d"]
    plan_m, plan_b = gm.plans(meadow, "meadow"), gm.plans(meadow, "blend")
    for y in range(H):
        for x in range(W):
            if meadow[y, x]:
                if ring[y, x]:
                    layers["blend"].append([x, y, *gm.pick("blend", meadow, x, y, plan_b, mf)])
                else:
                    layers["meadow"].append([x, y, *gm.pick("meadow", meadow, x, y, plan_m, mf)])
    for name, g, fn in (("tall", L["tall"], ["tall_a", "tall_a", "tall_b"]), ("pond", L["pond"], ["water_a", "water_b"])):
        plan = gm.plans(g, name)
        for y in range(H):
            for x in range(W):
                if g[y, x]:
                    layers[name].append([x, y, *gm.pick(name, g, x, y, plan, fn)])
    for name, c0, r0 in prefabs:
        pf = gm.GJ["prefabs"][name]
        for j, rr in enumerate(pf["tiles"]):
            for i, cr in enumerate(rr):
                if cr is None:
                    continue
                x, y = c0 + i, r0 + j
                assert meadow[y, x] and not ring[y, x] and not L["road"][y, x], f"{name} off meadow at {x},{y}"
                layers[pf["kind"]] = [c for c in layers[pf["kind"]] if (c[0], c[1]) != (x, y)]
                layers[pf["kind"]].append([x, y, *cr])
    return layers, ring


def write_farm():
    layers, ring = bake(FARM, PREFABS)
    order = [("ground", "dirt"), ("forest", "forest"), ("meadow", "grassland"),
             ("blend", "grassland"), ("tall", "grassland"), ("pond", "grassland")]
    out = {
        "note": "Baked by tools/art/build_farm_map.py from its ASCII FARM map; painted by "
                "scripts/world/baked_biome_map.gd. Do not hand-edit; change the script and re-run.",
        "size": [len(FARM[0]), len(FARM)],
        "tile": 16,
        "atlases": {"grassland": "res://assets/tilesets/grassland_biome_{season}.png",
                    "forest": "res://assets/tilesets/forest_biome_{season}.png",
                    "dirt": "res://assets/tilesets/farm_dirt_{season}.png"},
        "layers": [{"name": n, "atlas": a, "cells": layers[n]} for n, a in order],
        "rows": FARM,
        "prefabs": [list(p) for p in PREFABS],
        "water": WATER,
        "trees": [{"kind": f"tree_{s}", "pos": [x, y]} for s, x, y in TREES],
        "props": [{"kind": k, "pos": [x, y]} for k, x, y in PROPS],
    }
    (ROOT / "assets/maps/farm_ground.json").write_text(json.dumps(out, separators=(",", ":")))
    return out


def preview(dirn, season="summer"):
    """python composite of the baked map (trees + props) for quick checks."""
    S = gm.Season(season)
    data = json.loads((ROOT / "assets/maps/farm_ground.json").read_text())
    W, H = data["size"]
    img = Image.new("RGBA", (W * 16, H * 16))
    dirt = Image.open(ROOT / f"assets/tilesets/farm_dirt_{season}.png").convert("RGBA")
    def tile(atlas, cr):
        c, r = cr
        if atlas == "dirt":
            return dirt.crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16))
        return S.tile((c, r), forest=atlas == "forest")
    for lay in data["layers"]:
        for x, y, c, r in lay["cells"]:
            img.alpha_composite(tile(lay["atlas"], (c, r)), (x * 16, y * 16))
    wt = Image.open(ROOT / f"assets/sprites/woodland_trees_{season}.png").convert("RGBA")
    meta = json.loads((ROOT / "assets/sprites/woodland_sprites.json").read_text())
    items = []
    for t in data["trees"]:
        x0, y0, w, h = meta["woodland_trees_{season}.png"][t["kind"]]
        sp = wt.crop((x0, y0, x0 + w, y0 + h))
        cx, by = t["pos"]
        gm.shd.apply_shadow(img, S.spr(meta["shadow_use"][t["kind"]]), cx, by)
        items.append((by, sp, cx))
    for p in data["props"]:
        sp = S.spr(p["kind"])
        if sp is None:
            continue
        items.append((p["pos"][1], sp, p["pos"][0]))
    for by, im, cx in sorted(items, key=lambda t: t[0]):
        img.alpha_composite(im, (int(cx - im.width / 2), int(by - im.height)))
    Path(dirn).mkdir(parents=True, exist_ok=True)
    img.save(Path(dirn) / f"farm_py_{season}.png")
    return img


if __name__ == "__main__":
    woodland_sheets()
    dirt_atlases()
    write_farm()
    if "--preview" in sys.argv:
        d = sys.argv[sys.argv.index("--preview") + 1]
        for s in SEASONS:
            preview(d, s)
    print("ok")
