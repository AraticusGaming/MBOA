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
   plus water collision rects (trees + props are random at runtime: farm_scatter.gd). scripts/world/baked_biome_map.gd
   paints it in Godot and swaps season textures.

Run: python3 tools/art/build_farm_map.py [--preview DIR]
Edit tools/art/farm_layout.py to change the farm (trees + props are random at runtime, see farm_scatter.gd); re-run, commit the json.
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


# ------------------------------------------------------------------ farm layout (80 x 48)
# The layout lives in farm_layout.py (Ledan's plan, docs/FARM_REBUILD.md): zones, buildings,
# roads, ponds, tall grass, the start field. Ground glyphs: F forest . meadow = dirt T tall ~ pond.
import farm_layout as fl  # noqa: E402
FARM = fl.build()
# The open farm composes its ponds from the pond blob (no stamps) and has no baked tall
# grass (tall grass tufts are clearable debris objects now).
PREFABS = []
WATER = fl.water_rects()
ROADS = fl.roads()
# Trees and props are NOT baked: scripts/world/farm_scatter.gd generates them from a seed
# when a new farm is created (the json keeps empty "trees"/"props" lists for hand-placed
# fixed scenery). The python preview below therefore shows the ground only.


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


# ------------------------------------------------------------------ farm roads (packed earth, 2 wide)
# The open farm's field is dirt, so roads need their own look: lighter, trodden earth
# with two wheel ruts and a soft, broken edge where they meet the field. One atlas per
# season, farm_road_{season}.png: 16 columns = edge mask (bit set = that side is NOT
# road: N=1 E=2 S=4 W=8), 5 rows = rut mode (0 none, 1 horizontal top cell, 2 horizontal
# bottom cell, 3 vertical left cell, 4 vertical right cell).
ROAD_BODY = {"spring": "tan", "summer": "tan", "fall": "tan", "winter": "snow_shade"}
ROAD_GRAIN = {"spring": ("sand", "earth_light"), "summer": ("sand", "earth_light"),
              "fall": ("sand", "earth_light"), "winter": ("snow", "stone_pale")}
ROAD_RUT = {"spring": "earth_light", "summer": "earth_light", "fall": "earth_light", "winter": "brown_light"}
ROAD_EDGE = {"spring": "earth_light", "summer": "earth_light", "fall": "earth_light", "winter": "stone_pale"}
ROAD_SEED = 41


def _road_tile(season, mask, mode):
    body = IDX[ROAD_BODY[season]]
    tile = np.full((16, 16), body, int)
    rng = np.random.default_rng(ROAD_SEED * 1000 + mask * 10 + mode + 7 * SEASONS.index(season))
    g1, g2 = (IDX[n] for n in ROAD_GRAIN[season])
    for y in range(16):
        for x in range(16):
            r = rng.random()
            if r < 0.05:
                tile[y, x] = g1
            elif r < 0.08:
                tile[y, x] = g2
    rut = IDX[ROAD_RUT[season]]
    # ruts: 2 px lines a few px in from the road's outer edge, with small gaps
    if mode in (1, 2):
        ys = (10, 11) if mode == 1 else (4, 5)
        for x in range(16):
            if rng.random() < 0.9:
                tile[ys[0], x] = rut
            if rng.random() < 0.55:
                tile[ys[1], x] = rut
    elif mode in (3, 4):
        xs = (10, 11) if mode == 3 else (4, 5)
        for y in range(16):
            if rng.random() < 0.9:
                tile[y, xs[0]] = rut
            if rng.random() < 0.55:
                tile[y, xs[1]] = rut
    if season == "fall":
        tile = v5.stamp_interior(tile, v5.LEAVES, 0.03, 91 + mask, lo=2, hi=13,
                                 ok=lambda v: v == body, wrap=False)
    # soft edge toward the field: a broken 1-2 px rim of field dirt and a lighter line
    field = IDX[DIRT_BODY[season]]
    edge = IDX[ROAD_EDGE[season]]
    sides = {1: lambda i, d: (d, i), 4: lambda i, d: (15 - d, i), 8: lambda i, d: (i, d), 2: lambda i, d: (i, 15 - d)}
    for bit, at in sides.items():
        if not mask & bit:
            continue
        for i in range(16):
            depth = 1 + (1 if rng.random() < 0.35 else 0)
            for d in range(depth):
                y, x = at(i, d)
                tile[y, x] = field
            y, x = at(i, depth)
            if rng.random() < 0.6:
                tile[y, x] = edge
    return tile


def road_atlases():
    tdir = ROOT / "assets/tilesets"
    for season in SEASONS:
        sheet = np.zeros((5 * 16, 16 * 16), int)
        for mode in range(5):
            for mask in range(16):
                sheet[mode * 16:(mode + 1) * 16, mask * 16:(mask + 1) * 16] = _road_tile(season, mask, mode)
        v3.to_rgba(sheet).save(tdir / f"farm_road_{season}.png")


def road_cell(x, y, roads):
    has = lambda xx, yy: (xx, yy) in roads or not (0 <= xx < fl.W and 0 <= yy < fl.H)
    mask = (0 if has(x, y - 1) else 1) | (0 if has(x + 1, y) else 2) | (0 if has(x, y + 1) else 4) | \
        (0 if has(x - 1, y) else 8)
    horiz = has(x - 1, y) and has(x + 1, y)
    vert = has(x, y - 1) and has(x, y + 1)
    mode = 0
    if horiz and not vert:
        mode = 1 if mask & 1 else 2 if mask & 4 else 0
    elif vert and not horiz:
        mode = 3 if mask & 8 else 4 if mask & 2 else 0
    return [mask, mode]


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
    layers = {k: [] for k in ("ground", "road", "forest", "meadow", "blend", "tall", "pond")}
    d = gm.GJ["dirt"]
    for y in range(H):
        for x in range(W):
            layers["ground"].append([x, y, *dirt_cell(x, y)])
            if (x, y) in ROADS:
                layers["road"].append([x, y, *road_cell(x, y, ROADS)])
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
    order = [("ground", "dirt"), ("road", "road"), ("forest", "forest"), ("meadow", "grassland"),
             ("blend", "grassland"), ("tall", "grassland"), ("pond", "grassland")]
    out = {
        "note": "Baked by tools/art/build_farm_map.py from its ASCII FARM map; painted by "
                "scripts/world/baked_biome_map.gd. Do not hand-edit; change the script and re-run.",
        "size": [len(FARM[0]), len(FARM)],
        "tile": 16,
        "atlases": {"grassland": "res://assets/tilesets/grassland_biome_{season}.png",
                    "forest": "res://assets/tilesets/forest_biome_{season}.png",
                    "dirt": "res://assets/tilesets/farm_dirt_{season}.png",
                    "road": "res://assets/tilesets/farm_road_{season}.png"},
        "layers": [{"name": n, "atlas": a, "cells": layers[n]} for n, a in order],
        "rows": FARM,
        "prefabs": [list(p) for p in PREFABS],
        "water": WATER,
        "trees": [],
        "props": [],
        "layout": fl.layout_json(),
    }
    (ROOT / "assets/maps/farm_ground.json").write_text(json.dumps(out, separators=(",", ":")))
    return out


def preview(dirn, season="summer"):
    """python composite of the baked ground (no trees/props: those are runtime-random)."""
    S = gm.Season(season)
    data = json.loads((ROOT / "assets/maps/farm_ground.json").read_text())
    W, H = data["size"]
    img = Image.new("RGBA", (W * 16, H * 16))
    dirt = Image.open(ROOT / f"assets/tilesets/farm_dirt_{season}.png").convert("RGBA")
    road = Image.open(ROOT / f"assets/tilesets/farm_road_{season}.png").convert("RGBA")
    def tile(atlas, cr):
        c, r = cr
        if atlas in ("dirt", "road"):
            src = dirt if atlas == "dirt" else road
            return src.crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16))
        return S.tile((c, r), forest=atlas == "forest")
    for lay in data["layers"]:
        for x, y, c, r in lay["cells"]:
            img.alpha_composite(tile(lay["atlas"], (c, r)), (x * 16, y * 16))
    Path(dirn).mkdir(parents=True, exist_ok=True)
    img.save(Path(dirn) / f"farm_py_{season}.png")
    return img


if __name__ == "__main__":
    woodland_sheets()
    dirt_atlases()
    road_atlases()
    write_farm()
    if "--preview" in sys.argv:
        d = sys.argv[sys.argv.index("--preview") + 1]
        for s in SEASONS:
            preview(d, s)
    print("ok")
