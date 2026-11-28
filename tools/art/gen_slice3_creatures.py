"""Slice 3 Woodland creatures (procedural, pixel-level, reproducible).

Outputs (relative to repo root):
  assets/portraits/<name>_portrait.png        64x64 bust portraits, transparent background
  assets/sprites/<name>.png                   overworld sheets, drawn by gen_creature_sizes.py
                                              (moss_bun Small 256x128, blue_jay Medium 256x128,
                                              bramble_cub Large 512x256); written here too, identical.
Every opaque pixel comes from tools/art/palette.py (indices 0-41, nothing added); alpha is 0/255.
Usage:  python3 tools/art/gen_slice3_creatures.py [--preview DIR]
"""
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from palette import RGBA, TRANSPARENT  # noqa: E402
from gen_cinderkin import Canvas, depth, shaded, banded  # noqa: E402


# ==========================================================================
# Moss Bun (Critter): lop-eared forest rabbit with a moss cap and a sprout
# ==========================================================================
BUN = ("tan", "sand", "brown_light")          # fur base, light, dark
BELLY = ("cream", "sand")
MOSS = ("moss", "green_light", "green_forest")


def moss_fill(mask, seed=0):
    def f(x, y):
        if (x, y + 1) not in mask:
            return MOSS[2]
        if (x, y - 1) not in mask or (x * 7 + y * 3 + seed) % 11 == 0:
            return MOSS[1]
        return MOSS[0]
    return f


def sprout(cv, x, y, sway=0):
    """Two-leaf sprout growing out of the moss cap, stem base at (x, y)."""
    cv.put(x, y, "green_forest"); cv.put(x, y - 1, "green_forest")
    lx = x + sway
    for p, col in (((lx - 1, y - 2), "green_grass"), ((lx - 2, y - 3), "green_light"),
                   ((lx - 1, y - 3), "green_grass"), ((lx + 1, y - 2), "green_grass"),
                   ((lx + 1, y - 3), "green_light"), ((lx + 2, y - 3), "green_light"),
                   ((lx, y - 2), "green_forest")):
        cv.put(*p, col)
    for p in ((lx - 3, y - 3), (lx - 2, y - 4), (lx - 1, y - 4), (lx + 1, y - 4), (lx + 2, y - 4),
              (lx + 3, y - 3), (lx - 2, y - 2), (lx + 2, y - 2)):
        if p not in cv.px:
            cv.put(*p, "green_dark")


# ==========================================================================
# Blue Jay (Bird): round crested songbird, blue back, white face, black necklace
# ==========================================================================
JAY = ("blue", "blue_light", "blue_dark")
WHITE = ("white_warm", "stone_pale")



# ==========================================================================
# Bramble Cub (Beast): chunky bear cub, cream chest crescent, bramble crown
# ==========================================================================
CUB = ("brown_mid", "brown_light", "brown")
CUB_D = "brown_dark"
MUZ = ("tan", "sand", "brown_light")


def bramble(cv, pts, berries, sway=0):
    """Leafy bramble sprig: leaves (green) + red berries, along given points."""
    for i, (x, y) in enumerate(pts):
        lf = cv.ellipse(x - 1, y - 1, x + 1, y + 1)
        cv.part(lf, lambda xx, yy: "green_grass" if yy < y else "green", outer="green_dark", inner="green_dark")
    for (x, y) in berries:
        x += sway
        cv.put(x, y, "red"); cv.put(x + 1, y, "red"); cv.put(x, y + 1, "red_dark"); cv.put(x + 1, y + 1, "red_dark")
        cv.put(x, y, "pink")


# ==========================================================================
# Portraits (64x64 busts, transparent background)
# ==========================================================================

def portrait_bun():
    cv = Canvas(64, 64)
    body = cv.ellipse(12, 46, 51, 80)
    cv.part(body, banded(body, BUN[1], BUN[0], BUN[2]), outer="outline", inner="outline")
    chest = cv.ellipse(20, 48, 43, 76) & body
    cv.part(chest, lambda x, y: BELLY[1] if x > 37 and y > 54 else BELLY[0], outer=None)
    head = cv.ellipse(9, 10, 54, 52)
    cv.part(head, banded(head, BUN[1], BUN[0], BUN[2]), outer="outline", inner=BUN[2])
    mz = (cv.ellipse(19, 32, 44, 52) | cv.ellipse(12, 36, 26, 50) | cv.ellipse(37, 36, 51, 50)) & head
    cv.part(mz, lambda x, y: BELLY[1] if y > 48 or x > 45 else BELLY[0], outer=None)
    # eyes: big glossy dark beads
    for ex in (17, 38):
        em = cv.ellipse(ex, 22, ex + 8, 33)
        cv.part(em, lambda x, y: "brown_dark" if y > 29 else "outline", outer="outline", inner="outline")
        hl = cv.ellipse(ex + 1, 23, ex + 3, 26)
        cv.part(hl, "white_warm", outer=None)
        cv.put(ex + 6, 30, "white_warm")
    for x, y in ((29, 36), (30, 36), (31, 36), (32, 36), (33, 36), (34, 36), (30, 37), (31, 37), (32, 37), (33, 37)):
        cv.put(x, y, "pink")
    cv.put(30, 36, "white_warm")
    for x, y in ((31, 38), (32, 38), (31, 39), (32, 39), (30, 40), (29, 40), (33, 40), (34, 40)):
        cv.put(x, y, "brown_mid")
    for x, y in ((15, 39), (16, 39), (17, 39), (46, 39), (47, 39), (48, 39)):
        cv.put(x, y, "pink")
    # lop ears hanging down the sides, moss tips
    for s in (0, 1):
        def X(x):
            return x if s == 0 else 63 - x
        e = cv.stroke([(X(17), 13), (X(8), 22), (X(5), 38), (X(6), 52)], 6.5, 5.0)
        tip = {p for p in e if p[1] >= 46}
        bf = banded(e, BUN[1], BUN[0], BUN[2])
        cv.part(e, lambda x, y: moss_fill(tip, 3)(x, y) if (x, y) in tip else bf(x, y),
                outer="outline", inner="outline")
        for y in range(24, 44):
            cv.put(X(8), y, "skin_shadow")
            if y > 28:
                cv.put(X(9), y, "skin_shadow")
    cap = cv.ellipse(18, 6, 45, 18)
    cv.part(cap, moss_fill(cap), outer="green_dark", inner="green_dark")
    for x, y in ((24, 9), (30, 8), (37, 10), (27, 13), (41, 13), (34, 12)):
        cv.put(x, y, "green_pale")
    # sprout (2x scale)
    stem = cv.stroke([(32, 8), (32, 3)], 1.0, 0.8)
    cv.part(stem, "green_forest", outer=None)
    for pts in ([(31, 4), (25, 0.5), (22, 3), (27, 5)], [(33, 4), (39, 0.5), (42, 3), (37, 5)]):
        lf = cv.poly(pts)
        cv.part(lf, lambda x, y: "green_light" if y < 3 else "green_grass", outer="green_dark", inner="green_dark")
    return cv.image()


def portrait_jay():
    cv = Canvas(64, 64)
    for s in (0, 1):
        def X(x):
            return x if s == 0 else 63 - x
        wg = cv.poly([(X(16), 42), (X(3), 50), (X(1), 63.5), (X(20), 63.5)])
        cv.part(wg, banded(wg, JAY[1], JAY[0], JAY[2]), outer="outline", inner="outline")
        for y in (50, 54, 58, 62):
            for x in range(64):
                if (x, y) in wg and (x - 1, y) in wg and (x + 1, y) in wg:
                    cv.put(x, y, "outline")
        for x in range(64):
            if (x, 63) in wg:
                cv.put(x, 63, "white_warm")
    body = cv.ellipse(12, 40, 51, 84)
    cv.part(body, banded(body, JAY[1], JAY[0], JAY[2]), outer="outline", inner="outline")
    chest = cv.ellipse(20, 46, 43, 80) & body
    cv.part(chest, lambda x, y: WHITE[1] if x > 37 else WHITE[0], outer=None)
    # crest: tall tuft rising from behind the crown, leaning back
    cr = cv.poly([(24, 16), (33, 0.5), (37, 0.5), (41, 16)])
    cv.part(cr, banded(cr, JAY[1], JAY[0], JAY[2]), outer="outline", inner=JAY[2])
    for y in (6, 10, 14):
        for x in range(64):
            if (x, y) in cr and (x - 2, y) in cr and (x + 2, y) in cr and (x + y) % 3 == 0:
                cv.put(x, y, JAY[2])
    head = cv.ellipse(12, 10, 51, 50)
    cv.part(head, banded(head, JAY[1], JAY[0], JAY[2]), outer="outline", inner=JAY[2])
    face = cv.ellipse(17, 24, 46, 50) & head
    cv.part(face, lambda x, y: WHITE[1] if x > 41 or y > 47 else WHITE[0], outer=None)
    # black necklace and eye lines
    neck = cv.stroke([(14, 36), (18, 46), (26, 51), (37, 51), (45, 46), (49, 36)], 1.4, 1.4)
    cv.part(neck, "outline", outer=None)
    for ex in (18, 37):
        em = cv.ellipse(ex, 23, ex + 8, 31)
        cv.part(em, "outline", outer="outline", inner="outline")
        hl = cv.ellipse(ex + 2, 24, ex + 3, 26)
        cv.part(hl, "white_warm", outer=None)
        cv.put(ex + 6, 29, "stone")
    for x in range(14, 19):
        cv.put(x, 26, "outline")
    for x in range(45, 50):
        cv.put(x, 26, "outline")
    # bill
    bill = cv.poly([(28, 32), (36, 32), (32, 40)])
    cv.part(bill, lambda x, y: "stone" if y < 34 else "stone_dark", outer="outline", inner="outline")
    for x, y in ((21, 37), (22, 37), (23, 37), (40, 37), (41, 37), (42, 37)):
        cv.put(x, y, "pink")
    return cv.image()


def portrait_cub():
    cv = Canvas(64, 64)
    body = cv.ellipse(5, 44, 58, 90)
    cv.part(body, banded(body, CUB[1], CUB[0], CUB[2]), outer="outline", inner="outline")
    cres = cv.stroke([(17, 54), (24, 59), (32, 60), (40, 59), (47, 54)], 2.4, 2.4) & body
    cv.part(cres, lambda x, y: "sand" if y > 60 else "cream", outer=None)
    for s in (0, 1):
        def X(x):
            return x if s == 0 else 63 - x
        x0, x1 = sorted((X(3), X(21)))
        em = cv.ellipse(x0, 2, x1, 20)
        cv.part(em, banded(em, CUB[1], CUB[0], CUB[2]), outer="outline", inner="outline")
        i0, i1 = sorted((X(7), X(17)))
        im = cv.ellipse(i0, 6, i1, 17)
        cv.part(im, lambda x, y: MUZ[0] if y < 13 else MUZ[2], outer=None)
    head = cv.ellipse(5, 7, 58, 54)
    cv.part(head, banded(head, CUB[1], CUB[0], CUB[2]), outer="outline", inner=CUB[2])
    mz = cv.ellipse(19, 29, 44, 50)
    cv.part(mz, lambda x, y: MUZ[1] if y < 35 else (MUZ[0] if y < 47 else MUZ[2]), outer=CUB[2], inner=CUB[2])
    nose = cv.ellipse(26, 32, 37, 38)
    cv.part(nose, lambda x, y: "stone_dark" if y < 34 and x < 31 else "outline", outer="outline", inner="outline")
    cv.put(28, 33, "stone_light")
    for x, y in ((31, 39), (32, 39), (31, 40), (32, 40), (31, 41), (32, 41), (30, 42), (29, 42), (28, 41),
                 (33, 42), (34, 42), (35, 41)):
        cv.put(x, y, CUB_D)
    for x, y in ((30, 43), (31, 43), (32, 43), (33, 43)):
        cv.put(x, y, "pink")
    for ex in (16, 41):
        em = cv.ellipse(ex, 23, ex + 6, 30)
        cv.part(em, lambda x, y: "brown_dark" if y > 27 else "outline", outer="outline", inner="outline")
        cv.put(ex + 1, 24, "white_warm"); cv.put(ex + 2, 24, "white_warm"); cv.put(ex + 1, 25, "white_warm")
        cv.put(ex + 5, 28, "stone")
    for x, y in ((12, 36), (13, 36), (14, 36), (15, 36), (48, 36), (49, 36), (50, 36), (51, 36)):
        cv.put(x, y, "pink")
    tufts = [(30, 9), (32, 8), (34, 9), (8, 30), (55, 30)]
    for p in tufts:
        if p in head:
            cv.put(*p, CUB[1])
    # bramble crown: leaves + berries across the head top
    vine = cv.stroke([(13, 16), (20, 10), (32, 7), (44, 10), (51, 16)], 1.0, 1.0)
    cv.part(vine, "brown", outer=None)
    for (x, y) in ((15, 13), (22, 8), (30, 6), (38, 7), (46, 10), (50, 15)):
        lf = cv.ellipse(x - 2, y - 2, x + 2, y + 2)
        cv.part(lf, lambda xx, yy, y=y: "green_grass" if yy < y else "green", outer="green_dark", inner="green_dark")
        cv.put(x - 1, y - 1, "green_light")
    for (x, y) in ((18, 11), (26, 6), (34, 5), (42, 7)):
        bm = cv.ellipse(x - 1, y - 1, x + 2, y + 2)
        cv.part(bm, lambda xx, yy, y=y: "red" if yy <= y else "red_dark", outer="outline", inner="outline")
        cv.put(x, y - 1 + 1, "pink")
    return cv.image()


# ==========================================================================

# Overworld sheets are drawn at their size class by gen_creature_sizes.py (moss_bun Small,
# blue_jay Medium, bramble_cub Large 64x64 cells); this script only re-exports them for previews.
def _sheet(name):
    import gen_creature_sizes
    return gen_creature_sizes.BUILDERS[name]()


CREATURES = {n: (lambda n=n: _sheet(n)) for n in ("moss_bun", "blue_jay", "bramble_cub")}
PORTRAITS = {"moss_bun": portrait_bun, "blue_jay": portrait_jay, "bramble_cub": portrait_cub}


def outputs():
    out = {}
    for name, fn in CREATURES.items():
        out[f"assets/sprites/{name}.png"] = fn()
    for name, fn in PORTRAITS.items():
        out[f"assets/portraits/{name}_portrait.png"] = fn()
    return out


def validate(rel, img):
    if "sprites" in rel:
        import gen_creature_sizes
        gen_creature_sizes.validate(Path(rel).stem, img)
        return
    assert img.size == (64, 64), (rel, img.size)
    pal = set(RGBA)
    data = img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata()
    for px in data:
        assert px[3] in (0, 255), (rel, "partial alpha", px)
        assert px[3] == 0 or px in pal, (rel, "off-palette", px)


def main():
    outs = outputs()
    for rel, img in outs.items():
        validate(rel, img)
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(p)
        print("wrote", rel, img.size)
    if "--preview" in sys.argv:
        import preview_slice3_creatures
        preview_slice3_creatures.preview(sys.argv[sys.argv.index("--preview") + 1], outs)


if __name__ == "__main__":
    main()
