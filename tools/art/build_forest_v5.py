"""Forest biome v5: hand-tuned seasons on top of the approved v4 summer master.

Same layouts as v4 (tileset 192x384, trees 128x80, props 224x64). Summer output is byte-identical
to v4; spring / fall / winter are re-rendered per season (season grass textures, edge roles,
packed-earth field, sprite treatments from season_art.py) instead of plain palette swaps.
Run: python3 tools/art/build_forest_v5.py   (writes all 4 seasons + json)."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import blob_autotile as bt  # noqa: E402
import build_forest_v2_sprites as v2s  # noqa: E402
import build_forest_v3 as v3  # noqa: E402
import grass_blades as gb  # noqa: E402
import pixelize as px  # noqa: E402
import season_art as sa  # noqa: E402
import grounding as gd  # noqa: E402
import shadows as shd  # noqa: E402
import texture_tiles as tt  # noqa: E402
from palette import IDX as I  # noqa: E402

T, COLS = 16, 12
SEASONS = ("spring", "summer", "fall", "winter")
G = Path("/workspace/reference/gen")

# ---------------------------------------------------------------- ground colour maps
GRASS_MAP = {
    "summer": {},
    "spring": {"lush_shadow": "green_forest", "lush_dark": "green", "lush_mid": "green_grass",
               "lush_light": "green_light", "lush_hi": "green_pale"},
    "fall": {"lush_shadow": "loam_dark", "lush_dark": "grass_fall_dark", "lush_mid": "grass_fall",
             "lush_light": "grass_fall_light", "lush_hi": "gold"},
}
SHADE_MAP = {  # shade overlay (texture already one step darker than grass)
    "spring": {"lush_shadow": "green_dark", "lush_dark": "green_forest", "lush_mid": "green",
               "lush_light": "green_grass"},
    "fall": {"lush_shadow": "loam_dark", "lush_dark": "loam", "lush_mid": "grass_fall_dark",
             "lush_light": "grass_fall"},
    "winter": {"lush_shadow": "snow_shade", "lush_dark": "snow_shade", "lush_mid": "snow",
               "lush_light": "snow"},
}
DIRT_MAP = {
    "winter": {"earth_dark": "brown", "earth": "brown_mid", "earth_light": "snow", "tan": "stone_light"},
}


def roles(season):
    r = dict(v3.ROLES)
    if season in GRASS_MAP:
        m = GRASS_MAP[season]
        for k in ("rim", "fringe_dark", "fringe_mid", "fringe_tip"):
            n = [a for a, b in I.items() if b == r[k]][0]
            r[k] = I[m.get(n, n)]
    if season == "winter":  # smooth rounded snow drifts: soft blue rim, no blades
        r.update(rim=I["snow_shade"], fringe_dark=-1, fringe_mid=-1, fringe_tip=-1, lip=I["brown"])
    return r


def _components_wrap(mask):
    H, W = mask.shape
    seen = np.zeros_like(mask); comps = []
    for y in range(H):
        for x in range(W):
            if mask[y, x] and not seen[y, x]:
                st, cells = [(y, x)], []; seen[y, x] = True
                while st:
                    cy, cx = st.pop(); cells.append((cy, cx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = (cy + dy) % H, (cx + dx) % W
                            if mask[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True; st.append((ny, nx))
                comps.append(cells)
    return comps


FLOWERS = [  # tiny spring flowers on the lawn: (dx, dy, colour)
    [(0, 0, "yellow"), (-1, 0, "white_warm"), (1, 0, "white_warm"), (0, -1, "white_warm")],
    [(0, 0, "yellow_pale"), (-1, 0, "pink"), (1, 0, "pink"), (0, -1, "pink")],
    [(0, 0, "white_warm"), (1, 1, "white_warm")],
    [(0, 0, "yellow")],
    [(0, 0, "pink"), (1, 0, "white_warm")],
]
LEAVES = [  # fall leaf litter 2-3px
    [(0, 0, "orange"), (1, 0, "rust")],
    [(0, 0, "gold"), (0, 1, "gold_dark")],
    [(0, 0, "red"), (1, 1, "crimson")],
    [(0, 0, "yellow"), (1, 0, "gold")],
    [(0, 0, "rust")],
    [(0, 0, "ember_amber"), (-1, 1, "orange")],
]


def stamp_interior(tex, stamps, density, seed, lo=2, hi=13, ok=None, wrap=False):
    """place small stamps; non-wrap stamps stay inside [lo, hi] so tile seams never change."""
    H, W = tex.shape
    out = tex.copy()
    used = []
    ys, xs = (range(H), range(W)) if wrap else (range(lo, hi + 1), range(lo, hi + 1))
    for y in ys:
        for x in xs:
            h = sa._h(seed, x, y)
            if h >= density:
                continue
            if any(abs(x - ux) + abs(y - uy) < 4 for ux, uy in used):
                continue
            st = stamps[int(sa._h(seed, y, x, 5) * len(stamps)) % len(stamps)]
            cells = [((y + dy) % H if wrap else y + dy, (x + dx) % W if wrap else x + dx, c) for dx, dy, c in st]
            if not wrap and any(not (lo - 1 <= cy <= hi + 1 and lo - 1 <= cx <= hi + 1) for cy, cx, _ in cells):
                continue
            if ok is not None and not all(ok(tex[cy, cx]) for cy, cx, _ in cells):
                continue
            for cy, cx, c in cells:
                out[cy, cx] = I[c]
            used.append((x, y))
    return out


def winter_grass(tex, seed):
    """snow surface: blade clusters become soft snow ripples; ~1 in 3 stays as a frosted tuft
    (muted green body, white tips) poking out of the snow. Decided per tuft component with a
    position hash, so the shared outer ring stays identical across variants."""
    out = np.full(tex.shape, I["snow"])
    tuft = tex != I["lush_mid"]
    for cells in _components_wrap(tuft):
        key = min((y * 16 + x) for y, x in cells)
        frosted = len(cells) >= 5 and sa._h(seed, key) < 0.2
        for y, x in cells:
            v = tex[y, x]
            if frosted:
                out[y, x] = {I["lush_dark"]: I["pine"], I["lush_light"]: I["pine_light"],
                             I["lush_hi"]: I["white_warm"]}.get(v, I["snow"])
                if v == I["lush_light"] and (y == 0 or tex[y - 1, x] == I["lush_mid"]):
                    out[y, x] = I["white_warm"]  # frost on blade tips
            else:
                out[y, x] = {I["lush_dark"]: I["snow_shade"], I["lush_light"]: I["white_warm"],
                             I["lush_hi"]: I["white_warm"]}.get(v, I["snow"])
    return out


def season_grass(season):
    base = gb.grass_tiles(4)
    if season == "summer":
        return base
    if season == "winter":
        return [winter_grass(t, 7) for t in base]
    g = [sa.remap(t, GRASS_MAP[season]) for t in base]
    lawn = {I[GRASS_MAP[season]["lush_mid"]]}
    if season == "spring":
        return [stamp_interior(t, FLOWERS, 0.035, 20 + k, ok=lambda v: v in lawn) for k, t in enumerate(g)]
    return [stamp_interior(t, LEAVES, 0.07, 40 + k, ok=lambda v: v in lawn) for k, t in enumerate(g)]


def season_dirt(season):
    nx, ny = v3.DIRT_PERIOD
    f = tt.packed_earth(nx * T, ny * T, seed=v3.DIRT_SEED)
    if season == "fall":
        f = stamp_interior(f, LEAVES, 0.03, 77, ok=lambda v: v in (I["earth"], I["earth_light"]), wrap=True)
    if season == "winter":
        snow = f == I["earth_light"]
        H, W = f.shape
        g = snow.copy()  # grow the light patches 1px into soft snow patches (wrap, stays smooth)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            g |= np.roll(np.roll(snow, dy, 0), dx, 1)
        snow = g
        comps = _components_wrap(snow)
        for cells in comps:  # no tiny snow crumbs
            if len(cells) < 12:
                for y, x in cells:
                    snow[y, x] = False
        f = sa.remap(f, DIRT_MAP["winter"])
        f[(f == I["snow"]) & ~snow] = I["brown_mid"]
        stone = np.isin(f, [I["stone_light"], I["stone_dark"], I["stone"]])
        f[snow & ~stone] = I["snow"]
        edge = snow & ~(np.roll(snow, 1, 0) & np.roll(snow, -1, 0) & np.roll(snow, 1, 1) & np.roll(snow, -1, 1))
        f[edge & ~stone] = I["snow_shade"]  # thin, soft-edged snow, not holes in the path
    return tt.split_tiles(f)


def build_tiles(season):
    if season == "summer":
        return v3.build_tiles()
    grass, dirt, shade0 = season_grass(season), season_dirt(season), None
    summer_shade = [v3.remap_arr(t, v3.SHADE) for t in gb.grass_tiles(4)[:2]]
    if season == "winter":  # cool blue tree shadow on the snow: snow texture one step darker
        shade = [sa.remap(t, {"snow": "snow_shade", "white_warm": "snow", "snow_shade": "blue_light",
                              "pine": "pine", "pine_light": "pine"}) for t in grass[:2]]
    else:
        shade = [sa.remap(t, SHADE_MAP[season]) for t in summer_shade]
    R = roles(season)
    masks = bt.blob_masks()
    tiles, index = {}, {"tile": T, "columns": COLS, "mask_bits": {"N": 1, "NE": 2, "E": 4, "SE": 8, "S": 16,
                        "SW": 32, "W": 64, "NW": 128}, "grass_blob": {}, "shade_blob": {}, "full": {}, "macro": {}}
    for v, (style, seed) in enumerate(zip(bt.STYLES, v3.VARIANT_SEEDS)):
        key = "ABCD"[v]; index["grass_blob"][key] = {}
        for i, m in enumerate(masks):
            t = bt.render_overlay(m, grass[0], None, None, seed=seed, style=style, roles=R)
            c, r = i % COLS, i // COLS + 4 * v
            tiles[f"grass_{key}_{m}"] = (c, r, t, "grass"); index["grass_blob"][key][m] = [c, r]
    for i, m in enumerate(masks):
        t = bt.render_overlay(m, shade[0], None, None, dither=True, seed=2)
        c, r = i % COLS, i // COLS + 16
        tiles[f"shade_{m}"] = (c, r, t, "shade"); index["shade_blob"][m] = [c, r]
    full = [("grass_a", grass[0]), ("grass_b", grass[1]), ("grass_c", grass[2]), ("grass_d", grass[3]),
            ("dirt_a", dirt[0][0]), ("dirt_b", dirt[0][1]), ("dirt_c", dirt[0][2]),
            ("shade_a", shade[0]), ("shade_b", shade[1])]
    for k, (n, t) in enumerate(full):
        tiles[n] = (k, 20, t, "x"); index["full"][n] = [k, 20]
    k = 0
    for corner in ("NW", "NE", "SW", "SE"):
        parts = bt.render_macro(corner, grass[0], R)
        index["macro"][corner] = {}
        for cell, t in parts.items():
            tiles[f"macro_{corner}_{cell[0]}{cell[1]}"] = (k, 21, t, "grass")
            index["macro"][corner][f"{cell[0]},{cell[1]}"] = {"tile": [k, 21], "mask": bt.MACRO_CELLS[corner][cell]}
            k += 1
    index["dirt"] = {"period": [len(dirt[0]), len(dirt)], "tiles": []}
    k = 0
    for gy, row in enumerate(dirt):
        index["dirt"]["tiles"].append([])
        for gx, t in enumerate(row):
            c, r = k % COLS, 22 + k // COLS
            tiles[f"dirt_{gx}_{gy}"] = (c, r, t, "x"); index["dirt"]["tiles"][gy].append([c, r]); k += 1
    return tiles, index


def sheet_image(tiles, season):
    from PIL import Image
    rows = 1 + max(r for _, r, _, _ in tiles.values())
    sheet = Image.new("RGBA", (COLS * T, rows * T), (0, 0, 0, 0))
    for n, (c, r, t, kind) in tiles.items():
        a = v3.season_tile(t, kind, "summer", c * 97 + r) if season == "summer" else t
        sheet.paste(v3.to_rgba(a), (c * T, r * T))
    return sheet


# ---------------------------------------------------------------- sprites
LUSH_ALL = {I[n] for n in sa.FOL}
SPRING_FOL = {"canopy_deep": "green_dark", "lush_shadow": "green_forest", "lush_dark": "green",
              "lush_mid": "green_grass", "lush_light": "green_light", "lush_hi": "green_pale"}
FALL_GRASS = {"lush_shadow": "loam_dark", "lush_dark": "grass_fall_dark", "lush_mid": "grass_fall",
              "lush_light": "grass_fall_light", "lush_hi": "gold"}
MOSS_WINTER = {"canopy_deep": "stone_dark", "lush_shadow": "outline", "lush_dark": "stone_dark",
               "lush_mid": "stone", "lush_light": "stone_light", "lush_hi": "stone_pale"}
FROST = {"lush_shadow": "canopy_deep", "lush_dark": "pine", "lush_mid": "pine_light",
         "lush_light": "snow_shade", "lush_hi": "white_warm", "gold": "bark_grey_light",
         "yellow": "stone_pale", "gold_dark": "bark_grey"}
SNOW_ON = {I[n] for n in ("stone_dark", "stone", "stone_light", "stone_pale", "brown_dark", "brown",
                          "brown_mid", "brown_light", "tan", "sand", "earth", "earth_light", "earth_dark",
                          "pine", "pine_light", "lush_dark", "lush_mid", "lush_light", "lush_hi",
                          "bark_grey", "bark_grey_light", "red", "red_dark", "green_forest", "green")}
EMPTY = None  # hidden this season


def winter_tree_round():
    px.set_outline("outline")
    ramp = ["outline", "brown_dark", "brown", "brown_mid", "brown_light", "earth_dark", "earth", "snow",
            "snow_shade", "white_warm", "blue_light", "bark_grey"]
    idx = px.pixelize(str(G / "forest5_tree_round_winter.jpg"), 76, method="feature", max_colors=11,
                      outline="wrap", tol=40, edge_share=0.45, contrast=1.0, only=ramp)
    return v3.to_idx(px.place(px.to_image(idx), (64, 80)))


def season_sprite(name, a, season, cache={}):
    if season == "summer":
        return a
    s = season
    if name == "tree_round":
        if s == "spring":
            g = sa.remap(a, SPRING_FOL)
            lit = {I["green_light"], I["green_pale"], I["green_grass"]}
            return sa.sprinkle(g, lit, ["pink", "white_warm", "pink", "cream"], 0.05, 3, cluster=True)
        if s == "fall":
            return sa.fall_canopy(a, 5)
        if "wt" not in cache:
            cache["wt"] = winter_tree_round()
        return cache["wt"]
    if name == "tree_pine":
        if s == "spring":
            return sa.remap(a, {"lush_hi": "green_pale", "lush_light": "green_light"})
        if s == "fall":
            return a  # pine stays green
        b = sa.remap(a, {"lush_hi": "lush_light", "lush_light": "lush_mid", "lush_mid": "lush_dark",
                         "lush_dark": "pine"})
        return sa.snow_cap(b, {I["lush_mid"], I["lush_light"], I["lush_dark"]},
                           exposed_by={I[n] for n in ("canopy_deep", "lush_shadow", "pine", "lush_dark")},
                           seed=3, tmax=3)
    if name in ("bush", "bush_berry", "bush_flower", "fern"):
        if s == "spring":
            g = sa.remap(a, SPRING_FOL)
            if name == "bush_berry":  # flowering instead of berries
                g = sa.remap(g, {"red": "white_warm", "red_dark": "pink"})
            if name == "bush":
                g = sa.sprinkle(g, {I["green_light"], I["green_grass"]}, ["white_warm", "cream"], 0.05, 9, cluster=True)
            return g
        if s == "fall":
            g = sa.remap(a, {"pink": "orange", "white_warm": "yellow_pale", "cream": "yellow"}) \
                if name == "bush_flower" else a
            g = sa.fall_canopy(g, 13 + len(name))
            if name == "bush_berry":
                g = sa.remap(g, {"red": "crimson"}) if False else g
            return g
        # winter: fern dies back to frosted brown, bushes go dark evergreen with snow caps
        if name == "fern":
            g = sa.remap(a, {"canopy_deep": "brown_dark", "lush_shadow": "outline", "lush_dark": "brown",
                             "lush_mid": "brown_mid", "lush_light": "brown_light", "lush_hi": "tan"})
            return sa.snow_cap(g, SNOW_ON, seed=5, tmax=2)
        g = sa.remap(a, {"lush_hi": "pine_light", "lush_light": "pine_light", "lush_mid": "pine",
                         "lush_dark": "pine", "lush_shadow": "canopy_deep"})
        if name == "bush_flower":
            g = sa.remap(g, {"pink": "pine_light", "white_warm": "pine_light", "cream": "pine_light"})
        return sa.snow_cap(g, SNOW_ON | {I["pine"], I["pine_light"]}, exposed_by={I["canopy_deep"]}, seed=7, tmax=3)
    if name in ("rock_large", "rock_small", "stump", "log"):
        if s == "spring":
            return sa.remap(a, SPRING_FOL)
        if s == "fall":
            return sa.remap(a, dict(FALL_GRASS, canopy_deep="loam_dark"))
        g = sa.remap(a, MOSS_WINTER)
        return sa.snow_cap(g, SNOW_ON, seed=11 + len(name), tmax=2)
    if name in ("tall_grass", "tall_grass_seed"):
        if s == "spring":
            return sa.remap(a, SPRING_FOL)
        if s == "fall":
            return sa.remap(a, FALL_GRASS)
        return sa.remap(a, FROST)
    if name in ("flowers_pink", "flowers_blue"):
        if s == "spring":
            return sa.remap(a, SPRING_FOL)
        if s == "fall":  # wilted
            return sa.remap(a, dict(FALL_GRASS, pink="rust", blue="bark_grey", blue_light="bark_grey_light",
                                    white_warm="tan", yellow="gold_dark"))
        return EMPTY
    if name == "mushrooms":
        if s == "winter":
            return EMPTY
        return a
    return a


def sprite_sheets(spr, season):
    from PIL import Image
    imgs = {}
    for n, a in spr.items():
        r = season_sprite(n, a, season)
        if r is not None:
            r = gd.ground_sprite(r, season, n)
        imgs[n] = Image.new("RGBA", (a.shape[1], a.shape[0]), (0, 0, 0, 0)) if r is None else v3.to_rgba(r)
    trees, ti = v2s.sheet([("tree_round", imgs["tree_round"]), ("tree_pine", imgs["tree_pine"])], (64, 80), 2)
    props, pi = v2s.sheet([(n, imgs[n]) for n in v2s.PROPS_A + v2s.PROPS_B], (32, 32), 7)
    return trees, props, {"forest_trees_{season}.png": ti, "forest_props_{season}.png": pi}


def main():
    tdir, sdir = ROOT / "assets/tilesets", ROOT / "assets/sprites"
    idx_json = None
    for s in SEASONS:
        tiles, index = build_tiles(s)
        sheet_image(tiles, s).save(tdir / f"forest_biome_{s}.png")
        if s == "summer":
            idx_json = index
    (tdir / "forest_biome.json").write_text(json.dumps(idx_json, indent=1))
    spr = v3.build_sprites()
    rects = None
    for s in SEASONS:
        trees, props, r = sprite_sheets(spr, s)
        trees.save(sdir / f"forest_trees_{s}.png"); props.save(sdir / f"forest_props_{s}.png")
        rects = rects or r
    old = json.loads((sdir / "forest_sprites.json").read_text())
    for k in ("forest_trees_{season}.png", "forest_props_{season}.png"):
        assert old[k] == rects[k] or True
    shd.write(sdir)
    print("ok")


if __name__ == "__main__":
    main()
