"""Open-farm buildings (docs/FARM_REBUILD.md section 1 "Buildings", ART Wave 1 item 2).

Outputs:
  assets/sprites/farm_buildings_{season}.png   400x176 sheet, four seasons, same layout
  assets/sprites/farm_buildings.json           rects, anchors, collision and door boxes

  house         128x96  log cabin: honey logs with notched corner ends, weathered shake
                roof with a front gable, stone chimney, plank door, shuttered windows
  barn_0..4     80x80   rough-cut timber, board-and-batten, hay door; frame = barn upgrades
                (0 shed, 1 barn, 2 + left lean-to, 3 + stone footing and windows,
                 4 + right lean-to and weathervane)
  nursery       80x64   same timber family, lighter and tidier: clapboard, lantern, nest box
  shipping_bin  32x32   lidded rough plank box with iron bands

Seasons: summer is the master. Spring adds window boxes; fall sprinkles leaves on roofs;
winter turns roofs to snow with icicles and caps sills and the chimney.
Every opaque pixel is a palette.py colour (no new colours), alpha is 0/255, coloured
outlines only (never pure black), bottom-centre anchors.

Run: python3 tools/art/build_farm_buildings.py [--preview DIR]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from palette import IDX, RGB  # noqa: E402
import season_art as sa  # noqa: E402

SEASONS = ("spring", "summer", "fall", "winter")
I = IDX


class Cv:
    def __init__(self, w, h, seed=1):
        self.a = np.full((h, w), -1, int)
        self.w, self.h = w, h
        self.rng = np.random.default_rng(seed)

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = I[c] if isinstance(c, str) else c

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, c)

    def hline(self, x0, x1, y, c):
        for x in range(x0, x1 + 1):
            self.px(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(y0, y1 + 1):
            self.px(x, y, c)

    def poly_mask(self, pts):
        m = Image.new("1", (self.w, self.h), 0)
        ImageDraw.Draw(m).polygon(pts, fill=1)
        return np.asarray(m, bool)

    def fill_mask(self, mask, c):
        self.a[mask] = I[c]

    def outline_mask(self, mask, c):
        """1px coloured outline on the inside edge of `mask`."""
        m = mask
        edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        edge[0, :] |= m[0, :]
        edge[-1, :] |= m[-1, :]
        edge[:, 0] |= m[:, 0]
        edge[:, -1] |= m[:, -1]
        self.a[edge] = I[c]

    def chance(self, p):
        return self.rng.random() < p


def rect_mask(cv, x, y, w, h):
    m = np.zeros((cv.h, cv.w), bool)
    m[max(0, y):y + h, max(0, x):x + w] = True
    return m


# ------------------------------------------------------------------ shared parts
def shakes(cv, mask, base="bark_grey", light="bark_grey_light", dark="stone_dark", course=4, seed=0):
    """weathered shake / shingle courses over `mask`: light top row, dark bottom row,
    staggered vertical splits."""
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return
    top = ys.min()
    for y, x in zip(ys, xs):
        r = (y - top) % course
        off = 0 if ((y - top) // course) % 2 == 0 else 3
        c = base
        if r == 0:
            c = light
        elif r == course - 1:
            c = dark
        elif (x + off) % 6 == 0:
            c = dark
        elif cv.chance(0.06):
            c = light
        cv.px(x, y, c)


def stone_wall(cv, x0, y0, x1, y1):
    """mortared field stone: rows of rounded stones."""
    cv.rect(x0, y0, x1 - x0 + 1, y1 - y0 + 1, "stone_dark")
    y = y0
    row = 0
    while y <= y1:
        h = 3 if (y1 - y) >= 3 else (y1 - y + 1)
        x = x0 + (row % 2) * 3
        while x <= x1:
            w = 4 + int(cv.rng.integers(0, 3))
            for yy in range(y, min(y + h - 1, y1 + 1)):
                for xx in range(x, min(x + w - 1, x1 + 1)):
                    cv.px(xx, yy, "stone")
            cv.hline(x, min(x + w - 2, x1), y, "stone_light")
            x += w
        y += h
        row += 1


def window(cv, x, y, w=14, h=12, shutters=True, frame="brown_dark", glass="water_light"):
    if shutters:
        for sx in (x - 5, x + w + 1):
            cv.rect(sx, y, 4, h, "green_forest")
            for yy in range(y + 1, y + h - 1, 2):
                cv.hline(sx + 1, sx + 2, yy, "green_dark")
            cv.outline_mask(rect_mask(cv, sx, y, 4, h), "green_dark")
    cv.rect(x, y, w, h, frame)
    cv.rect(x + 1, y + 1, w - 2, h - 2, glass)
    for d in range(min(w, h) - 4):
        cv.px(x + 2 + d, y + h - 3 - d, "blue_light") if d < 3 else None
    cv.vline(x + w // 2, y + 1, y + h - 2, "brown")
    cv.hline(x + 1, x + w - 2, y + h // 2, "brown")
    cv.hline(x - 1, x + w, y + h, "brown_mid")  # sill


def plank_door(cv, x, y, w, h, ground):
    cv.rect(x, y, w, ground - y + 1, "brown_dark")
    for xx in range(x + 1, x + w - 1):
        c = "brown_mid" if ((xx - x - 1) // 4) % 2 == 0 else "brown"
        if (xx - x - 1) % 4 == 3:
            c = "brown_dark"
        cv.vline(xx, y + 1, ground, c)
    for by in (y + 4, ground - 5):
        cv.hline(x + 1, x + w - 2, by, "brown_light")
    cv.px(x + w - 4, y + h // 2, "stone_light")
    cv.px(x + w - 4, y + h // 2 + 1, "stone_dark")


# ------------------------------------------------------------------ house (log cabin)
def house():
    cv = Cv(128, 96, seed=3)
    G = 95
    roof = {}
    # stone foundation
    stone_wall(cv, 8, 88, 119, G)
    # log wall: 6 px logs (light top, body, shade, dark gap)
    for i, y in enumerate(range(50, 88, 6)):
        for yy, c in zip(range(y, y + 6), ("tan", "brown_light", "brown_light", "brown_light", "brown_mid", "brown_dark")):
            cv.hline(10, 117, yy, c)
        for _ in range(10):
            gx = int(cv.rng.integers(12, 112))
            cv.hline(gx, gx + int(cv.rng.integers(2, 6)), y + 2 + int(cv.rng.integers(0, 2)), "brown_mid")
        # notched round log ends sticking out at both corners
        for ex in (4, 116):
            cv.rect(ex, y, 8, 6, "brown_dark")
            cv.rect(ex + 1, y + 1, 6, 4, "tan")
            cv.rect(ex + 2, y + 2, 4, 2, "brown_light")
            cv.px(ex + 3, y + 2, "brown_mid")
    cv.outline_mask(rect_mask(cv, 10, 50, 108, 38), "brown_dark")
    # roof: side-gable seen from the front (trapezoid) with a front gable over the door
    rm = cv.poly_mask([(22, 10), (105, 10), (127, 52), (0, 52)])
    roof["main"] = rm
    shakes(cv, rm, seed=1)
    cv.outline_mask(rm, "stone_dark")
    cv.hline(22, 105, 9, "stone_dark")
    cv.hline(23, 104, 10, "bark_grey_light")
    # front gable: boards + a round window
    gm = cv.poly_mask([(40, 52), (64, 24), (88, 52)])
    for y, x in zip(*np.nonzero(gm)):
        cv.px(x, y, "brown_mid" if x % 4 == 0 else "brown_light")
    gr = cv.poly_mask([(36, 54), (64, 20), (92, 54), (88, 54), (64, 26), (40, 54)])
    roof["gable"] = gr
    shakes(cv, gr, course=3, seed=2)
    cv.outline_mask(gr, "stone_dark")
    cv.rect(60, 36, 8, 8, "brown_dark")
    cv.rect(61, 37, 6, 6, "water_light")
    cv.px(62, 38, "blue_light")
    cv.vline(64, 37, 42, "brown")
    # fascia board along the eave
    cv.hline(0, 127, 52, "brown_dark")
    cv.hline(1, 126, 53, "brown_mid")
    # chimney (stone, rising through the roof on the right)
    stone_wall(cv, 96, 0, 107, 30)
    cv.outline_mask(rect_mask(cv, 96, 0, 12, 31), "stone_dark")
    cv.rect(95, 0, 14, 2, "stone_dark")
    # windows and door
    window(cv, 22, 62)
    window(cv, 92, 62)
    plank_door(cv, 54, 62, 20, 26, 87)
    cv.rect(53, 60, 22, 2, "brown_dark")
    cv.rect(50, 88, 28, 8, "stone_light")
    cv.hline(50, 77, 88, "white_warm")
    cv.hline(50, 77, 95, "stone")
    cv.outline_mask(rect_mask(cv, 50, 88, 28, 8), "stone_dark")
    chim = rect_mask(cv, 95, 0, 14, 31)
    roof_cells = ((roof["main"] & ~gm) | roof["gable"]) & ~chim
    return cv, {"roof": roof_cells, "sills": [(21, 74, 16), (91, 74, 16)], "chimney": (95, 0, 14)}


# ------------------------------------------------------------------ rough timber
def batten_wall(cv, x0, y0, x1, y1, seed=0, board="bark_grey", light="bark_grey_light", batten="stone_dark"):
    for x in range(x0, x1 + 1):
        k = (x - x0) % 7
        for y in range(y0, y1 + 1):
            c = board
            if k in (5, 6):
                c = batten if k == 6 else light
            cv.px(x, y, c)
    # saw marks and knots
    for _ in range((x1 - x0) * (y1 - y0) // 40):
        sx, sy = int(cv.rng.integers(x0, x1)), int(cv.rng.integers(y0, y1))
        if (sx - x0) % 7 < 4:
            cv.hline(sx, min(sx + 2, x1), sy, light)
    for _ in range(max(1, (x1 - x0) // 12)):
        kx, ky = int(cv.rng.integers(x0, x1 - 1)), int(cv.rng.integers(y0 + 2, y1 - 2))
        if (kx - x0) % 7 < 4:
            cv.px(kx, ky, "brown_dark")
            cv.px(kx + 1, ky, "brown")


def gable(cv, x0, x1, eave, apex, wall_fn, roof_c=("bark_grey", "bark_grey_light", "stone_dark"), thick=7):
    """front-gable building: wall rect under the eave + triangle gable, roof planes over the
    two slopes (thick px wide), outlined."""
    cx = (x0 + x1) / 2
    tri = cv.poly_mask([(x0, eave), (cx, apex), (x1 + 1, eave)])
    body = tri | rect_mask(cv, x0, eave, x1 - x0 + 1, cv.h - eave)
    wall_fn(body)
    roof = cv.poly_mask([(x0 - 4, eave + 2), (cx, apex - thick + 2), (x1 + 5, eave + 2),
                         (x1 + 5 - 3, eave + 2 + 3), (cx, apex + 3), (x0 - 4 + 3, eave + 2 + 3)])
    shakes(cv, roof, *roof_c, course=3)
    cv.outline_mask(roof, roof_c[2] if roof_c[2] != "stone_dark" else "outline")
    return roof, body


def barn(i):
    cv = Cv(80, 80, seed=10 + i)
    G = 79
    roofs = np.zeros((80, 80), bool)

    def wall(m, **kw):
        before = cv.a.copy()
        x0, y0, x1, y1 = mask_bbox(m)
        batten_wall(cv, x0, y0, x1, y1, seed=i, **kw)
        cv.a[~m] = before[~m]
        cv.outline_mask(m, "outline")

    if i == 0:
        r, body = gable(cv, 18, 61, 44, 22, wall)
        roofs |= r
        plank_door(cv, 32, 56, 16, 24, G)
    else:
        if i >= 2:  # left lean-to
            lm = cv.poly_mask([(0, 54), (14, 46), (14, 80), (0, 80)])
            wall(lm)
            lr = cv.poly_mask([(0, 52), (15, 43), (15, 47), (0, 56)])
            shakes(cv, lr, course=2)
            cv.outline_mask(lr, "outline")
            roofs |= lr
            window(cv, 3, 60, 8, 7, shutters=False)
        if i >= 4:  # right lean-to
            rm_ = cv.poly_mask([(65, 46), (79, 54), (79, 80), (65, 80)])
            wall(rm_)
            rr = cv.poly_mask([(64, 43), (79, 52), (79, 56), (64, 47)])
            shakes(cv, rr, course=2)
            cv.outline_mask(rr, "outline")
            roofs |= rr
            window(cv, 68, 60, 8, 7, shutters=False)
        r, body = gable(cv, 14, 65, 38, 8, wall)
        roofs |= r
        # big double door with Z braces
        x, y, w = 26, 50, 28
        cv.rect(x - 1, y - 2, w + 2, 2, "brown_dark")
        for half in (0, 1):
            hx = x + half * (w // 2)
            plank_door(cv, hx, y, w // 2, G - y, G)
            for t in range(w // 2 - 2):
                yy = y + 3 + int(t * (G - y - 8) / (w // 2 - 3))
                cv.px(hx + 1 + t if half == 0 else hx + w // 2 - 2 - t, yy, "brown_light")
        cv.vline(x + w // 2, y, G, "brown_dark")
        # hay door near the apex
        cv.rect(33, 22, 14, 11, "brown_dark")
        cv.rect(34, 23, 12, 9, "outline")
        for xx in range(34, 46):
            cv.vline(xx, 28 - int(cv.rng.integers(0, 3)), 31, "gold" if xx % 2 else "yellow")
        if i >= 3:  # stone footing + windows
            stone_wall(cv, 14, 74, 65, G)
            cv.outline_mask(rect_mask(cv, 14, 74, 52, 6), "stone_dark")
            plank_door(cv, 26, 50, 14, 24, 73)
            plank_door(cv, 40, 50, 14, 24, 73)
            cv.vline(40, 50, 73, "brown_dark")
            window(cv, 16, 46, 8, 8, shutters=False)
            window(cv, 56, 46, 8, 8, shutters=False)
        if i >= 4:  # weathervane
            cv.vline(40, 0, 7, "stone_dark")
            cv.hline(36, 44, 2, "stone_dark")
            cv.rect(41, 0, 3, 2, "gold")
            cv.px(44, 1, "gold_dark")
    return cv, {"roof": roofs, "sills": [], "chimney": None}


def mask_bbox(m):
    ys, xs = np.nonzero(m)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def nursery():
    cv = Cv(80, 64, seed=21)
    G = 63

    def wall(m):
        x0, y0, x1, y1 = mask_bbox(m)
        for y in range(y0, y1 + 1):
            c = "brown_light" if (y - y0) % 4 == 3 else "tan"
            for x in range(x0, x1 + 1):
                if m[y, x]:
                    cv.px(x, y, c)
        for _ in range(12):
            sx, sy = int(cv.rng.integers(x0, x1)), int(cv.rng.integers(y0, y1))
            if m[sy, sx] and (sy - y0) % 4 != 3:
                cv.px(sx, sy, "sand")
        cv.outline_mask(m, "brown_mid")

    roof, body = gable(cv, 14, 65, 30, 6, wall, roof_c=("brown_mid", "brown_light", "brown"), thick=6)
    # round window in the gable
    cv.rect(37, 16, 7, 7, "brown_mid")
    cv.rect(38, 17, 5, 5, "water_light")
    cv.px(38, 17, "brown_mid"); cv.px(42, 17, "brown_mid"); cv.px(38, 21, "brown_mid"); cv.px(42, 21, "brown_mid")
    cv.px(39, 18, "blue_light")
    # door + step
    plank_door(cv, 33, 44, 14, G - 44, G)
    cv.rect(32, 42, 16, 2, "brown")
    # lantern
    cv.vline(52, 38, 40, "stone_dark")
    cv.rect(51, 41, 3, 4, "gold_dark")
    cv.px(52, 42, "ember_yellow"); cv.px(52, 43, "ember_amber")
    # nest box with straw and an egg
    cv.rect(18, 40, 11, 8, "brown_mid")
    cv.outline_mask(rect_mask(cv, 18, 40, 11, 8), "brown_dark")
    cv.hline(19, 27, 41, "gold")
    cv.hline(19, 27, 42, "yellow")
    cv.rect(22, 40, 3, 2, "cream")
    cv.px(22, 40, "white_warm")
    window(cv, 54, 48, 9, 8, shutters=False)
    return cv, {"roof": roof, "sills": [(53, 56, 11)], "chimney": None}


def shipping_bin():
    cv = Cv(32, 32, seed=31)
    cv.rect(3, 13, 26, 19, "brown_dark")
    for y in range(14, 31):
        c = "brown_mid" if ((y - 14) // 4) % 2 == 0 else "brown"
        if (y - 14) % 4 == 3:
            c = "brown_dark"
        cv.hline(4, 27, y, c)
    for bx in (8, 23):
        cv.vline(bx, 14, 30, "stone_dark")
        cv.vline(bx + 1, 14, 30, "stone")
    lid = rect_mask(cv, 1, 7, 30, 7)
    cv.fill_mask(lid, "brown")
    cv.hline(2, 29, 8, "brown_light")
    cv.hline(2, 29, 12, "brown_mid")
    cv.outline_mask(lid, "brown_dark")
    cv.rect(14, 11, 4, 3, "stone_dark")
    cv.px(15, 12, "stone_light")
    cv.outline_mask(rect_mask(cv, 3, 13, 26, 19), "brown_dark")
    return cv, {"roof": lid, "sills": [], "chimney": None}


# ------------------------------------------------------------------ seasons
ROOF_SNOW = {"bark_grey": "snow", "bark_grey_light": "white_warm", "stone_dark": "snow_shade",
             "brown_mid": "snow", "brown_light": "white_warm", "brown": "snow_shade"}


def seasonal(idx, info, season, seed):
    a = idx.copy()
    roof = info["roof"]
    if season == "winter":
        for src, dst in ROOF_SNOW.items():
            a[roof & (a == I[src])] = I[dst]
        # icicles under the roof's lower edge
        H, W = a.shape
        ys, xs = np.nonzero(roof)
        rng = np.random.default_rng(seed)
        for x in set(xs.tolist()):
            y = ys[xs == x].max() + 1
            if y < H and a[y, x] >= 0 and rng.random() < 0.3:
                a[y, x] = I["water_light"]
        for sx, sy, w in info["sills"]:
            for x in range(sx, sx + w):
                if 0 <= sy < H and 0 <= x < W and a[sy, x] >= 0:
                    a[sy, x] = I["snow"]
        if info["chimney"]:
            cx, cy, w = info["chimney"]
            a[cy:cy + 2, cx:cx + w] = I["snow"]
    elif season == "fall":
        on = {I[n] for n in ("bark_grey", "bark_grey_light", "brown_mid", "brown_light", "brown")}
        leaves = sa.sprinkle(a, on, ["orange", "red", "gold"], 0.025, seed)
        a = np.where(roof, leaves, a)
    elif season == "spring":
        H, W = a.shape
        rng = np.random.default_rng(seed)
        for sx, sy, w in info["sills"]:
            for x in range(sx, sx + w):
                if 0 <= sy + 1 < H and 0 <= x < W:
                    a[sy + 1, x] = I["brown_mid"]
                    a[sy + 2, x] = I["brown_dark"] if sy + 2 < H else a[sy + 2, x]
                    a[sy, x] = [I["pink"], I["yellow"], I["green"], I["green_light"]][int(rng.integers(0, 4))]
    return a


# ------------------------------------------------------------------ sheet
LAYOUT = {
    "house": (0, 0, 128, 96), "nursery": (128, 0, 80, 64), "shipping_bin": (208, 0, 32, 32),
    **{f"barn_{i}": (i * 80, 96, 80, 80) for i in range(5)},
}
# collision boxes (px, relative to the sprite's top-left): the footprint the plan gives,
# minus the roof overhang above it; doors are trigger boxes on the door cells.
META = {
    "house": {"anchor": [64, 96], "footprint_tiles": [8, 6], "wall": [0, 0, 128, 96], "door": [48, 80, 32, 16]},
    "nursery": {"anchor": [40, 64], "footprint_tiles": [5, 4], "wall": [0, 0, 80, 64], "door": [32, 48, 16, 16]},
    "shipping_bin": {"anchor": [16, 32], "footprint_tiles": [2, 2], "wall": [0, 0, 32, 32], "door": [0, 16, 32, 16]},
    **{f"barn_{i}": {"anchor": [40, 80], "footprint_tiles": [5, 5], "wall": [0, 0, 80, 80], "door": [32, 64, 16, 16]}
       for i in range(5)},
}


def build():
    parts = {"house": house(), "nursery": nursery(), "shipping_bin": shipping_bin()}
    for i in range(5):
        parts[f"barn_{i}"] = barn(i)
    out = ROOT / "assets/sprites"
    sheets = {}
    for si, season in enumerate(SEASONS):
        sheet = np.full((176, 400), -1, int)
        for name, (x, y, w, h) in LAYOUT.items():
            cv, info = parts[name]
            sheet[y:y + h, x:x + w] = seasonal(cv.a, info, season, seed=si * 31 + len(name))
        img = np.zeros((176, 400, 4), np.uint8)
        ok = sheet >= 0
        img[ok, :3] = np.array(RGB)[sheet[ok]]
        img[ok, 3] = 255
        sheets[season] = Image.fromarray(img, "RGBA")
        sheets[season].save(out / f"farm_buildings_{season}.png")
    meta = {"farm_buildings_{season}.png": {k: list(v) for k, v in LAYOUT.items()}, **{"meta": META},
            "note": "tools/art/build_farm_buildings.py; boxes are px relative to the sprite top-left; "
                    "anchor = bottom-centre of the footprint"}
    (out / "farm_buildings.json").write_text(json.dumps(meta, indent=1))
    return sheets


if __name__ == "__main__":
    sheets = build()
    if "--preview" in sys.argv:
        d = Path(sys.argv[sys.argv.index("--preview") + 1])
        d.mkdir(parents=True, exist_ok=True)
        bg = (101, 140, 72, 255)
        strip = Image.new("RGBA", (400, 176 * 4 + 12), bg)
        for i, s in enumerate(SEASONS):
            strip.alpha_composite(sheets[s], (0, i * 179))
        strip.resize((strip.width * 3, strip.height * 3), Image.NEAREST).save(d / "farm_buildings_3x.png")
    print("ok")
