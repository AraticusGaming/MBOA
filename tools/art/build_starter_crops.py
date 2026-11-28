"""Starter crops (waxweed, carrot, strawberry, potato, cabbage) + harvest item icons.

Pipeline (docs/art/STYLE_PROMPT.md): every crop's four stages come from ONE generated 2x2 image
(/workspace/reference/gen/crops_<name>.jpg: TL seed, TR sprout, BL growing, BR ripe, magenta
background). Each quadrant is pixelized (feature method, wrap outline, ramp "crops"), outline
pixels next to warm fill are re-coloured plum, the frame is anchored bottom-centre on the last
row (y=15, like crop_basic.png, whose soil mound is part of the frame), and the optional fix list
tools/art/fixes/crop_<name>.json is applied. No sprite is drawn in code.

Outputs: assets/sprites/crops_starter.png (64x80: 5 rows x 4 cols of 16x16) and item icons
assets/sprites/item_<name>.png (16x16).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import pixelize as px  # noqa: E402
import build_forest_v2_sprites as v2s  # noqa: E402
from palette import IDX, RGB  # noqa: E402

G = Path("/workspace/reference/gen")
FIX = HERE / "fixes"
ROWS = ["waxweed", "carrot", "strawberry", "potato", "cabbage"]
# per-stage content (height, forced width or None); width is capped to 16
STAGES = [(5, 11), (9, None), (12, None), (15, None)]
STAGE_OVERRIDE = {  # name -> list of (height, width) replacing STAGES entries
    "waxweed": [(5, 10), (10, None), (12, None), (15, 16)],
    "cabbage": [(5, 10), (9, None), (12, 15), (15, 16)],
    "potato": [(5, 10), (9, None), (13, None), (15, None)],
    "strawberry": [(5, 11), (9, None), (13, None), (15, 15)],
    "carrot": [(5, 11), (9, 10), (12, None), (15, None)],
}
ICON_CONTRAST = {"waxweed": 1.6}
ICON_MAXC = {"waxweed": 9}
ICONS = {  # item name -> (source jpg, quadrant index, grid cols, rows, height, width)
    "waxweed": ("crop_icons_wax.jpg", 0, 2, 1, 14, None),
    "carrot": ("crop_icons_a.jpg", 2, 2, 2, 14, None),
    "strawberry": ("crop_icons_a.jpg", 3, 2, 2, 14, None),
    "potato": ("crop_icons_b.jpg", 0, 2, 2, 14, None),
    "cabbage": ("crop_icons_b.jpg", 1, 2, 2, 14, None),
}
# ramp = px.RAMPS["crops"] minus colours that would let a crop drift into another crop's hue
DROP = {
    "waxweed": ["orange", "rust", "ember_orange", "red_dark", "red", "crimson", "pink", "gold", "gold_dark",
                "yellow", "yellow_pale", "cream", "white_warm", "tan", "sand"],
    "carrot": ["red_dark", "red", "crimson", "pink", "gold", "gold_dark", "yellow_pale", "cream", "white_warm"],
    "strawberry": ["orange", "rust", "ember_orange", "gold_dark", "gold", "cream", "sand", "tan"],
    "potato": ["orange", "ember_orange", "red_dark", "red", "crimson", "pink", "yellow_pale", "white_warm"],
    "cabbage": ["orange", "rust", "ember_orange", "red_dark", "red", "crimson", "pink", "gold", "gold_dark",
                "yellow", "yellow_pale", "tan", "sand"],
}


DRIED = ["canopy_deep", "brown_dark", "soil_dark", "soil_wet", "brown", "brown_mid", "red_dark", "crimson",
         "rust", "red", "pink"]


def ramp_for(name):
    if name == "waxweed_dried":
        return DRIED
    return [c for c in px.RAMPS["crops"] if c not in DROP.get(name, [])]


WARM = v2s.WARM | {IDX["outline"]} | {IDX[n] for n in ("soil_dark", "soil_wet", "orange", "ember_orange", "rust", "red_dark", "crimson", "gold_dark", "tan", "pink")}


LUSH = {IDX[n] for n in ("lush_mid", "lush_light", "lush_hi", "lush_dark", "meadow_dark", "meadow_mid",
                         "meadow_light", "meadow_hi", "green_pale")}


def warm_outline(idx):
    """foliage outline stays lush_shadow; outline touching only warm fill (soil, root, fruit) -> plum."""
    H, W = idx.shape
    out = idx.copy()
    for y in range(H):
        for x in range(W):
            if idx[y, x] != IDX["lush_shadow"]:
                continue
            nb = [idx[y + dy, x + dx] for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1))
                  if 0 <= y + dy < H and 0 <= x + dx < W]
            if sum(n in WARM for n in nb) >= 1 and not any(n in LUSH for n in nb):
                out[y, x] = IDX["outline"]
    return out


def quad(path, k, cols=2, rows=2):
    return v2s.crop_grid(path, cols, rows, k)


SOIL = {IDX[n] for n in ("soil_dark", "soil_wet", "brown_dark", "brown", "brown_mid")}
DARKG = {IDX["lush_shadow"], IDX["canopy_deep"]}


def soil_fix(idx):
    """near-black soil can quantise to the dark foliage greens: dark green pixels that sit among soil
    pixels and touch no foliage colour become soil_dark."""
    H, W = idx.shape
    out = idx.copy()
    for y in range(H):
        for x in range(W):
            if idx[y, x] not in DARKG:
                continue
            nb = [idx[y + dy, x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                  if (dy or dx) and 0 <= y + dy < H and 0 <= x + dx < W]
            if sum(n in SOIL for n in nb) >= 2 and not any(n in LUSH for n in nb):
                out[y, x] = IDX["soil_dark"]
    return out


CONTRAST = {"waxweed": 1.4}
MAXC = {"waxweed": 9}


def make(src, height, width, contrast=0.8, max_colors=14, name=None):
    px.set_outline("lush_shadow")
    idx = px.pixelize(str(src), height, method="feature", max_colors=max_colors, outline="wrap",
                      tol=40.0, edge_share=0.45, contrast=contrast, only=ramp_for(name) if name else px.RAMPS["crops"], width=width)
    return warm_outline(soil_fix(idx))


def apply_fix(idx, fix_path, key):
    if not fix_path.exists():
        return idx
    fx = json.loads(fix_path.read_text()).get(key, {})
    for k, v in fx.items():
        x, y = map(int, k.split(","))
        idx[y, x] = -1 if v is None else IDX[v]
    return idx


def to_cell(idx, cell=16, margin=0):
    """bottom-centre anchor; margin=0 puts the last content row on the last cell row."""
    H, W = idx.shape
    out = np.full((cell, cell), -1)
    x0 = (cell - W) // 2
    y0 = cell - H - margin
    for y in range(H):
        for x in range(W):
            if idx[y, x] >= 0 and 0 <= y0 + y < cell and 0 <= x0 + x < cell:
                out[y0 + y, x0 + x] = idx[y, x]
    return out


def to_img(idx):
    h, w = idx.shape
    a = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            if idx[y, x] >= 0:
                a[y, x] = (*RGB[idx[y, x]], 255)
    return Image.fromarray(a, "RGBA")


def build_crops():
    sheet = Image.new("RGBA", (64, 16 * len(ROWS)), (0, 0, 0, 0))
    for r, name in enumerate(ROWS):
        src = G / f"crops_{name}.jpg"
        stages = STAGE_OVERRIDE.get(name, STAGES)
        for c, (h, w) in enumerate(stages):
            q = quad(src, c)
            idx = make(q, h, w, CONTRAST.get(name, 0.8), MAXC.get(name, 14), name)
            cell = apply_fix(to_cell(idx), FIX / f"crop_{name}.json", str(c))  # fix coords = cell coords
            sheet.alpha_composite(to_img(cell), (c * 16, r * 16))
    return sheet


# the dried icon is the SAME generated/pixelized moist bundle re-toned through a palette remap
# (like tools/art/seasons.py): green ramp -> dried dark-red ramp. Shape and curls stay identical.
DRY_REMAP = {"lush_shadow": "outline", "canopy_deep": "outline", "lush_dark": "brown_dark",
             "meadow_dark": "brown_dark", "lush_mid": "red_dark", "meadow_mid": "red_dark",
             "lush_light": "crimson", "meadow_light": "crimson", "lush_hi": "red", "meadow_hi": "red",
             "green_pale": "rust", "white_warm": "rust", "brown_dark": "brown_dark", "brown": "brown"}


def build_icons():
    out = {}
    for name, (jpg, k, cols, rows, h, w) in ICONS.items():
        idx = make(quad(G / jpg, k, cols, rows), h, w, contrast=ICON_CONTRAST.get(name, 1.0), max_colors=ICON_MAXC.get(name, 12), name=name)
        out[name] = to_img(apply_fix(to_cell(idx, margin=1), FIX / "crop_icons.json", name))
    cell = to_cell(make(quad(G / "crop_icons_wax.jpg", 0, 2, 1), 14, None, ICON_CONTRAST.get("waxweed", 1.0),
                        ICON_MAXC.get("waxweed", 12), "waxweed"), margin=1)
    dry = cell.copy()
    for k, v in DRY_REMAP.items():
        dry[cell == IDX[k]] = IDX[v]
    out["waxweed_dried"] = to_img(apply_fix(dry, FIX / "crop_icons.json", "waxweed_dried"))
    return out


def main():
    sheet = build_crops()
    sheet.save(ROOT / "assets/sprites/crops_starter.png")
    if (G / "crop_icons_a.jpg").exists():
        for name, im in build_icons().items():
            im.save(ROOT / f"assets/sprites/item_{name}.png")
        # item_wet_waxweed.png is still referenced by resources/items (Wet Waxweed): same moist art
        (ROOT / "assets/sprites/item_wet_waxweed.png").write_bytes((ROOT / "assets/sprites/item_waxweed.png").read_bytes())
    print("ok")


if __name__ == "__main__":
    main()
