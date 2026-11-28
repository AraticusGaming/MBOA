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



# ------------------------------------------------------------------ farm dirt (256x256 seamless field)
# The 64px packed-earth period grids across the crop field, and flipping 4x4
# blocks of it made straight seams (mirrors break a seamless wrap at the block
# edge). Farm dirt is a new 256x256 (16x16 tile) field from the same approved
# generator (`texture_tiles.packed_earth`), season-treated like the forest dirt,
# then contrast-reduced onto closer palette colours. Place at (x % 16, y % 16).
# No flips, no region offsets, no hand-drawn pixels. Period is 256px: the farm
# is 640x368, so the pattern does not repeat inside the fenced field.

DIRT_PX = 256
DIRT_TILES = DIRT_PX // 16  # 16
DIRT_SEED = 23  # not the forest 64px seed, so the farm is not a copy of the path
# High-contrast blotch colours -> closer palette neighbours. Applied after the
# season pass so winter snow and fall leaf speckles stay.
DIRT_CALM = {
    "spring": {"earth_light": "brown_light", "earth_dark": "brown_mid", "tan": "brown_light"},
    "summer": {"earth_light": "brown_light", "earth_dark": "brown_mid", "tan": "brown_light"},
    "fall":   {"earth_light": "brown_light", "earth_dark": "brown_mid", "tan": "brown_light"},
    "winter": {"brown": "brown_mid"},
}


def _dirt_idx(season):
    """256x256 palette-index field, periodic, same look as forest packed earth."""
    # Area is 16x the 64px field: scale pebbles and cracks so the density matches.
    f = tt.packed_earth(DIRT_PX, DIRT_PX, seed=DIRT_SEED, n_pebbles=32, n_cracks=16)
    if season == "fall":
        f = v5.stamp_interior(f, v5.LEAVES, 0.03, 77,
                              ok=lambda v: v in (IDX["earth"], IDX["earth_light"]), wrap=True)
    if season == "winter":
        snow = f == IDX["earth_light"]
        g = snow.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            g |= np.roll(np.roll(snow, dy, 0), dx, 1)
        snow = g
        for cells in v5._components_wrap(snow):
            if len(cells) < 12:
                for y, x in cells:
                    snow[y, x] = False
        f = sa.remap(f, v5.DIRT_MAP["winter"])
        f[(f == IDX["snow"]) & ~snow] = IDX["brown_mid"]
        stone = np.isin(f, [IDX["stone_light"], IDX["stone_dark"], IDX["stone"]])
        f[snow & ~stone] = IDX["snow"]
        edge = snow & ~(np.roll(snow, 1, 0) & np.roll(snow, -1, 0) & np.roll(snow, 1, 1) & np.roll(snow, -1, 1))
        f[edge & ~stone] = IDX["snow_shade"]
    for src, dst in DIRT_CALM[season].items():
        f[f == IDX[src]] = IDX[dst]
    return f


def dirt_atlases():
    """Write farm_dirt_{season}.png (256x256, 16x16 tiles, seamless)."""
    tdir = ROOT / "assets/tilesets"
    for season in SEASONS:
        v3.to_rgba(_dirt_idx(season)).save(tdir / f"farm_dirt_{season}.png")


def dirt_cell(x, y):
    """Atlas [col, row] in farm_dirt_*.png: the 16x16 period, no flips."""
    return [x % DIRT_TILES, y % DIRT_TILES]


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
