"""Open-farm fences and debris (docs/FARM_REBUILD.md, ART Wave 1 items 3 and 4).

Outputs:
  assets/tilesets/farm_fence_{season}.png  320x16: 20 tiles of 16x16
      0-15  rough-timber rail fence, tile = 4-bit mask of fenced neighbours (N=1 E=2 S=4 W=8)
      16 gate_h_closed  17 gate_h_open  18 gate_v_closed  19 gate_v_open
  assets/sprites/farm_debris_{season}.png  192x24: 12 cells of 16x24, bottom-centre anchor (8, 24)
      weed_a weed_b weed_c tuft_a tuft_b bush shrub_a shrub_b rock_small rock_large stump log
  assets/sprites/farm_debris.json           cell rects, anchor, blocks-walking flag

Fences match the barn's grey rough-cut timber; winter caps posts and top rails with snow.
Debris is a one-cell footprint, at most 16 wide x 24 tall. tuft_a/tuft_b and rock_small
are ART's grassland props (tall_grass, tall_grass_seed, stones) moved into 16x24 cells;
everything else is drawn here in the grassland palette, with per-season foliage.
Palette colours only, alpha 0/255, coloured outlines.

Run: python3 tools/art/build_farm_props.py [--preview DIR]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from palette import IDX, RGB  # noqa: E402
import build_forest_v3 as v3  # noqa: E402
from build_farm_buildings import Cv, rect_mask  # noqa: E402

SEASONS = ("spring", "summer", "fall", "winter")
I = IDX


def save(a, path):
    v3.to_rgba(a).save(path)


# ------------------------------------------------------------------ fences
RAIL, RAIL_HI, OUT, POST, POST_HI = "bark_grey", "bark_grey_light", "outline", "bark_grey", "stone_pale"


def fence_tile(mask, season):
    cv = Cv(16, 16, seed=mask)
    # rails (two horizontal, one vertical strip for N/S runs)
    if mask & 2:
        for y in (5, 9):
            cv.rect(8, y, 8, 2, RAIL)
            cv.hline(8, 15, y, RAIL_HI)
            cv.hline(8, 15, y + 2, OUT)
            cv.hline(8, 15, y - 1, OUT)
    if mask & 8:
        for y in (5, 9):
            cv.rect(0, y, 8, 2, RAIL)
            cv.hline(0, 7, y, RAIL_HI)
            cv.hline(0, 7, y + 2, OUT)
            cv.hline(0, 7, y - 1, OUT)
    if mask & 1:
        cv.rect(6, 0, 4, 6, RAIL)
        cv.vline(6, 0, 5, OUT); cv.vline(9, 0, 5, OUT); cv.vline(7, 0, 5, RAIL_HI)
    if mask & 4:
        cv.rect(6, 10, 4, 6, RAIL)
        cv.vline(6, 10, 15, OUT); cv.vline(9, 10, 15, OUT); cv.vline(7, 10, 15, RAIL_HI)
    # post
    cv.rect(5, 2, 6, 12, OUT)
    cv.rect(6, 3, 4, 10, POST)
    cv.vline(6, 3, 12, POST_HI)
    cv.hline(6, 9, 3, POST_HI)
    cv.px(8, 7, "stone_dark")
    cv.hline(5, 10, 14, "lush_shadow")  # contact shade
    a = cv.a
    if season == "winter":
        a = snow_top(a)
    return a


def snow_top(a):
    """snow on the topmost pixel of each column's light surfaces (posts and top rails)."""
    out = a.copy()
    H, W = a.shape
    light = {I[RAIL_HI], I[POST_HI], I["brown_light"], I["tan"]}
    for x in range(W):
        for y in range(H):
            if a[y, x] >= 0:
                if a[y, x] in light or a[y, x] == I[OUT]:
                    out[y, x] = I["snow"]
                    if y + 1 < H and a[y + 1, x] in light:
                        out[y + 1, x] = I["snow_shade"]
                break
    for y in range(1, H):
        for x in range(W):
            if a[y, x] == I[RAIL_HI] and a[y - 1, x] == I[OUT]:
                out[y, x] = I["snow"]
    return out


def gate(kind, season):
    cv = Cv(16, 16, seed=40)
    plank, plank_hi, brace = "brown_mid", "brown_light", "brown_dark"
    if kind == "h_closed":
        cv.rect(0, 4, 16, 8, OUT)
        for x in range(1, 15):
            cv.vline(x, 5, 10, plank if x % 3 else "brown")
        cv.hline(1, 14, 5, plank_hi)
        for t in range(12):
            cv.px(2 + t, 10 - t * 5 // 11, brace)
        cv.rect(13, 7, 2, 2, "stone_dark")
    elif kind == "h_open":  # swung back against the west post, seen edge-on
        cv.rect(0, 2, 5, 12, OUT)
        cv.rect(1, 3, 3, 10, plank)
        cv.vline(1, 3, 12, plank_hi)
        cv.rect(11, 2, 5, 12, OUT)
        cv.rect(12, 3, 3, 10, POST)
        cv.vline(12, 3, 12, POST_HI)
    elif kind == "v_closed":
        cv.rect(4, 0, 8, 16, OUT)
        for y in range(1, 15):
            cv.hline(5, 10, y, plank if y % 3 else "brown")
        cv.vline(5, 1, 14, plank_hi)
        for t in range(12):
            cv.px(10 - t * 5 // 11, 2 + t, brace)
        cv.rect(7, 13, 2, 2, "stone_dark")
    else:  # v_open: swung against the north post
        cv.rect(2, 0, 12, 5, OUT)
        cv.rect(3, 1, 10, 3, plank)
        cv.hline(3, 12, 1, plank_hi)
        cv.rect(5, 11, 6, 5, OUT)
        cv.rect(6, 12, 4, 3, POST)
    a = cv.a
    if season == "winter":
        a = snow_top(a)
    return a


def fences():
    for season in SEASONS:
        sheet = np.full((16, 320), -1, int)
        for m in range(16):
            sheet[:, m * 16:(m + 1) * 16] = fence_tile(m, season)
        for i, k in enumerate(("h_closed", "h_open", "v_closed", "v_open")):
            sheet[:, (16 + i) * 16:(17 + i) * 16] = gate(k, season)
        save(sheet, ROOT / f"assets/tilesets/farm_fence_{season}.png")


# ------------------------------------------------------------------ debris
FOLIAGE = {  # dark, mid, light, hi, outline
    "spring": ("meadow_mid", "green_light", "green_pale", "yellow_pale", "lush_shadow"),
    "summer": ("meadow_dark", "meadow_mid", "meadow_light", "meadow_hi", "lush_shadow"),
    "fall": ("grass_fall_dark", "grass_fall", "grass_fall_light", "yellow_pale", "brown_dark"),
    "winter": ("lush_shadow", "meadow_dark", "meadow_mid", "meadow_light", "outline"),
}
DEBRIS = ["weed_a", "weed_b", "weed_c", "tuft_a", "tuft_b", "bush", "shrub_a", "shrub_b",
          "rock_small", "rock_large", "stump", "log"]
BLOCKS = {"weed_a": False, "weed_b": False, "weed_c": False, "tuft_a": False, "tuft_b": False,
          "bush": True, "shrub_a": True, "shrub_b": True, "rock_small": True, "rock_large": True,
          "stump": True, "log": True}
CW, CH = 16, 24


def ellipse(cv, cx, cy, rx, ry):
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    return ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1.0


def shade_blob(cv, m, dark, mid, light, hi, out, cx, cy, rx, ry, speck=0.0):
    """round lit form: light from the top-left, dark lower-right, outlined."""
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
        d = nx * 0.6 + ny * 0.8
        c = mid
        if d > 0.45:
            c = dark
        elif d < -0.55:
            c = hi if d < -0.8 else light
        if speck and cv.chance(speck):
            c = light if c == mid else mid
        cv.px(x, y, c)
    cv.outline_mask(m, out)


def leafy(cv, centers, season, speck=0.12):
    dark, mid, light, hi, out = FOLIAGE[season]
    m = np.zeros((cv.h, cv.w), bool)
    for cx, cy, rx, ry in centers:
        m |= ellipse(cv, cx, cy, rx, ry)
    x0, y0 = np.nonzero(m)[1].min(), np.nonzero(m)[0].min()
    x1, y1 = np.nonzero(m)[1].max(), np.nonzero(m)[0].max()
    shade_blob(cv, m, dark, mid, light, hi, out, (x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2,
               (x1 - x0 + 1) / 2, (y1 - y0 + 1) / 2, speck)
    return m


def weed(kind, season):
    cv = Cv(CW, CH, seed=sum(map(ord, kind)))
    dark, mid, light, hi, out = FOLIAGE[season]
    if season == "winter":
        dark, mid, light, hi = "brown_dark", "brown_mid", "brown_light", "tan"
    if kind == "weed_a":  # leafy rosette
        for cx, cy, rx, ry in ((5, 20, 3.2, 2.2), (11, 20, 3.2, 2.2), (8, 18, 2.6, 3.2), (8, 21.5, 4, 2)):
            m = ellipse(cv, cx, cy, rx, ry)
            shade_blob(cv, m, dark, mid, light, hi, out, cx, cy, rx, ry)
        cv.vline(8, 17, 21, dark)
    elif kind == "weed_b":  # spiky grass weed
        for i, (x, top) in enumerate(((4, 14), (6, 11), (8, 9), (10, 12), (12, 15), (7, 15), (9, 13))):
            for y in range(top, 23):
                cv.px(x, y, mid if y > top + 2 else light)
            cv.px(x, top - 1, out)
            cv.px(x + 1, y - 1, dark)
        cv.hline(3, 13, 23, out)
    else:  # dandelion-like weed with a flower
        for cx, cy, rx, ry in ((5, 21, 3, 2), (11, 21, 3, 2), (8, 21, 3.5, 2.2)):
            m = ellipse(cv, cx, cy, rx, ry)
            shade_blob(cv, m, dark, mid, light, hi, out, cx, cy, rx, ry)
        cv.vline(8, 12, 19, dark)
        flower = "yellow" if season in ("spring", "summer") else ("gold" if season == "fall" else "white_warm")
        cv.rect(6, 9, 5, 4, out)
        cv.rect(7, 10, 3, 2, flower)
        cv.px(8, 9, flower)
        cv.px(8, 10, "gold_dark" if season != "winter" else "stone_pale")
    return cv.a


def from_prop(sheet, name, season):
    """ART's grassland prop moved into a 16x24 cell, bottom-centred."""
    j = json.loads((ROOT / "assets/sprites/grassland_sprites.json").read_text())
    key = [k for k in j if k.startswith("grassland_props")][0]
    x, y, w, h = j[key][name]
    im = Image.open(ROOT / f"assets/sprites/grassland_props_{season}.png").convert("RGBA").crop((x, y, x + w, y + h))
    bb = im.getbbox()
    im = im.crop(bb)
    cell = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    cell.alpha_composite(im, ((CW - im.width) // 2, CH - im.height))
    return v3.to_idx(cell)


def bush(kind, season):
    cv = Cv(CW, CH, seed=7 + len(kind))
    if kind == "bush":
        leafy(cv, ((5.5, 15, 4.5, 4.5), (10.5, 14, 4.5, 5), (8, 18.5, 7.5, 4.5), (8, 11, 4, 3.5)), season)
        if season == "summer":
            for x, y in ((5, 15), (10, 13), (8, 18), (12, 18)):
                cv.px(x, y, "red")
    elif kind == "shrub_a":
        leafy(cv, ((6, 18, 4, 4), (10, 17.5, 4, 4.5), (8, 20.5, 6, 3)), season)
    else:  # shrub_b: twiggy, with a few berries
        m = leafy(cv, ((8, 17, 5, 5.5), (8, 21, 6.5, 2.5)), season, speck=0.2)
        for x, y in ((5, 13), (11, 14), (8, 12)):
            cv.px(x, y, "brown_mid")
            cv.px(x, y - 1, "brown_dark")
        if season in ("summer", "fall"):
            for x, y in ((6, 17), (10, 16), (9, 20)):
                cv.px(x, y, "blue_dark" if season == "summer" else "crimson")
    cv.hline(3, 12, 23, "lush_shadow")
    a = cv.a
    if season == "winter":
        a = snow_cap_foliage(a)
    return a


def snow_cap_foliage(a):
    out = a.copy()
    H, W = a.shape
    for x in range(W):
        for y in range(H):
            if a[y, x] >= 0:
                out[y, x] = I["snow"]
                if y + 1 < H and a[y + 1, x] >= 0:
                    out[y + 1, x] = I["snow"] if x % 3 else I["snow_shade"]
                break
    return out


def rock_large(season):
    cv = Cv(CW, CH, seed=5)
    m = ellipse(cv, 8, 17.5, 7.2, 6) | ellipse(cv, 6, 15, 4.5, 4)
    shade_blob(cv, m, "stone_dark", "stone", "stone_light", "stone_pale", "outline", 8, 17, 7, 6)
    cv.hline(5, 9, 18, "stone_dark")
    cv.px(10, 15, "stone_dark")
    if season != "winter":
        moss = "moss" if season != "fall" else "grass_fall"
        for x, y in ((3, 19), (4, 20), (12, 21), (11, 21)):
            cv.px(x, y, moss)
    cv.hline(2, 13, 23, "lush_shadow")
    a = cv.a
    if season == "winter":
        a = snow_cap_foliage(a)
    return a


def stump(season):
    cv = Cv(CW, CH, seed=9)
    # bark body
    body = rect_mask(cv, 3, 15, 10, 8) | ellipse(cv, 8, 22.5, 6.5, 1.8)
    for y, x in zip(*np.nonzero(body)):
        cv.px(x, y, "brown_mid" if x % 3 else "brown")
    cv.outline_mask(body, "brown_dark")
    # cut top
    top = ellipse(cv, 8, 15, 5.5, 2.6)
    cv.fill_mask(top, "tan")
    cv.outline_mask(top, "brown_dark")
    ring = ellipse(cv, 8, 15, 3, 1.4) & ~ellipse(cv, 8, 15, 1.8, 0.8)
    cv.fill_mask(ring, "brown_light")
    cv.px(8, 15, "brown_mid")
    # roots
    for x, y in ((2, 22), (13, 22), (1, 23), (14, 23)):
        cv.px(x, y, "brown_dark")
    a = cv.a
    if season == "winter":
        a = a.copy()
        a[top & (a >= 0)] = I["snow"]
    elif season == "fall":
        a = a.copy()
        a[20, 4] = I["orange"]
        a[19, 11] = I["red"]
    return a


def log(season):
    cv = Cv(CW, CH, seed=11)
    body = rect_mask(cv, 2, 15, 13, 8)
    for y, x in zip(*np.nonzero(body)):
        c = "brown_mid"
        if y == 16:
            c = "brown_light"
        elif y >= 21:
            c = "brown"
        elif (x + y) % 5 == 0:
            c = "brown"
        cv.px(x, y, c)
    cv.outline_mask(body, "brown_dark")
    end = ellipse(cv, 3, 19, 2.6, 4.2)
    cv.fill_mask(end, "tan")
    cv.outline_mask(end, "brown_dark")
    cv.px(3, 19, "brown_light")
    cv.px(3, 18, "brown_light")
    if season != "winter":
        cv.px(9, 15, "moss")
        cv.px(10, 15, "moss")
    cv.hline(2, 14, 23, "lush_shadow")
    a = cv.a
    if season == "winter":
        a = snow_cap_foliage(a)
    return a


def debris_cell(name, season):
    if name.startswith("weed"):
        return weed(name, season)
    if name == "tuft_a":
        return from_prop(None, "tall_grass", season)
    if name == "tuft_b":
        return from_prop(None, "tall_grass_seed", season)
    if name == "rock_small":
        return from_prop(None, "stones", season)
    if name in ("bush", "shrub_a", "shrub_b"):
        return bush(name, season)
    return {"rock_large": rock_large, "stump": stump, "log": log}[name](season)


def debris():
    for season in SEASONS:
        sheet = np.full((CH, CW * len(DEBRIS)), -1, int)
        for i, n in enumerate(DEBRIS):
            sheet[:, i * CW:(i + 1) * CW] = debris_cell(n, season)
        save(sheet, ROOT / f"assets/sprites/farm_debris_{season}.png")
    meta = {"farm_debris_{season}.png": {n: [i * CW, 0, CW, CH] for i, n in enumerate(DEBRIS)},
            "anchor": [8, 24], "blocks": BLOCKS, "footprint_tiles": [1, 1],
            "note": "tools/art/build_farm_props.py; one-cell debris, bottom-centre anchor; tuft_a/tuft_b/"
                    "rock_small reuse ART's grassland tall_grass/tall_grass_seed/stones"}
    (ROOT / "assets/sprites/farm_debris.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    fences()
    debris()
    if "--preview" in sys.argv:
        d = Path(sys.argv[sys.argv.index("--preview") + 1])
        d.mkdir(parents=True, exist_ok=True)
        bg = (176, 120, 74, 255)
        out = Image.new("RGBA", (330, 4 * 46), bg)
        for i, s in enumerate(SEASONS):
            out.alpha_composite(Image.open(ROOT / f"assets/tilesets/farm_fence_{s}.png"), (2, i * 46 + 2))
            out.alpha_composite(Image.open(ROOT / f"assets/sprites/farm_debris_{s}.png"), (2, i * 46 + 20))
        out.resize((out.width * 4, out.height * 4), Image.NEAREST).save(d / "farm_props_4x.png")
    print("ok")
