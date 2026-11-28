"""Forest biome v3: bladed grass, free-form edges (4 edge variants + macro corners), deeper tree
shadows, and per-season sheets with identical layout.

Writes (assets/): tilesets/forest_biome_{season}.png + tilesets/forest_biome.json (layout),
sprites/forest_trees_{season}.png, sprites/forest_props_{season}.png, sprites/forest_shadows.png,
sprites/forest_sprites.json.  Run: python3 tools/art/build_forest_v3.py

Tileset layout (16px, 12 columns, 22 rows = 192x352):
  rows 0-15  grass-over-dirt blob, 4 edge variants A,B (soft waves) C,D (bigger bulges/dents),
             47 tiles each (Godot "Match Corners and Sides"; register B-D as alternates)
  rows 16-19 shade-over-grass blob (47)
  row 20     full: grass A,B,C,D | dirt A,B,C (aliases of period 0,0 / 1,0 / 2,0) | shade A,B
  row 21     macro big-radius outer corners, 3 tiles each: NW, NE, SW, SE (hand-placed pattern)
  rows 22-23 packed-earth Ground atlas: 4x4 period (place dirt at x%4, y%4; do not randomize)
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
import grass_blades as gb  # noqa: E402
import pixelize as px  # noqa: E402
import seasons as se  # noqa: E402
import texture_tiles as tt  # noqa: E402
from palette import IDX, RGB  # noqa: E402

T, COLS = 16, 12
SWATCH = "/workspace/reference/gen/forest2_ground_swatch.jpg"
G = Path("/workspace/reference/gen")
SHADE = {IDX["lush_mid"]: IDX["lush_dark"], IDX["lush_light"]: IDX["lush_mid"],
         IDX["lush_hi"]: IDX["lush_light"], IDX["lush_dark"]: IDX["lush_shadow"]}
ROLES = {"rim": IDX["lush_dark"], "fringe_dark": IDX["lush_dark"], "fringe_mid": IDX["lush_mid"],
         "fringe_tip": IDX["lush_light"], "lip": IDX["earth_dark"]}
VARIANT_SEEDS = (1, 3, 5, 7)
LUSH = {IDX[n] for n in ("canopy_deep", "lush_shadow", "lush_dark", "lush_mid", "lush_light", "lush_hi")}
RGB2I = {c: i for i, c in enumerate(RGB)}


def remap_arr(a, m):
    o = a.copy()
    for k, v in m.items():
        o[a == k] = v
    return o


# packed-earth Ground atlas: 4x4 tiles of one 64x64 seamless field (place at x%4, y%4)
DIRT_PERIOD = (4, 4)  # (nx, ny) in tiles
DIRT_SEED = 11


def textures():
    grass = gb.grass_tiles(4)
    nx, ny = DIRT_PERIOD
    dirt = tt.split_tiles(tt.packed_earth(nx * T, ny * T, seed=DIRT_SEED))  # [ny][nx]
    shade = [remap_arr(t, SHADE) for t in grass[:2]]
    return grass, dirt, shade


def build_tiles():
    grass, dirt, shade = textures()
    masks = bt.blob_masks()
    tiles = {}   # name -> (col, row, index array, kind)
    index = {"tile": T, "columns": COLS, "mask_bits": {"N": 1, "NE": 2, "E": 4, "SE": 8, "S": 16,
             "SW": 32, "W": 64, "NW": 128}, "grass_blob": {}, "shade_blob": {}, "full": {}, "macro": {}}
    for v, (style, seed) in enumerate(zip(bt.STYLES, VARIANT_SEEDS)):
        key = "ABCD"[v]
        index["grass_blob"][key] = {}
        for i, m in enumerate(masks):
            t = bt.render_overlay(m, grass[0], None, None, seed=seed, style=style, roles=ROLES)
            c, r = i % COLS, i // COLS + 4 * v
            tiles[f"grass_{key}_{m}"] = (c, r, t, "grass"); index["grass_blob"][key][m] = [c, r]
    for i, m in enumerate(masks):
        t = bt.render_overlay(m, shade[0], None, None, dither=True, seed=2)
        c, r = i % COLS, i // COLS + 16
        tiles[f"shade_{m}"] = (c, r, t, "shade"); index["shade_blob"][m] = [c, r]
    full = [("grass_a", grass[0], "grass"), ("grass_b", grass[1], "grass"), ("grass_c", grass[2], "grass"),
            ("grass_d", grass[3], "grass"),
            ("dirt_a", dirt[0][0], "dirt"), ("dirt_b", dirt[0][1], "dirt"), ("dirt_c", dirt[0][2], "dirt"),
            ("shade_a", shade[0], "shade"), ("shade_b", shade[1], "shade")]
    for k, (n, t, kind) in enumerate(full):
        tiles[n] = (k, 20, t, kind); index["full"][n] = [k, 20]
    # 4x4 packed-earth atlas on rows 22-23 (12 + 4). Ground must be painted at (x%4, y%4).
    index["dirt"] = {"period": [len(dirt[0]), len(dirt)], "tiles": []}
    k = 0
    for gy, row in enumerate(dirt):
        index["dirt"]["tiles"].append([])
        for gx, t in enumerate(row):
            c, r = k % COLS, 22 + k // COLS
            tiles[f"dirt_{gx}_{gy}"] = (c, r, t, "dirt")
            index["dirt"]["tiles"][gy].append([c, r])
            k += 1
    k = 0
    for corner in ("NW", "NE", "SW", "SE"):
        parts = bt.render_macro(corner, grass[0], ROLES)
        index["macro"][corner] = {}
        for cell, t in parts.items():
            tiles[f"macro_{corner}_{cell[0]}{cell[1]}"] = (k, 21, t, "grass")
            index["macro"][corner][f"{cell[0]},{cell[1]}"] = {"tile": [k, 21], "mask": bt.MACRO_CELLS[corner][cell]}
            k += 1
    return tiles, index


def season_tile(t, kind, season, key):
    if kind == "dirt":
        a = se.remap(t, season, ["dirt"])
        return se.extras(a, season, "dirt", key)
    # grass/shade overlays also contain the dirt lip colour -> dirt remap too
    a = se.remap(t, season, ["ground", "dirt"])
    return se.extras(a, season, kind, key)


def to_rgba(idx):
    a = np.zeros(idx.shape + (4,), np.uint8)
    ok = idx >= 0
    a[ok, :3] = np.array(RGB)[idx[ok]]; a[ok, 3] = 255
    return Image.fromarray(a, "RGBA")


def to_idx(im):
    a = np.asarray(im.convert("RGBA"))
    out = np.full(a.shape[:2], -1)
    for y in range(a.shape[0]):
        for x in range(a.shape[1]):
            if a[y, x, 3]:
                out[y, x] = RGB2I[tuple(int(v) for v in a[y, x, :3])]
    return out


def tileset_image(tiles, season):
    rows = 1 + max(r for _, r, _, _ in tiles.values())
    sheet = Image.new("RGBA", (COLS * T, rows * T), (0, 0, 0, 0))
    for n, (c, r, t, kind) in tiles.items():
        sheet.paste(to_rgba(season_tile(t, kind, season, c * 97 + r)), (c * T, r * T))
    return sheet


# ---------------- sprites ----------------
FOLIAGE_RANK = (["canopy_deep", "lush_shadow", "lush_dark", "lush_mid", "lush_light", "lush_hi"],
                [0.05, 0.19, 0.28, 0.28, 0.15, 0.05])


def foliage_ranked(src, height, cell, tol=40.0, contrast=0.6, max_colors=11):
    """pixelize, then re-tone every foliage pixel by source luminance rank -> deep teal shadow
    clusters + controlled highlights; warm specks inside the canopy become foliage."""
    px.set_outline("lush_shadow")
    idx = px.pixelize(str(src), height, method="feature", max_colors=max_colors, outline="wrap", tol=tol,
                      edge_share=0.45, contrast=contrast, only=px.RAMPS["leaf"])
    rgb = np.asarray(Image.open(src).convert("RGB"))
    mask, _ = px.chroma_mask(rgb, tol)
    ys, xs = np.where(mask)
    crop = Image.fromarray(rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
    H, W = idx.shape[0] - 2, idx.shape[1] - 2
    lum = np.pad(np.asarray(crop.resize((W, H), Image.BOX), dtype=float) @ np.array([0.299, 0.587, 0.114]), 1)
    Hh, Ww = idx.shape
    nb = lambda y, x: [idx[y + dy, x + dx] for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))
                       if 0 <= y + dy < Hh and 0 <= x + dx < Ww]
    fol = np.zeros(idx.shape, bool)
    for y in range(Hh):
        for x in range(Ww):
            v = idx[y, x]
            if v < 0:
                continue
            n = nb(y, x)
            edge = any(q < 0 for q in n) or len(n) < 4
            if edge:
                continue  # keep the silhouette outline
            if v in LUSH or (sum(q in LUSH for q in n) >= 3):
                fol[y, x] = True
    vals = lum[fol]
    cuts = np.quantile(vals, np.cumsum(FOLIAGE_RANK[1])[:-1])
    out = idx.copy()
    out[fol] = np.array([IDX[n] for n in FOLIAGE_RANK[0]])[np.searchsorted(cuts, vals)]
    return px.place(px.to_image(out), cell)


GROUP = {"tree_round": ["deciduous"], "tree_pine": ["evergreen"],
         "bush_berry": ["deciduous"], "bush_flower": ["deciduous"], "bush": ["deciduous"],
         "rock_large": ["ground"], "rock_small": ["ground"], "stump": ["ground"], "log": ["ground"],
         "mushrooms": ["ground"], "fern": ["deciduous"], "flowers_pink": ["ground"],
         "flowers_blue": ["ground"], "tall_grass": ["ground"], "tall_grass_seed": ["ground"]}


def build_sprites():
    out = v2s.build(None)  # v2 props (pixelized from the generated props sheets)
    out["tree_round"] = foliage_ranked(G / "forest2_tree_round.jpg", 76, (64, 80))
    out["tree_pine"] = foliage_ranked(G / "forest2_pine.jpg", 74, (48, 80))
    for n in ("tall_grass", "tall_grass_seed"):  # hand-drawn bladed tufts replace the blobby ones
        out[n] = px.place(px.to_image(gb.tall_grass(n)), (16, 16))
    return {n: to_idx(im) for n, im in out.items()}


def sprite_sheets(spr, season):
    imgs = {n: to_rgba(se.remap(a, season, GROUP[n])) for n, a in spr.items()}
    trees, ti = v2s.sheet([("tree_round", imgs["tree_round"]), ("tree_pine", imgs["tree_pine"])], (64, 80), 2)
    props, pi = v2s.sheet([(n, imgs[n]) for n in v2s.PROPS_A + v2s.PROPS_B], (32, 32), 7)
    return trees, props, {"forest_trees_{season}.png": ti, "forest_props_{season}.png": pi}


def main():
    tiles, index = build_tiles()
    tdir, sdir = ROOT / "assets/tilesets", ROOT / "assets/sprites"
    for old in ("forest_biome.png", "forest_trees.png", "forest_props.png"):
        p = (tdir if old.startswith("forest_biome") else sdir) / old
        if p.exists():
            p.unlink()
    for s in se.SEASONS:
        tileset_image(tiles, s).save(tdir / f"forest_biome_{s}.png")
    (tdir / "forest_biome.json").write_text(json.dumps(index, indent=1))
    spr = build_sprites()
    rects = {}
    for s in se.SEASONS:
        trees, props, r = sprite_sheets(spr, s)
        trees.save(sdir / f"forest_trees_{s}.png"); props.save(sdir / f"forest_props_{s}.png"); rects = r
    sh, si = v2s.sheet([(n, v2s.ellipse(*wh)) for n, wh in v2s.SHADOWS.items()], (48, 16), 6)
    sh.save(sdir / "forest_shadows.png")
    rects["forest_shadows.png"] = si
    (sdir / "forest_sprites.json").write_text(json.dumps(rects, indent=1))
    print("ok: seasons", se.SEASONS)


if __name__ == "__main__":
    main()
