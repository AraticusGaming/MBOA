"""Preview of the open 80x64 farm with ART Wave 1 art in place (python composite, not the game):
baked ground (farm_ground.json), buildings at the plan's footprints, the pre-fenced pasture,
debris on tillable dirt at the plan's starting densities (seeded, debris-free areas kept clear),
and woodland trees along the forest ring. Gameplay placement is Cody's (FarmDebris etc.); this
only shows how the art reads together.

Run: python3 tools/art/preview_farm_open.py OUT_DIR [season ...]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import build_farm_map as bfm  # noqa: E402
import farm_layout as fl  # noqa: E402

DENSITY = [("weed_a", 0.06), ("weed_b", 0.06), ("weed_c", 0.06), ("tuft_a", 0.03), ("tuft_b", 0.03),
           ("bush", 0.04), ("shrub_a", 0.015), ("shrub_b", 0.015), ("rock_small", 0.03),
           ("rock_large", 0.005), ("stump", 0.01), ("log", 0.005)]


def cells(r):
    x0, y0, w, h = r
    return {(x, y) for y in range(y0, y0 + h) for x in range(x0, x0 + w)}


def render(season, seed=5):
    img = bfm.preview("/tmp", season).copy()
    data = json.loads((ROOT / "assets/maps/farm_ground.json").read_text())
    L = data["layout"]
    till = L["tillable"]
    # debris-free: home clearing, starter patch, building rings (2), roads, lane, pasture
    free = cells(L["home_clearing"]) | cells(L["starter_patch"]) | cells(L["lane"]) | cells(L["pasture"]["rect"])
    for b in L["buildings"]:
        x, y, w, h = b["rect"]
        free |= cells([x - 2, y - 2, w + 4, h + 4])
    bj = json.loads((ROOT / "assets/sprites/farm_buildings.json").read_text())
    bsheet = Image.open(ROOT / f"assets/sprites/farm_buildings_{season}.png").convert("RGBA")
    dj = json.loads((ROOT / "assets/sprites/farm_debris.json").read_text())
    dsheet = Image.open(ROOT / f"assets/sprites/farm_debris_{season}.png").convert("RGBA")
    fence = Image.open(ROOT / f"assets/tilesets/farm_fence_{season}.png").convert("RGBA")
    trees = Image.open(ROOT / f"assets/sprites/woodland_trees_{season}.png").convert("RGBA")
    sprites = []  # (base_y, image, x, y)
    rng = np.random.default_rng(seed)
    for y in range(fl.H):
        for x in range(fl.W):
            if till[y][x] != "1" or (x, y) in free:
                continue
            r = rng.random()
            acc = 0.0
            for kind, p in DENSITY:
                acc += p
                if r < acc:
                    rx, ry, rw, rh = dj["farm_debris_{season}.png"][kind]
                    sprites.append(((y + 1) * 16, dsheet.crop((rx, ry, rx + rw, ry + rh)), x * 16, (y + 1) * 16 - rh))
                    break
    rows = data["rows"]
    for y in range(fl.H):
        for x in range(fl.W):
            if rows[y][x] == "F" and rng.random() < 0.16:
                i = int(rng.integers(0, 4))
                t = trees.crop((i * 48, 0, i * 48 + 48, 80))
                sprites.append(((y + 1) * 16, t, x * 16 - 16, (y + 1) * 16 - 80))
    names = {"house": "house", "barn": "barn_2", "nursery": "nursery", "shipping_bin": "shipping_bin"}
    for b in L["buildings"]:
        if b["id"] not in names:
            continue
        rx, ry, rw, rh = bj["farm_buildings_{season}.png"][names[b["id"]]]
        x, y, w, h = b["rect"]
        sprites.append(((y + h) * 16, bsheet.crop((rx, ry, rx + rw, ry + rh)), x * 16 + (w * 16 - rw) // 2, (y + h) * 16 - rh))
    # pasture fence ring (pre-fenced) with its gate
    px, py, pw, ph = L["pasture"]["rect"]
    ring = {(x, y) for x in range(px, px + pw) for y in range(py, py + ph)
            if x in (px, px + pw - 1) or y in (py, py + ph - 1)}
    gate = cells(L["pasture"]["gate"])
    for (x, y) in ring:
        if (x, y) in gate:
            tile = 16
        else:
            m = (1 if (x, y - 1) in ring else 0) | (2 if (x + 1, y) in ring else 0) | \
                (4 if (x, y + 1) in ring else 0) | (8 if (x - 1, y) in ring else 0)
            tile = m
        sprites.append(((y + 1) * 16 - 1, fence.crop((tile * 16, 0, tile * 16 + 16, 16)), x * 16, y * 16))
    for _, im, x, y in sorted(sprites, key=lambda s: s[0]):
        img.alpha_composite(im, (int(x), int(y)))
    return img


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/farm_open")
    out.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[2:] or ["summer"]):
        render(s).save(out / f"farm_open_{s}.png")
    print("ok")
