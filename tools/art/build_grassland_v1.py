"""Grassland (meadow plains) biome v1 - same pipeline and conventions as the forest (v5-v7).

Writes (assets/):
  tilesets/grassland_biome_{season}.png (192x528) + tilesets/grassland_biome.json (layout)
  sprites/grassland_trees_{season}.png (64x80), sprites/grassland_props_{season}.png (128x64)
  sprites/grassland_sprites.json (rects + shadow mapping; soft shadows reuse forest_shadows.png)
Run: python3 tools/art/build_grassland_v1.py

Tileset layout (16px, 12 columns, 33 rows):
  rows 0-15  meadow-over-dirt blob, 4 edge variants A,B (waves) C,D (bulges), 47 tiles each
  rows 16-19 tall-grass-over-meadow blob (47)
  rows 20-23 meadow-over-FOREST-grass blob (47): the forest <-> meadow blend (see docs)
  rows 24-27 pond blob (47): water + sand shore, drawn over meadow
  row 28     full: meadow A-D | tall A,B | water A,B | sand
  row 29     macro big-radius meadow corners, 3 tiles each: NW, NE, SW, SE
  rows 30-31 packed-earth road atlas: 4x4 period, the SAME field as the forest path (x%4, y%4)
  row 32     pond macro big-radius corners (NW, NE, SW, SE x3) -> round ponds
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import blob_autotile as bt  # noqa: E402
import build_forest_v2_sprites as v2s  # noqa: E402
import build_forest_v3 as v3  # noqa: E402
import build_forest_v5 as v5  # noqa: E402
import grounding as gd  # noqa: E402
import meadow_blades as mb  # noqa: E402
import pixelize as px  # noqa: E402
import season_art as sa  # noqa: E402
import shadows as shd  # noqa: E402
from palette import IDX as I  # noqa: E402

T, COLS = 16, 12
SEASONS = ("spring", "summer", "fall", "winter")
G = Path("/workspace/reference/gen")
VARIANT_SEEDS = (1, 3, 5, 7)
POND_SEED, TALL_SEED, EDGE_SEED = 9, 4, 6
SHORE = 3.0  # px of sand between the meadow edge and the water

# ------------------------------------------------------------------ season colour maps
MEADOW_MAP = {
    "summer": {},
    "spring": {"lush_dark": "green_forest", "meadow_dark": "green", "meadow_mid": "green_grass",
               "meadow_light": "green_light", "meadow_hi": "green_pale"},
    "fall": {"lush_dark": "loam_dark", "meadow_dark": "grass_fall_dark", "meadow_mid": "grass_fall",
             "meadow_light": "grass_fall_light", "meadow_hi": "yellow_pale"},
}
TALL_MAP = {
    "summer": {},
    "spring": MEADOW_MAP["spring"],
    "fall": {"lush_dark": "loam_dark", "meadow_dark": "grass_fall_dark", "meadow_mid": "grass_fall",
             "meadow_light": "gold", "meadow_hi": "yellow_pale"},
    "winter": {"lush_dark": "snow_shade", "meadow_dark": "tan", "meadow_mid": "sand",
               "meadow_light": "cream", "meadow_hi": "white_warm", "tan": "white_warm"},
}
POND_MAP = {
    "winter": {"water_deep": "blue_light", "water": "snow_shade", "water_light": "snow",
               "white_warm": "white_warm", "sand": "snow", "tan": "snow_shade", "cream": "white_warm"},
}


def remap(a, m):
    return sa.remap(a, m) if m else a.copy()


def meadow_winter(tex, seed):
    """snow over the meadow: blade clusters -> soft ripples, ~1 in 4 stays as a frosted tuft."""
    out = np.full(tex.shape, I["snow"])
    tuft = tex != I["meadow_mid"]
    for cells in v5._components_wrap(tuft):
        key = min(y * 16 + x for y, x in cells)
        frosted = len(cells) >= 6 and sa._h(seed, key) < 0.12
        for y, x in cells:
            v = tex[y, x]
            if frosted:
                out[y, x] = {I["meadow_dark"]: I["bark_grey"], I["meadow_light"]: I["bark_grey_light"],
                             I["meadow_hi"]: I["white_warm"]}.get(v, I["snow"])
            else:
                out[y, x] = {I["meadow_dark"]: I["snow_shade"], I["meadow_light"]: I["white_warm"],
                             I["meadow_hi"]: I["white_warm"]}.get(v, I["snow"])
    return out


def meadow_tex(season):
    base = mb.meadow_tiles(4)
    if season == "summer":
        return base
    if season == "winter":
        return [meadow_winter(t, 7) for t in base]
    g = [remap(t, MEADOW_MAP[season]) for t in base]
    lawn = {I[MEADOW_MAP[season]["meadow_mid"]]}
    if season == "spring":  # meadow blooms: denser than the forest lawn
        return [v5.stamp_interior(t, v5.FLOWERS, 0.06, 30 + k, ok=lambda v: v in lawn) for k, t in enumerate(g)]
    return [v5.stamp_interior(t, v5.LEAVES[:4], 0.025, 50 + k, ok=lambda v: v in lawn) for k, t in enumerate(g)]


def tall_tex(season):
    base = mb.tall_tiles(2)
    if season == "winter":
        out = []
        for t in base:
            a = remap(t, TALL_MAP["winter"])
            # snow settles between the stalks
            a[t == I["lush_dark"]] = I["snow"]
            out.append(a)
        return out
    return [remap(t, TALL_MAP[season]) for t in base]


def meadow_roles(season):
    if season == "winter":
        return dict(rim=I["snow_shade"], fringe_dark=-1, fringe_mid=-1, fringe_tip=-1, lip=I["brown"])
    m = MEADOW_MAP[season]
    c = lambda n: I[m.get(n, n)]
    return dict(rim=c("meadow_dark"), fringe_dark=c("meadow_dark"), fringe_mid=c("meadow_mid"),
                fringe_tip=c("meadow_light"), lip=I["earth_dark"])


def tall_roles(season):
    m = TALL_MAP[season]
    c = lambda n: I[m.get(n, n)]
    if season == "winter":  # dry stalks poke up, no dark lip on snow
        return dict(rim=I["snow_shade"], fringe_dark=-1, fringe_mid=I["tan"],
                    fringe_tip=I["cream"], lip=None)
    return dict(rim=c("lush_dark"), fringe_dark=c("meadow_dark"), fringe_mid=c("meadow_light"),
                fringe_tip=c("meadow_hi"), lip=c("meadow_dark"))


def edge_roles(season):
    """meadow over forest grass: soft rim (meadow_dark ~= forest lush_mid), blades, no lip."""
    if season == "winter":
        return dict(rim=I["snow"], fringe_dark=-1, fringe_mid=-1, fringe_tip=-1, lip=None)
    r = meadow_roles(season)
    r["lip"] = None
    return r


def pond_region(fshore, w, h, key, season, sand, water):
    """sand shore (meadow edge) + water inset SHORE px; wet sand line at the waterline."""
    m = POND_MAP.get(season, {})
    grass_edge = meadow_roles(season)["rim"] if season != "winter" else I["snow_shade"]
    shore = bt.render_fn(fshore, 0, 0, w, h, lambda x, y: sand[y % T, x % T],
                         dict(rim=grass_edge, fringe_dark=-1, fringe_mid=-1, fringe_tip=-1, lip=None), key=key)
    wet = bt.coverage_fn(lambda X, Y: fshore(X, Y) - (SHORE - 1.2), 0, 0, w, h)
    wroles = dict(rim=I["water_light"], fringe_dark=-1, fringe_mid=-1, fringe_tip=-1, lip=None)
    wat = bt.render_fn(lambda X, Y: fshore(X, Y) - SHORE, 0, 0, w, h, lambda x, y: water[y % T, x % T],
                       wroles, key=key + 1)
    out = shore.copy()
    out[wet & (shore >= 0) & (shore != grass_edge)] = I["tan"]
    out[wat >= 0] = wat[wat >= 0]
    return remap(out, m)


def pond_tile(mask, season, sand, water):
    return pond_region(lambda X, Y: bt.field(mask, X, Y, POND_SEED, "wave"), T, T, mask * 31 + POND_SEED,
                       season, sand, water)


def pond_macro(corner, season, sand, water):
    blk = pond_region(lambda X, Y: bt.macro_field(corner, X, Y), 2 * T, 2 * T,
                      {"NW": 201, "NE": 202, "SW": 203, "SE": 204}[corner], season, sand, water)
    return {c: blk[c[1] * T:(c[1] + 1) * T, c[0] * T:(c[0] + 1) * T] for c in bt.MACRO_CELLS[corner]}


def build_tiles(season):
    meadow, tall = meadow_tex(season), tall_tex(season)
    water = [remap(t, POND_MAP.get(season, {})) for t in mb.water_tiles(2)]
    sand_raw, water_raw = mb.sand_tile(), mb.water_tiles(2)
    sand = remap(sand_raw, POND_MAP.get(season, {}))
    if season == "summer":
        dirt = v3.textures()[1]
        dirt = [[v3.season_tile(t, "dirt", "summer", 0) for t in row] for row in dirt]
    else:
        dirt = v5.season_dirt(season)
    R, RT, RE = meadow_roles(season), tall_roles(season), edge_roles(season)
    masks = bt.blob_masks()
    tiles, index = {}, {"tile": T, "columns": COLS, "mask_bits": {"N": 1, "NE": 2, "E": 4, "SE": 8, "S": 16,
                        "SW": 32, "W": 64, "NW": 128},
                        "meadow_blob": {}, "tall_blob": {}, "edge_blob": {}, "pond_blob": {}, "full": {}, "macro": {}}
    for v, (style, seed) in enumerate(zip(bt.STYLES, VARIANT_SEEDS)):
        key = "ABCD"[v]; index["meadow_blob"][key] = {}
        for i, m in enumerate(masks):
            t = bt.render_overlay(m, meadow[0], None, None, seed=seed, style=style, roles=R)
            c, r = i % COLS, i // COLS + 4 * v
            tiles[f"meadow_{key}_{m}"] = (c, r, t); index["meadow_blob"][key][m] = [c, r]
    for name, row0, inner, roles, seed, style in (
            ("tall", 16, tall[0], RT, TALL_SEED, "bulge"),
            ("edge", 20, meadow[0], RE, EDGE_SEED, "wave")):
        for i, m in enumerate(masks):
            t = bt.render_overlay(m, inner, None, None, seed=seed, style=style, roles=roles)
            c, r = i % COLS, i // COLS + row0
            tiles[f"{name}_{m}"] = (c, r, t); index[f"{name}_blob"][m] = [c, r]
    for i, m in enumerate(masks):
        c, r = i % COLS, i // COLS + 24
        tiles[f"pond_{m}"] = (c, r, pond_tile(m, season, sand_raw, water_raw[0]))
        index["pond_blob"][m] = [c, r]
    full = [("meadow_a", meadow[0]), ("meadow_b", meadow[1]), ("meadow_c", meadow[2]), ("meadow_d", meadow[3]),
            ("tall_a", tall[0]), ("tall_b", tall[1]), ("water_a", water[0]), ("water_b", water[1]),
            ("sand", sand)]
    for k, (n, t) in enumerate(full):
        tiles[n] = (k, 28, t); index["full"][n] = [k, 28]
    k = 0
    for corner in ("NW", "NE", "SW", "SE"):
        parts = bt.render_macro(corner, meadow[0], R)
        index["macro"][corner] = {}
        for cell, t in parts.items():
            tiles[f"macro_{corner}_{cell[0]}{cell[1]}"] = (k, 29, t)
            index["macro"][corner][f"{cell[0]},{cell[1]}"] = {"tile": [k, 29], "mask": bt.MACRO_CELLS[corner][cell]}
            k += 1
    index["pond_macro"] = {}
    k = 0
    for corner in ("NW", "NE", "SW", "SE"):
        parts = pond_macro(corner, season, sand_raw, water_raw[0])
        index["pond_macro"][corner] = {}
        for cell, t in parts.items():
            tiles[f"pmacro_{corner}_{cell[0]}{cell[1]}"] = (k, 32, t)
            index["pond_macro"][corner][f"{cell[0]},{cell[1]}"] = {"tile": [k, 32], "mask": bt.MACRO_CELLS[corner][cell]}
            k += 1
    index["dirt"] = {"period": [len(dirt[0]), len(dirt)], "tiles": [], "note": "same field as forest_biome dirt"}
    k = 0
    for gy, row in enumerate(dirt):
        index["dirt"]["tiles"].append([])
        for gx, t in enumerate(row):
            c, r = k % COLS, 30 + k // COLS
            tiles[f"dirt_{gx}_{gy}"] = (c, r, t); index["dirt"]["tiles"][gy].append([c, r]); k += 1
    return tiles, index


def sheet_image(tiles):
    rows = 1 + max(r for _, r, _ in tiles.values())
    sheet = Image.new("RGBA", (COLS * T, rows * T), (0, 0, 0, 0))
    for n, (c, r, t) in tiles.items():
        sheet.paste(v3.to_rgba(t), (c * T, r * T))
    return sheet


# ------------------------------------------------------------------ sprites
MEADOW_FOL = (["canopy_deep", "lush_shadow", "lush_dark", "meadow_dark", "meadow_mid", "meadow_light", "meadow_hi"],
              [0.04, 0.14, 0.18, 0.22, 0.22, 0.14, 0.06])
LEAFY = {I[n] for n in ("canopy_deep", "lush_shadow", "lush_dark", "lush_mid", "lush_light", "lush_hi")}
FRUIT_RAMP = px.RAMPS["leaf"] + ["red", "red_dark", "pink"]
TO_MEADOW = {"lush_dark": "meadow_dark", "lush_mid": "meadow_mid", "lush_light": "meadow_light",
             "lush_hi": "meadow_hi"}
TO_LUSH = {v: k for k, v in TO_MEADOW.items()}


def apple_tree():
    """pixelize + re-tone foliage by source luminance (as forest foliage_ranked) on the sunnier
    meadow ramp; apples (red) are kept."""
    src = G / "grass1_tree_apple.jpg"
    px.set_outline("lush_shadow")
    idx = px.pixelize(str(src), 76, method="feature", max_colors=12, outline="wrap", tol=40.0,
                      edge_share=0.45, contrast=0.6, only=FRUIT_RAMP)
    rgb = np.asarray(Image.open(src).convert("RGB"))
    mask, _ = px.chroma_mask(rgb, 40.0)
    ys, xs = np.where(mask)
    crop = Image.fromarray(rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
    H, W = idx.shape[0] - 2, idx.shape[1] - 2
    lum = np.pad(np.asarray(crop.resize((W, H), Image.BOX), dtype=float) @ np.array([0.299, 0.587, 0.114]), 1)
    Hh, Ww = idx.shape
    fol = np.zeros(idx.shape, bool)
    for y in range(Hh):
        for x in range(Ww):
            v = idx[y, x]
            if v < 0:
                continue
            n = [idx[y + dy, x + dx] for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)) if 0 <= y + dy < Hh and 0 <= x + dx < Ww]
            if any(q < 0 for q in n) or len(n) < 4:
                continue
            if v in LEAFY or (v not in (I["red"], I["red_dark"], I["pink"]) and sum(q in LEAFY for q in n) >= 3):
                fol[y, x] = True
    vals = lum[fol]
    cuts = np.quantile(vals, np.cumsum(MEADOW_FOL[1])[:-1])
    out = idx.copy()
    out[fol] = np.array([I[n] for n in MEADOW_FOL[0]])[np.searchsorted(cuts, vals)]
    return v3.to_idx(px.place(px.to_image(out), (64, 80)))


PROPS = ["boulder", "shrub", "wildflowers_mixed", "stones"]
PROP_SIZE = {"boulder": (18, (32, 32)), "shrub": (17, (32, 32)), "wildflowers_mixed": (15, (16, 16)),
             "stones": (11, (16, 16))}
FLOWER_RECOLOR = {
    "wildflowers_pink": {"blue": "pink", "blue_light": "cream", "blue_dark": "red", "yellow": "white_warm",
                         "gold": "pink"},
    "wildflowers_gold": {"blue": "yellow", "blue_light": "yellow_pale", "blue_dark": "gold",
                         "white_warm": "yellow_pale"},
}
ORDER = ["boulder", "shrub", "wildflowers_mixed", "wildflowers_pink", "wildflowers_gold", "stones",
         "tall_grass", "tall_grass_seed"]


def build_sprites():
    out = {"tree_apple": apple_tree()}
    for k, n in enumerate(PROPS):
        h, cell = PROP_SIZE[n]
        im = v2s.make(v2s.crop_grid(G / "grass1_props.jpg", 2, 2, k), h, cell, "props2", 1.2)
        a = v3.to_idx(im)
        if n in ("shrub", "wildflowers_mixed"):
            a = sa.remap(a, TO_MEADOW)
        out[n] = a
    for n, m in FLOWER_RECOLOR.items():
        out[n] = sa.remap(out["wildflowers_mixed"], m)
    for n in ("tall_grass", "tall_grass_seed"):
        out[n] = v3.to_idx(px.place(px.to_image(mb.meadow_tall_prop(n)), (16, 16)))
    return out


MEADOW_GROUND_ROLE = dict(gd.GRASS_ROLE, summer={"D": "meadow_dark", "L": "meadow_light", "H": "meadow_hi"})
ALIAS = {"tree_apple": "tree_round", "boulder": "rock_large", "stones": "rock_small", "shrub": "bush",
         "wildflowers_mixed": "flowers_blue", "wildflowers_pink": "flowers_pink", "wildflowers_gold": "flowers_blue",
         "tall_grass": "tall_grass", "tall_grass_seed": "tall_grass_seed"}


def season_sprite(name, a, season):
    if season == "summer":
        return a
    b = sa.remap(a, TO_LUSH)  # back onto the forest ramp, then the forest's hand-tuned treatment
    if name == "tree_apple":
        if season == "spring":  # apple blossom instead of fruit
            b = sa.remap(b, {"red": "pink", "red_dark": "pink"})
        if season == "winter":
            return v5.season_sprite("tree_round", b, "winter")  # bare deciduous (forest winter source)
    if name == "shrub" and season == "spring":
        b = sa.remap(b, {"white_warm": "pink"})
    return v5.season_sprite(ALIAS[name], b, season)


def sprite_sheets(spr, season):
    imgs = {}
    for n, a in spr.items():
        r = season_sprite(n, a, season)
        if r is not None:
            r = gd.ground_sprite(r, season, n, grass_role=MEADOW_GROUND_ROLE)
        imgs[n] = Image.new("RGBA", (a.shape[1], a.shape[0]), (0, 0, 0, 0)) if r is None else v3.to_rgba(r)
    trees, ti = v2s.sheet([("tree_apple", imgs["tree_apple"])], (64, 80), 1)
    props, pi = v2s.sheet([(n, imgs[n]) for n in ORDER], (32, 32), 4)
    return trees, props, {"grassland_trees_{season}.png": ti, "grassland_props_{season}.png": pi}


def main():
    tdir, sdir = ROOT / "assets/tilesets", ROOT / "assets/sprites"
    idx_json = None
    for s in SEASONS:
        tiles, index = build_tiles(s)
        sheet_image(tiles).save(tdir / f"grassland_biome_{s}.png")
        if s == "summer":
            idx_json = index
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
