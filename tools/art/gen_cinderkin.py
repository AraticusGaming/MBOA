"""Cinderkin creature art generator (procedural, pixel-level, reproducible).

Outputs (relative to repo root):
  assets/sprites/cinderkin.png              Tiny class, 32x32 frames, 8 cols x 4 rows (drawn by gen_creature_sizes.py)
  assets/portraits/cinderkin_portrait.png   64x64 bust portrait, transparent background
  assets/sprites/item_wet_waxweed.png       16x16 item icon (Wet Waxweed)

Every opaque pixel comes from tools/art/palette.py; alpha is only 0 or 255.
Cinderkin: cat-like kit with sugar-glider eyes, ears and membranes, plus fire (stage-2 portrait).
Shapes are rasterised with aliased (hard-edged) Pillow primitives into masks, then
shaded and outlined per part, so nothing is ever anti-aliased or resampled.
Usage:  python3 tools/art/gen_cinderkin.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from palette import RGBA, TRANSPARENT, c  # noqa: E402

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


# --------------------------------------------------------------------------
# Tiny mask + canvas engine
# --------------------------------------------------------------------------

class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = {}  # (x, y) -> palette name

    # ---- mask builders (sets of (x, y)) ----
    def _draw(self, fn):
        m = Image.new("1", (self.w, self.h), 0)
        fn(ImageDraw.Draw(m))
        d = m.load()
        return {(x, y) for y in range(self.h) for x in range(self.w) if d[x, y]}

    def ellipse(self, x0, y0, x1, y1):
        return self._draw(lambda d: d.ellipse((x0, y0, x1, y1), fill=1))

    def poly(self, pts):
        return self._draw(lambda d: d.polygon([tuple(p) for p in pts], fill=1))

    def rect(self, x0, y0, x1, y1):
        return self._draw(lambda d: d.rectangle((x0, y0, x1, y1), fill=1))

    def stroke(self, pts, r0, r1):
        """Tapered stroke: discs along a polyline, radius r0 -> r1."""
        out = set()
        segs = list(zip(pts, pts[1:]))
        total = sum(math.dist(a, b) for a, b in segs) or 1
        acc = 0.0
        for a, b in segs:
            L = math.dist(a, b)
            n = max(1, int(L * 2))
            for i in range(n + 1):
                t = i / n
                x = a[0] + (b[0] - a[0]) * t
                y = a[1] + (b[1] - a[1]) * t
                r = r0 + (r1 - r0) * ((acc + L * t) / total)
                if r < 0.5:
                    out.add((round(x), round(y)))
                else:
                    out |= self.ellipse(x - r, y - r, x + r - 0.01, y + r - 0.01)
            acc += L
        return {p for p in out if 0 <= p[0] < self.w and 0 <= p[1] < self.h}

    # ---- painting ----
    def part(self, mask, fill, outer="outline", inner=None):
        """Paint a part: 1px ring (outer over empty, inner over existing pixels), then fill.
        fill is a palette name or fn(x, y) -> name/None."""
        if outer or inner:
            ring = set()
            for (x, y) in mask:
                for dx, dy in N4:
                    q = (x + dx, y + dy)
                    if q not in mask and 0 <= q[0] < self.w and 0 <= q[1] < self.h:
                        ring.add(q)
            for q in ring:
                col = inner if q in self.px else outer
                if col:
                    self.px[q] = col
        for p in mask:
            col = fill(*p) if callable(fill) else fill
            if col:
                self.px[p] = col

    def put(self, x, y, name):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[(x, y)] = name

    def image(self):
        img = Image.new("RGBA", (self.w, self.h), TRANSPARENT)
        d = img.load()
        for (x, y), n in self.px.items():
            d[x, y] = c(n)
        return img


def depth(mask):
    """4-neighbour distance from the mask edge (edge pixels = 0)."""
    dist, frontier, rest = {}, set(), set(mask)
    for p in mask:
        if any((p[0] + dx, p[1] + dy) not in mask for dx, dy in N4):
            frontier.add(p)
    k = 0
    while frontier:
        for p in frontier:
            dist[p] = k
        rest -= frontier
        frontier = {p for p in rest if any((p[0] + dx, p[1] + dy) in dist for dx, dy in N4)}
        k += 1
    return dist


def shaded(mask, base, light, dark):
    """Light from the top-left: 1px highlight on top edges, 1px shadow on bottom/right edges."""
    def f(x, y):
        if (x, y + 1) not in mask or (x + 1, y + 1) not in mask and (x + 1, y) not in mask:
            return dark
        if light and (x, y - 1) not in mask:
            return light
        return base
    return f


FLAME = ["ember_deep", "ember_orange", "ember_amber", "ember_yellow", "ember_cream"]


def flame_fill(mask, hot=0):
    """Colour bands by depth: deep edge -> orange -> amber -> yellow -> cream core."""
    d = depth(mask)

    def f(x, y):
        return FLAME[min(len(FLAME) - 1, d[(x, y)] + hot)]
    return f


def flame(cv, mask, hot=0, outline="red_dark"):
    mask = {(x, y) for x, y in mask if 1 <= x <= cv.w - 2 and 1 <= y <= cv.h - 1}
    cv.part(mask, flame_fill(mask, hot), outer=outline, inner=None)


def flame_tail(cv, path, r0, r1, tongues, phase):
    """Fluffy fire tail: a tapered core stroke plus tongues licking outward/upward.
    tongues: (segment_index, t, dx, dy, radius); tips sway with the flicker phase."""
    m = cv.stroke(path, r0, r1)
    for k, (si, t, dx, dy, r) in enumerate(tongues):
        a, b = path[si], path[si + 1]
        x0, y0 = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        sway = [0, 1, 0, -1][(phase + k) % 4]
        grow = [0, 0.5, 1, 0.5][(phase + k * 2) % 4]
        tip = (x0 + dx + sway * 0.7, y0 + dy - grow)
        mid = (x0 + dx * 0.45, y0 + dy * 0.6)
        m |= cv.stroke([(x0, y0), mid, tip], r, 0.3)
    return m


# --------------------------------------------------------------------------
# Cinderkin colours (shared with the portrait). The overworld sheet is drawn at its size class
# (Tiny) by gen_creature_sizes.py.
# --------------------------------------------------------------------------

FUR, FUR_L, FUR_D = "stone_light", "stone_pale", "stone"
CHEST, CHEST_D = "cream", "sand"


# --------------------------------------------------------------------------
# Portrait (64x64 bust, transparent background)
# --------------------------------------------------------------------------

def banded(mask, light, base, dark, deep=None, k=0.35):
    """Soft-looking but hard-edged form shading: bands by position toward the top-left light."""
    xs = [p[0] for p in mask]; ys = [p[1] for p in mask]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    rx, ry = max(1, (max(xs) - min(xs)) / 2), max(1, (max(ys) - min(ys)) / 2)

    def f(x, y):
        v = (x - cx) / rx * 0.6 + (y - cy) / ry * 0.8
        if deep and v > 0.95:
            return deep
        if v > k + 0.2:
            return dark
        if v < -0.75:
            return light
        return base
    return f


def tufts(cv, mask, pts, col):
    for x, y in pts:
        if (x, y) in mask:
            cv.put(x, y, col)


def build_portrait(mode="calm"):
    """64x64 bust. mode "calm" (default portrait, holding Wet Waxweed) or "defense" (spines out,
    flaming tips, fierce eyes)."""
    defense = mode == "defense"
    cv = Canvas(64, 64)
    if defense:   # waxy spines bristling out of the head/back fur, tips burning
        for ang in (150, 166, 182, 198, 214, 236, 252, 268, 284, 300, 322, 338, 354, 10, 26):
            a = math.radians(ang)
            ux, uy = math.cos(a), math.sin(a)
            bx, by = 31.5 + ux * 17, 33 + uy * 16
            ln = 12 if 230 < ang < 310 else 13
            tip = (bx + ux * ln, by + uy * ln)
            sp = cv.poly([(bx - uy * 3.2, by + ux * 3.2), tip, (bx + uy * 3.2, by - ux * 3.2)])
            cv.part(sp, lambda x, y, tip=tip: "yellow_pale" if math.dist((x, y), tip) < 4 else
                    ("cream" if (x + y) % 3 else "sand"), outer="brown", inner="brown")
            fl = cv.stroke([tip, (tip[0] + ux * 2, tip[1] + uy * 2 - 3)], 2.2, 0.4)
            fl = {q for q in fl if 1 <= q[0] <= 62 and 0 <= q[1] <= 63}
            flame(cv, fl, hot=0)
    # shoulders with the gliding membrane folded at each side (tan, darker edge stripe)
    for side in (0, 1):
        def X(x):
            return x if side == 0 else 63 - x
        wing = cv.poly([(X(15), 48), (X(6), 52), (X(1), 58), (X(2), 63.5), (X(17), 63.5)])
        d = depth(wing)
        cv.part(wing, lambda x, y: "brown" if d[(x, y)] == 0 and (x, y + 1) not in wing or d[(x, y)] == 0 and
                ((x - 1, y) not in wing if side == 0 else (x + 1, y) not in wing) else
                ("tan" if d[(x, y)] == 1 else "brown_light"), outer="outline", inner="outline")
        for k in range(1, 10):   # fold line
            cv.put(X(15 - k), 51 + k * 0.8 // 1, "brown_mid")
    body = cv.ellipse(10, 44, 53, 80)
    cv.part(body, banded(body, FUR_L, FUR, FUR_D), outer="outline", inner="outline")
    chest = cv.poly([(20, 48), (44, 48), (42, 63.5), (22, 63.5)])
    chest |= cv.ellipse(18, 46, 45, 70)
    chest &= body
    cv.part(chest, lambda x, y: CHEST_D if x > 38 and y > 52 else CHEST, outer=None)
    for x in range(20, 44, 4):  # fluffy tuft edge where chest meets fur
        cv.put(x, 47, CHEST); cv.put(x + 1, 46, CHEST)
    # waxy spine glints hidden in the shoulder fur
    for x, y, col in ((13, 50, "green_pale"), (15, 52, "yellow_pale"), (50, 50, "ember_amber"),
                      (48, 52, "green_pale"), (12, 55, "ember_amber"), (51, 55, "yellow_pale")):
        if (x, y) in body and cv.px.get((x, y)) in (FUR, FUR_L, FUR_D):
            cv.put(x, y, col)
    # big veined glider ears, pinkish-orange inside
    for side in (0, 1):
        def X(x):
            return x if side == 0 else 63 - x
        tilt = 3 if defense else 0   # pinned back a little when alarmed
        e = cv.poly([(X(2 + tilt), 3 + tilt), (X(27), 18), (X(11), 34)])
        cv.part(e, banded(e, FUR_L, FUR, FUR_D), outer="outline", inner="outline")
        ie = cv.poly([(X(5 + tilt), 8 + tilt), (X(24), 18.5), (X(12.5), 31)])
        d = depth(ie)
        cv.part(ie, lambda x, y: ["skin_shadow", "skin", "skin", "pink", "skin"][min(4, d[(x, y)])], outer=None)
        base = (X(13), 30)
        for tx, ty in ((6 + tilt, 10 + tilt), (10, 13), (15, 16), (20, 18), (8, 18)):
            for k in range(0, 21):
                px_, py_ = round(base[0] + (X(tx) - base[0]) * k / 20), round(base[1] + (ty - base[1]) * k / 20)
                if (px_, py_) in ie and d[(px_, py_)] >= 1 and k > 3:
                    cv.put(px_, py_, "skin_shadow" if k % 4 else "pink")
        for t in range(3):   # fur tufts along the inner ear rim
            tx, ty = X(13 + t * 2), 27 - t
            cv.put(tx, ty, FUR_L); cv.put(tx, ty - 1, FUR_L)
    # head
    head = cv.ellipse(11, 13, 52, 51)
    cv.part(head, banded(head, FUR_L, FUR, FUR_D), outer="outline", inner=CHEST_D)
    mz = cv.ellipse(20, 34, 43, 52) & head
    mz |= (cv.ellipse(13, 40, 25, 52) | cv.ellipse(38, 40, 50, 52)) & head  # cheek fluff
    mz |= cv.poly([(14, 46), (10, 48), (17, 49)]) | cv.poly([(49, 46), (53, 48), (46, 49)])
    cv.part(mz, lambda x, y: CHEST_D if y > 48 or x > 44 else CHEST, outer=None)
    tufts(cv, head, [(14, 40), (13, 42), (49, 40), (50, 42)], FUR_L)
    # sugar-glider dorsal stripe: dark band from the crown down to between the eyes
    for y in range(13, 27):
        w = 2.6 if y < 20 else 2.6 - (y - 20) * 0.35
        for x in range(28, 36):
            if abs(x - 31.5) < w and (x, y) in head:
                cv.put(x, y, "brown_dark" if abs(x - 31.5) < w - 1 else "brown")
    for x, y, col in ((22, 19, "green_pale"), (41, 19, "ember_amber"), (18, 24, "yellow_pale"),
                      (45, 24, "green_pale"), (26, 16, "yellow_pale"), (37, 16, "green_pale")):
        cv.put(x, y, col)   # waxy spine glints in the crown fur
    # eyes: big, round, glossy amber
    for k, ex in enumerate((16, 37)):
        em = cv.ellipse(ex, 23, ex + 10, 35)
        cv.part(em, lambda x, y: "ember_amber" if y < 28 else ("ember_orange" if y < 33 else "ember_deep"),
                outer="outline", inner="outline")
        if defense:
            pm = cv.ellipse(ex + 4, 26, ex + 6, 33)
        else:
            pm = cv.ellipse(ex + 3, 26, ex + 7, 33)
        cv.part(pm, "outline", outer=None)
        for x in range(ex + 3, ex + 8):
            if (x, 33) in em and (x, 34) in em:
                cv.put(x, 34, "ember_yellow")
        hl = cv.ellipse(ex + 2, 25, ex + 4, 27)
        cv.part(hl, "white_warm", outer=None)
        cv.put(ex + 7, 31, "white_warm"); cv.put(ex + 8, 30, "ember_cream")
        if defense:   # fierce brow slanting down toward the nose
            for i in range(11):
                xx = ex + i
                yy = 22 + (i * 4 // 10 if k == 0 else (10 - i) * 4 // 10)
                cv.put(xx, yy, "outline"); cv.put(xx, yy + 1, "outline")
    # nose, mouth, blush
    for x, y in ((30, 38), (31, 38), (32, 38), (33, 38), (31, 39), (32, 39)):
        cv.put(x, y, "pink")
    cv.put(31, 38, "white_warm")
    if defense:   # open hissing mouth
        mo = cv.ellipse(28, 41, 35, 46)
        cv.part(mo, lambda x, y: "red_dark" if y < 44 else "pink", outer="outline", inner="outline")
        cv.put(29, 41, "white_warm"); cv.put(34, 41, "white_warm")
    else:
        for x, y in ((31, 40), (32, 40), (31, 41), (32, 41), (30, 42), (29, 42), (28, 41),
                     (33, 42), (34, 42), (35, 41)):
            cv.put(x, y, "brown_mid")
    for x, y in ((18, 40), (19, 40), (20, 40), (43, 40), (44, 40), (45, 40), (19, 41), (44, 41)):
        cv.put(x, y, "pink")
    for x, y in ((12, 38), (11, 38), (13, 41), (12, 42)):   # whisker dots
        cv.put(x, y, FUR_D); cv.put(63 - x, y, FUR_D)
    if defense:
        for x, y, col in ((5, 44, "ember_amber"), (58, 40, "ember_yellow"), (60, 48, "ember_orange"),
                          (3, 36, "yellow_pale"), (56, 30, "ember_amber"), (8, 30, "ember_orange")):
            cv.put(x, y, col)   # oil droplets and embers
    else:
        # holding a sprig of Wet Waxweed against the chest, two cream paws around it
        ww = build_waxweed()
        px = ww.load()
        for y in range(16):
            for x in range(16):
                if px[x, y][3]:
                    cv.px[(24 + x, 48 + y)] = next(n for n, h in PALETTE_NAMES if c(n) == px[x, y])
        for pxx in (22, 37):
            pm = cv.ellipse(pxx, 55, pxx + 4, 60)
            cv.part(pm, lambda x, y: FUR_D if y > 58 else (FUR_L if y < 57 else FUR), outer="outline", inner="outline")
            cv.put(pxx + 1, 59, "brown_mid"); cv.put(pxx + 3, 59, "brown_mid")
    return cv.image()


PALETTE_NAMES = [(n, h) for n, h in __import__("palette").PALETTE]


# --------------------------------------------------------------------------
# Item icon: Wet Waxweed (16x16). Damp green moss clump with a water sheen.
# --------------------------------------------------------------------------

WW = {
    "o": "green_dark", "f": "green_forest", "g": "green", "G": "green_grass",
    "l": "green_light", "p": "green_pale", "b": "blue_light", "B": "blue",
    "w": "white_warm", "d": "blue_dark",
}
WAXWEED = [
    "................",
    "...........B....",
    "..........BbB...",
    ".....ooo..Bwb...",
    "...oolGlo..BB...",
    "..olpGGGlooo....",
    ".olGGgGwbGlGo...",
    ".oGGgGGGGlGGgoo.",
    "oGlGwbGgGGGGGglo",
    "oGGgGGGGgGpGgGGo",
    "ofGGlGgGGGwbGgfo",
    "ofgGGbgfGGgGgffo",
    ".ofgfGgfgffgffo.",
    "..offfgffbfffo..",
    "...ooooooBoooo..",
    ".........b......",
]


def build_waxweed():
    assert len(WAXWEED) == 16 and all(len(r) == 16 for r in WAXWEED)
    img = Image.new("RGBA", (16, 16), TRANSPARENT)
    px = img.load()
    for y, row in enumerate(WAXWEED):
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = c(WW[ch])
    return img


# --------------------------------------------------------------------------

def validate(name, img, size):
    assert img.size == size, (name, img.size)
    pal = set(RGBA)
    d = img.load()
    for px in (d[x, y] for y in range(img.height) for x in range(img.width)):
        assert px[3] in (0, 255), (name, "partial alpha", px)
        assert px[3] == 0 or px in pal, (name, "off-palette", px)


def preview(outdir, outputs):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    S = 8
    bg = (58, 50, 60, 255)  # preview-only backdrop, not shipped
    ups = []
    for name, img in outputs.items():
        up = img.resize((img.width * S, img.height * S), Image.NEAREST)
        flat = Image.new("RGBA", up.size, bg)
        flat.alpha_composite(up)
        stem = name if name.startswith("cinderkin") else f"cinderkin_{name}"
        flat.save(outdir / f"{stem}_8x.png")
        ups.append(flat)
    # in-context check: idle-down frame + icon on grass and dirt tiles at 1:1 scale
    ts = ROOT / "assets/tilesets/farm_tiles.png"
    if ts.exists():
        tiles = Image.open(ts).convert("RGBA")
        scene = Image.new("RGBA", (96, 48))
        for y in range(3):
            for x in range(6):
                i = 7 if y == 2 else (x + y) % 2
                scene.paste(tiles.crop((i * 16, 0, i * 16 + 16, 16)), (x * 16, y * 16))
        sh = outputs["cinderkin"]
        scene.alpha_composite(sh.crop((0, 0, 32, 32)), (8, 8))
        scene.alpha_composite(sh.crop((32 * 4, 32, 32 * 5, 64)), (48, 8))
        scene.alpha_composite(outputs["item_wet_waxweed"], (72, 32))
        up = scene.resize((96 * S, 48 * S), Image.NEAREST)
        up.save(outdir / "cinderkin_scene_8x.png")
        ups.append(up)
    W = max(u.width for u in ups) + 16
    H = sum(u.height + 16 for u in ups) + 16
    allimg = Image.new("RGBA", (W, H), (30, 26, 32, 255))
    y = 16
    for u in ups:
        allimg.alpha_composite(u, (8, y))
        y += u.height + 16
    allimg.save(outdir / "cinderkin_all.png")


def main():
    import gen_creature_sizes   # Tiny-class overworld sheet (same deterministic output)
    outputs = {
        "cinderkin": gen_creature_sizes.build_cinderkin(),
        "cinderkin_portrait": build_portrait(),
        "cinderkin_portrait_defense": build_portrait("defense"),
        "cinderkin_actions": __import__("cinderkin_draw").build_actions(),
        "item_wet_waxweed": build_waxweed(),
    }
    paths = {
        "cinderkin": (ROOT / "assets/sprites/cinderkin.png", (256, 128)),
        "cinderkin_portrait": (ROOT / "assets/portraits/cinderkin_portrait.png", (64, 64)),
        "cinderkin_portrait_defense": (ROOT / "assets/portraits/cinderkin_portrait_defense.png", (64, 64)),
        "cinderkin_actions": (ROOT / "assets/sprites/cinderkin_actions.png", (256, 128)),
        "item_wet_waxweed": (ROOT / "assets/sprites/item_wet_waxweed.png", (16, 16)),
    }
    for k, img in outputs.items():
        path, size = paths[k]
        validate(k, img, size)
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path)
        print("wrote", path.relative_to(ROOT), img.size)
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1], outputs)


if __name__ == "__main__":
    main()
