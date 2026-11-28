"""Forest biome v2 tileset: assets/tilesets/forest_biome.png (16x16, 12 columns) + JSON index.
rows 0-3  grass-over-dirt blob A (47 masks, overlay: transparent where the dirt layer shows)
rows 4-7  grass-over-dirt blob B (same 47 masks, different edge waves: random alternates)
rows 8-11 shade-over-grass blob (47 masks, overlay, checker-dithered soft edge)
row 12    full tiles: grass A,B,C | dirt A,B,C | shade A,B (opaque)
Textures come from the generated swatch /workspace/reference/gen/forest2_ground_swatch.jpg."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import blob_autotile as bt  # noqa: E402
import texture_tiles as tt  # noqa: E402
from palette import IDX, RGB  # noqa: E402

SW = "/workspace/reference/gen/forest2_ground_swatch.jpg"
T, COLS = 16, 12
SHADE = {IDX["lush_hi"]: IDX["lush_mid"], IDX["lush_light"]: IDX["lush_dark"],
         IDX["lush_mid"]: IDX["lush_dark"], IDX["lush_dark"]: IDX["lush_shadow"]}


def textures(seed=5):
    rng = np.random.default_rng(seed)
    img = Image.open(SW).convert("RGB")
    gl = tt.native_lum(img, (12, 12, 500, 564), 3.0, blur=1.6)
    dl = tt.native_lum(img, (530, 12, 1012, 564), 3.0, blur=0.8)
    GR = (["lush_dark", "lush_mid", "lush_light", "lush_hi"], [0.18, 0.42, 0.32, 0.08])
    DR = (["earth_dark", "earth", "earth_light", "tan"], [0.05, 0.55, 0.30, 0.10])
    g = lambda ys, xs: tt.rank_tile(gl[ys, xs], *GR)
    d = lambda ys, xs: tt.rank_tile(dl[ys, xs], *DR)
    gc = [g(slice(20, 36), slice(30, 46)), g(slice(80, 96), slice(100, 116)), g(slice(140, 156), slice(50, 66))]
    gb = tt.make_periodic(gc[0], rng)
    grass = [gb] + [tt.ring_from(gb, c, rng) for c in gc[1:]]
    dc = [d(slice(30, 46), slice(20, 36)), d(slice(40, 56), slice(70, 86)), d(slice(100, 116), slice(120, 136))]
    db = tt.make_periodic(dc[0], rng)
    dirt = [db] + [tt.ring_from(db, c, rng) for c in dc[1:]]
    shade = [np.vectorize(lambda v: SHADE.get(v, v))(t) for t in grass[:2]]
    return grass, dirt, shade


def to_rgba(idx):
    a = np.zeros(idx.shape + (4,), np.uint8)
    for y in range(idx.shape[0]):
        for x in range(idx.shape[1]):
            if idx[y, x] >= 0:
                a[y, x, :3] = RGB[idx[y, x]]; a[y, x, 3] = 255
    return Image.fromarray(a, "RGBA")


def build():
    grass, dirt, shade = textures()
    masks = bt.blob_masks()
    assert len(masks) == 47
    sheet = Image.new("RGBA", (COLS * T, 13 * T), (0, 0, 0, 0))
    index = {"tile": T, "columns": COLS, "mask_bits": {"N": 1, "NE": 2, "E": 4, "SE": 8, "S": 16,
             "SW": 32, "W": 64, "NW": 128}, "grass_blob": {}, "grass_blob_b": {}, "shade_blob": {}, "full": {}}
    tiles = {"grass": {}, "grass_b": {}, "shade": {}}
    for i, m in enumerate(masks):
        gt = bt.render_overlay(m, grass[0], IDX["lush_dark"], IDX["lush_dark"], lip=IDX["earth_dark"], seed=1)
        gb = bt.render_overlay(m, grass[0], IDX["lush_dark"], IDX["lush_dark"], lip=IDX["earth_dark"], seed=3)
        st = bt.render_overlay(m, shade[0], None, None, dither=True, seed=2)
        cx, cy = i % COLS, i // COLS
        sheet.paste(to_rgba(gt), (cx * T, cy * T)); sheet.paste(to_rgba(gb), (cx * T, (cy + 4) * T))
        sheet.paste(to_rgba(st), (cx * T, (cy + 8) * T))
        index["grass_blob"][m] = [cx, cy]; index["grass_blob_b"][m] = [cx, cy + 4]
        index["shade_blob"][m] = [cx, cy + 8]
        tiles["grass"][m] = gt; tiles["grass_b"][m] = gb; tiles["shade"][m] = st
    full = [("grass_a", grass[0]), ("grass_b", grass[1]), ("grass_c", grass[2]), ("dirt_a", dirt[0]),
            ("dirt_b", dirt[1]), ("dirt_c", dirt[2]), ("shade_a", shade[0]), ("shade_b", shade[1])]
    for k, (n, t) in enumerate(full):
        sheet.paste(to_rgba(t), (k * T, 12 * T)); index["full"][n] = [k, 12]
    return sheet, index, tiles, dict(full)


def main():
    sheet, index, _, _ = build()
    out = ROOT / "assets/tilesets/forest_biome.png"
    sheet.save(out)
    (ROOT / "assets/tilesets/forest_biome.json").write_text(json.dumps(index, indent=1))
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
