"""Creature overworld sheets by size class (procedural / hand-placed pixels, reproducible).

Size classes (see assets/ART_NOTES.md "Creature size classes"):
  Tiny    ~8-12 px body+head (half a tile)   32x32 cell   e.g. cinderkin
  Small   ~16 px (one tile)                  32x32 cell   e.g. moss_bun
  Medium  ~24-32 px (farmer height)          32x32 cell   e.g. blue_jay
  Large   ~48 px+ (2-3 tiles)                64x64 cell   e.g. bramble_cub

Outputs (relative to repo root), all in the Cinderkin layout (8 cols x 4 rows):
  assets/sprites/cinderkin.png     Tiny    256x128  (32x32 cells)
  assets/sprites/moss_bun.png      Small   256x128  (32x32 cells)
  assets/sprites/blue_jay.png      Medium  256x128  (32x32 cells)
  assets/sprites/bramble_cub.png   Large   512x256  (64x64 cells)

Rows: 0 down, 1 left, 2 right (exact mirror of left), 3 up. Cols 0-3 idle, 4-7 walk/move.
Feet on the cell's last row (y = 31 or 63) when grounded; pivot bottom-centre (16, 32) / (32, 64).
Tiny and Small creatures are hand-placed pixel maps (shapes drawn per pixel, never resampled);
Medium and Large use the hard-edged mask engine from gen_cinderkin.py. Palette-only, alpha 0/255.
Portraits are made by gen_cinderkin.py / gen_slice3_creatures.py (unchanged 64x64).
Usage:  python3 tools/art/gen_creature_sizes.py [--preview DIR]
"""
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from palette import RGBA, TRANSPARENT, c  # noqa: E402
from gen_cinderkin import Canvas, shaded, depth  # noqa: E402

DIRS = ("down", "left", "right", "up")
SIZE_CLASS = {"cinderkin": "tiny", "moss_bun": "small", "blue_jay": "medium", "bramble_cub": "large"}
CELL = {"tiny": 32, "small": 32, "medium": 32, "large": 64}


# --------------------------------------------------------------------------
# Pixel-map layers: rows of characters, '.' = leave, '_' = erase, others via legend
# --------------------------------------------------------------------------

def mirror_half(rows):
    """Left-half rows -> full symmetric rows (centre line between the two halves)."""
    return [r + r[::-1] for r in rows]


class PixFrame:
    def __init__(self, size):
        self.size = size
        self.px = {}

    def layer(self, rows, x0, y0, legend):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == ".":
                    continue
                p = (x0 + i, y0 + j)
                assert 0 <= p[0] < self.size and 0 <= p[1] < self.size, ("off-cell pixel", p)
                if ch == "_":
                    self.px.pop(p, None)
                else:
                    v = legend[ch]
                    self.px[p] = v(i, j) if callable(v) else v   # textures use layer-local coords

    def put(self, x, y, name):
        self.px[(x, y)] = name

    def image(self):
        img = Image.new("RGBA", (self.size, self.size), TRANSPARENT)
        d = img.load()
        for (x, y), n in self.px.items():
            d[x, y] = c(n)
        return img


def check_rows(name, rows, w=None):
    ws = {len(r) for r in rows}
    assert len(ws) == 1, (name, "ragged rows", [len(r) for r in rows])
    if w:
        assert ws == {w}, (name, ws)


# ==========================================================================
# TINY: Cinderkin, stage-2 "base" look simplified (cat-like kit with sugar-glider eyes, ears and
# membranes, plus fire). Body+head ~12 px; ear flames, crest, tail extend. Grey tousled fur,
# cream muzzle/chest, big amber eyes, pointed ears with orange insides and flame tips, flame
# crest, flame tail, small orange membranes at the shoulders.
# ==========================================================================
def fur(kind):
    """Soft tousled grey fur (hedgehog hint only): light base with sparse darker flecks; side view
    shades the lower rows. Coordinates are layer-local."""
    def f(x, y):
        if kind == "side" and y >= 9:
            return "stone" if (x * 5 + y * 3) % 9 else "stone_dark"
        if (x * 5 + y * 3) % 9 == 0:
            return "stone"
        if (x + y * 2) % 11 == 0:
            return "stone_pale"
        return "stone_light"
    return f


CK = {
    "O": "outline", "s": "stone_light", "S": "stone_pale", "d": "stone", "k": "stone_dark",
    "b": "brown_mid", "q": "brown", "c": "cream", "n": "sand", "e": "ember_glow", "a": "ember_amber",
    "r": "ember_orange", "y": "ember_yellow", "D": "ember_deep", "W": "ember_cream", "R": "red_dark",
    "p": "pink", "w": "white_warm", "t": "tan", "m": "brown_mid", "x": "skin_shadow",
}
CK_FQ = dict(CK, Q=fur("front"))
CK_SQ = dict(CK, Q=fur("side"))

# front (down) body, left half (8 cols) mirrored -> 16 wide; drawn at cell x 8, rows y 16..30.
# Pointed ears with orange insides at the top corners, big amber eyes, cream muzzle + chest ruff.
CK_FRONT = mirror_half([
    "........",
    "........",
    "........",
    ".OeO....",
    ".OeaO...",
    "OOeaaOOO",
    "OsOeaOss",
    "OssOOOss",
    "OsaWasss",
    "OsaOassc",
    "OsaOaccp",
    "OsrOrccm",
    ".OsssccW",
    "..OcWcWc",
    "...OcWcc",
])
# back (up): ears with glowing rims from behind, tousled fur
CK_BACK = mirror_half([
    "........",
    "........",
    "........",
    ".OsO....",
    ".OseO...",
    "OOseeOOO",
    "OQOseOQQ",
    "OQQOOOQQ",
    "OQQQQQQQ",
    "OQQQQQQQ",
    "OQQQQQQQ",
    "OQQQQQQQ",
    ".OQQQQQQ",
    "..OQQQQQ",
    "...OQQQQ",
])
# little gliding membranes at the shoulders (left half, 12 cols x 7 rows; x 4..15, drawn under the body)
MEMB_F = mirror_half([r + "...." for r in [
    "....RRRR",
    "...RaaeR",
    "..RaareR",
    ".RaarreR",
    "RaareeRR",
    "RaRRaRR.",
    "RR..RR..",
]])
CK_FEET_FRONT = {   # row y=31 (and lifted foot at y=30); x relative to cell x 8
    None: [(".RROttOOOOttORR.", 0)],
    "L": [("....tt..........", -1), (".RRO__OOOOttORR.", 0)],
    "R": [("..........tt....", -1), (".RROttOOOO__ORR.", 0)],
}
# forehead flame crest (5 rows), 4 phases of flicker; cell x 14, y 15
CK_CREST = [
    ["..y.", ".yy.", "RyaR", ".Rr.", ".RR."],
    [".y..", ".yy.", ".yaR", ".Rr.", ".RR."],
    ["..y.", ".yy.", "RyaR", ".Rr.", ".RR."],
    ["...y", ".yy.", "RayR", ".Rr.", ".RR."],
]
# small flame burst on each ear tip (3 rows x 4 cols), left ear; right ear is the mirror
CK_EARFLAME = [
    [".y..", ".yaR", "RraR"],
    ["y...", ".ya.", "RraR"],
    [".y..", ".yaR", "RraR"],
    ["..y.", ".yaR", "RraR"],
]
# big flame tail curling up behind the right side (front view); cell x 21, y 14
_TF = ["..R....", ".RyR.R.", ".RyRRyR", "RyWyRyR", "RyWyyrR", "RryyarR", ".RrarR.", ".RDrR..", "RDrR...", "DRR...."]
CK_TAIL_F = [
    _TF,
    [".R.....", "RyR..R.", "RyRRRyR", "RyWyRyR", "RyWyyrR", "RryyarR", ".RrarR.", ".RDrR..", "RDrR...", "DRR...."],
    ["...R...", "..RyRR.", ".RyRRyR", "RyWyyyR", "RyWyyrR", "RryyarR", ".RrarR.", ".RDrR..", "RDrR...", "DRR...."],
    ["..R..R.", ".RyRRyR", ".RyRRyR", "RyWyRrR", "RyWyyrR", "RryyarR", ".RrarR.", ".RDrR..", "RDrR...", "DRR...."],
]

# side (left-facing) body, 16 wide, drawn at cell x 6, y 16..30
CK_SIDE = [
    "..O.............",
    "..OO............",
    "..OeO...........",
    "..OeaOOOOOO.....",
    ".OOeaOQQQQQQO...",
    ".OsOeOQQQQQQQO..",
    "OsOOOOQQQQQQQQO.",
    "OsaWasQQQQQQQQQO",
    "OsaOasQQQQQQQQQO",
    "pcaOasQQQQQQQQQO",
    "OcrOrsOQQQQQQQO.",
    ".OcncOeaaaeaOO..",
    "..OOnOReeeeR....",
    "...OnORRRRR.....",
    "...OO...........",
]
MEMB_S = [   # flank membrane, over the body; cell x 13, y 24
    ".RRRR.",
    "RaaaeR",
    "RaeerR",
    ".RrrR.",
]
CK_FEET_SIDE = {   # rows y=30..31 relative to cell x 6 (near + far legs)
    0: ["...Ot.....Ot....", "..OttO...OttO..."],
    1: ["..Ot.......Ot...", ".OttO.....OttO.."],
    2: ["....Ot...Ot.....", "...OttO.OttO...."],
}
# side tail: big plume curling up behind (right); cell x 19, y 12
_TS = ["...R....", "..RyR.R.", "..RyRRyR", ".RyWyRyR", ".RyWyyrR", ".RryyarR", "RryarR..", "RrarR...", "RDrR....", "DRR....."]
CK_TAIL_S = [
    _TS,
    ["..R.....", ".RyR..R.", ".RyRRRyR", ".RyWyRyR", ".RyWyyrR", ".RryyarR", "RryarR..", "RrarR...", "RDrR....", "DRR....."],
    ["....R...", "...RyRR.", "..RyRRyR", ".RyWyyyR", ".RyWyyrR", ".RryyarR", "RryarR..", "RrarR...", "RDrR....", "DRR....."],
    ["...R..R.", "..RyRRyR", "..RyRRyR", ".RyWyRrR", ".RyWyyrR", ".RryyarR", "RryarR..", "RrarR...", "RDrR....", "DRR....."],
]
CK_CREST_S = [   # forehead flame behind the ear on the crown; cell x 11, y 15
    ["..y.", ".yy.", "RyaR", ".Rr."],
    [".y..", ".yy.", ".yaR", ".Rr."],
    ["..y.", ".yy.", "RyaR", ".Rr."],
    ["...y", ".yy.", "RayR", ".Rr."],
]


def cinderkin_frame(view, phase, bob, step):
    f = PixFrame(32)
    if view in ("down", "up"):
        tail = CK_TAIL_F[phase]
        if view == "down":
            f.layer(tail, 24, 19 + bob, CK)
        f.layer(MEMB_F, 4, 22 + bob, CK)
        f.layer(CK_BACK if view == "up" else CK_FRONT, 8, 16 + bob, CK_FQ)
        for row, dy in CK_FEET_FRONT[step]:
            f.layer([row], 8, 31 + dy, CK)
        if view == "down" and phase == 3 and step is None:   # blink: lids closed
            for x in (10, 11, 12, 19, 20, 21):
                f.put(x, 24 + bob, "stone_light"); f.put(x, 25 + bob, "stone_light")
                f.put(x, 26 + bob, "outline"); f.put(x, 27 + bob, "stone_light")
        f.layer(CK_CREST[phase][1:], 14, 18 + bob, CK)
        f.layer(CK_EARFLAME[phase][1:], 8, 17 + bob, CK)
        f.layer([r[::-1] for r in CK_EARFLAME[(phase + 2) % 4][1:]], 20, 17 + bob, CK)
        if view == "up":
            f.layer([r[::-1] for r in tail], 1, 19 + bob, CK)   # tail seen in front, over the back
    else:
        f.layer(CK_TAIL_S[phase], 19, 12 + bob, CK)
        f.layer(CK_SIDE, 6, 16 + bob, CK_SQ)
        f.layer(MEMB_S, 13, 24 + bob, CK)
        f.layer(CK_FEET_SIDE[step], 6, 30, CK)
        if phase == 3 and step == 0:   # blink
            for x in (8, 9, 10):
                f.put(x, 23 + bob, "stone_light"); f.put(x, 24 + bob, "stone_light")
                f.put(x, 25 + bob, "outline"); f.put(x, 26 + bob, "stone_light")
        f.layer(CK_CREST_S[phase], 12, 15 + bob, CK)
        f.layer(CK_EARFLAME[phase], 7, 15 + bob, CK)
    return f


def build_cinderkin():
    sheet = Image.new("RGBA", (256, 128), TRANSPARENT)
    idle = [(0, None, 0), (0, None, 0), (1, None, 0), (1, None, 0)]
    walk_f = [(1, "R", 1), (0, None, 0), (1, "L", 2), (0, None, 0)]
    for r, d in enumerate(DIRS):
        for i in range(8):
            ph = i % 4
            if d in ("down", "up"):
                bob, st, _ = (idle + walk_f)[i]
                img = cinderkin_frame(d, ph, bob, st).image()
            else:
                bob, _, st = (idle + walk_f)[i]
                img = cinderkin_frame("left", ph, bob, st).image()
                if d == "right":
                    img = img.transpose(Image.FLIP_LEFT_RIGHT)
            sheet.alpha_composite(img, (i * 32, r * 32))
    return sheet


# ==========================================================================
# SMALL: Moss Bun (lop-eared forest rabbit, moss cap with a sprout). ~16 px, one tile.
# ==========================================================================
BN = {
    "O": "outline", "t": "tan", "T": "sand", "b": "brown_light", "B": "brown_mid", "c": "cream",
    "n": "sand", "M": "moss", "L": "green_light", "F": "green_forest", "K": "green_dark",
    "G": "green_grass", "w": "white_warm", "W": "stone_pale", "p": "pink", "x": "skin_shadow",
}
# front body (no feet), left half mirrored; cell x 8, top y 15 (rows 0..14 -> y 15..29)
BN_FRONT = mirror_half([
    ".....LL.",
    "....KGGF",
    "...KKMLF",
    "..KMLMMM",
    ".OKMMFMF",
    "OtBKTTTT",
    "OtBtTttt",
    "OtBtwttt",
    "OtBtOttt",
    "ObBttpcc",
    "MMBttccp",
    "FKOOtccB",
    "..OttTcc",
    "..OttTcc",
    "..ObtTnc",
])
BN_BACK = mirror_half([
    ".....LL.",
    "....KGGF",
    "...KKMLF",
    "..KMLMMM",
    ".OKMMFMF",
    "OtOKMFMM",
    "OtOtTMFM",
    "OtOtTtMt",
    "OtOtTttt",
    "ObOtttbt",
    "MMOtttbb",
    "FKOOtMMM",
    "..OtMLMO",
    "..OtbOww",
    "..ObtOwW",
])
BN_FEET_FRONT = {"stand": "..OcnOOO", "tuck": "...OcnOO"}
BN_FEET_BACK = {"stand": "..OnnOOO", "tuck": "...OnnOO"}

# side (left-facing): head front-left, lop ear down the cheek, moss saddle, cottontail; cell x 7, y 15
BN_SIDE = [
    "....LL..L.......",
    "...KGGFGL.......",
    "..KKMLFK........",
    ".KMLMMMK........",
    ".OMMFMFMK.......",
    "OtTKTTKbO.......",
    "OtTtTBtbO.......",
    "OtwttBtbOOOO....",
    "OtOttBtbtMMLO...",
    "pttccBtbMMLMMO..",
    "OBccOBMMMFMMtO..",
    ".OcnOMMOttttttOO",
    "..OOOFFttttttOwwO",
    "....OtttttttOwwWO",
    "....OctttttbOOWO.",
]
BN_FEET_SIDE = {   # last row y=30..31, cell x 7
    "stand": ["....OcnOtTttbOO.", "...OccOOOccccO..."],
    "stretch": ["...OcnOOtTttbbOO", "..OccO...OOccccO"],
    "tuck": ["....OcnOOccccOO.", ".....OOOOOOOO..."],
}


def bun_frame(view, phase, bob, pose, lift):
    f = PixFrame(32)
    y0 = 15 + bob - lift
    if view in ("down", "up"):
        body = BN_BACK if view == "up" else BN_FRONT
        feet = (BN_FEET_BACK if view == "up" else BN_FEET_FRONT)["tuck" if pose == "tuck" else "stand"]
        y0 += 1   # front/back maps have one feet row (y = 31) instead of the side view's two
        f.layer(body, 8, y0, BN)
        f.layer(mirror_half([feet]), 8, 31 - lift, BN)
        if view == "down":
            if phase == 3 and pose is None:   # blink
                for x in (12, 19):
                    f.put(x, y0 + 7, "tan"); f.put(x, y0 + 8, "outline")
            if phase == 1 and pose is None:   # nose twitch
                f.put(15, y0 + 10, "skin_shadow"); f.put(16, y0 + 10, "skin_shadow")
        sw = [0, 0, 1, 0][phase] if pose is None else (1 if pose == "stretch" else -1 if pose == "tuck" else 0)
        if sw:   # sprout sway: shift the two top leaf rows
            f.layer(["_" * 6], 13, y0, BN)
            f.layer([".LL..L" if sw > 0 else "L..LL."], 13, y0, BN)
    else:
        f.layer(BN_SIDE, 7, y0, BN)
        f.layer(BN_FEET_SIDE[pose or "stand"], 7, 30 - lift, BN)
        if phase == 3 and pose is None:
            f.put(9, y0 + 7, "tan"); f.put(9, y0 + 8, "outline")
        if phase == 1 and pose is None:
            f.put(7, y0 + 9, "skin_shadow")
    return f


BUN_IDLE = [(0, None, 0), (0, None, 0), (1, None, 0), (1, None, 0)]
# hop: crouch -> push off (stretched, 2 px up) -> airborne (tucked, 3 px up) -> land
BUN_WALK = [(1, None, 0), (0, "stretch", 2), (0, "tuck", 3), (0, None, 1)]


def build_moss_bun():
    sheet = Image.new("RGBA", (256, 128), TRANSPARENT)
    for r, d in enumerate(DIRS):
        for i, (bob, pose, lift) in enumerate(BUN_IDLE + BUN_WALK):
            img = bun_frame("left" if d == "right" else d, i % 4, bob, pose, lift).image()
            if d == "right":
                img = img.transpose(Image.FLIP_LEFT_RIGHT)
            sheet.alpha_composite(img, (i * 32, r * 32))
    return sheet


# ==========================================================================
# MEDIUM: Blue Jay. ~24 px including the crest (low end of Medium; birds sit small).
# Same identity as the slice-3 jay (blue, white face + belly, black necklace, wing bars,
# pointed crest), re-laid out for a 24 px bird: head 12 px, body 12 px, legs 3 px.
# ==========================================================================
JAY = ("blue", "blue_light", "blue_dark")
JWHITE = ("white_warm", "stone_pale")


def _bead(cv, x, y, h=2, blink=False):
    if blink:
        cv.put(x, y + h - 1, "outline"); cv.put(x + 1, y + h - 1, "outline")
        return
    for yy in range(y, y + h):
        cv.put(x, yy, "outline"); cv.put(x + 1, yy, "outline")
    cv.put(x, y, "white_warm")


def _bars(cv, mask, step=3):
    ys = sorted({y for _, y in mask})
    for y in ys[1::step]:
        for x in range(cv.w):
            if (x, y) in mask and (x - 1, y) in mask and (x + 1, y) in mask:
                cv.put(x, y, "outline")


def jay_front(phase, b, pose, back):
    cv = Canvas(32, 32)
    flap = {None: 0, "up": 2, "out": 1}.get(pose, 0)
    if back:   # tail fan below the body, seen from behind
        tl = cv.poly([(13, 25 + b), (18, 25 + b), (20, 31), (11, 31)])
        cv.part(tl, lambda x, y: JAY[2] if y % 3 == 0 else JAY[0], outer="outline")
        for x in range(12, 20):
            cv.put(x, 30, "white_warm")
    for lx in (13, 18):   # legs (tucked while hopping)
        if pose is None:
            cv.put(lx, 29, "stone_dark"); cv.put(lx, 30, "stone_dark")
            for dx in (-1, 0, 1):
                cv.put(lx + dx, 31, "stone_dark")
        else:
            cv.put(lx, 29, "stone_dark"); cv.put(lx + (1 if lx < 16 else -1), 30, "stone_dark")
    for sd in (0, 1):
        def X(x):
            return x if sd == 0 else 31 - x
        if flap == 0:
            pts = [(X(10), 18 + b), (X(8), 20 + b), (X(8), 27 + b), (X(11), 28 + b)]
        elif flap == 1:
            pts = [(X(10), 18 + b), (X(4), 19 + b), (X(2), 23 + b), (X(6), 25 + b), (X(10), 27 + b)]
        else:
            pts = [(X(10), 19 + b), (X(5), 13 + b), (X(2), 10 + b), (X(3), 16 + b), (X(7), 22 + b), (X(10), 25 + b)]
        wg = cv.poly(pts)
        cv.part(wg, shaded(wg, *JAY), outer="outline", inner="outline")
        _bars(cv, wg, 3)
        for p in sorted(wg, key=lambda p: (-p[1], p[0]))[:2]:
            cv.put(*p, "white_warm")
    body = cv.ellipse(10, 17 + b, 21, 29)
    cv.part(body, shaded(body, *JAY), outer="outline", inner="outline")
    if not back:
        bl = cv.ellipse(12, 20 + b, 19, 29) & body
        cv.part(bl, lambda x, y: JWHITE[1] if (x, y + 1) not in bl or x >= 18 else JWHITE[0], outer=None)
    cs = [0, 0, 1, 1][phase] if pose is None else (-1 if flap == 2 else 0)
    top = 7 + b + (1 if b else 0)
    cr = cv.poly([(13, 13 + b), (16 + cs, top), (17 + cs, top), (19, 13 + b)])
    cv.part(cr, lambda x, y: JAY[1] if x <= 15 + cs else JAY[0], outer="outline", inner=JAY[2])
    head = cv.ellipse(10, 10 + b, 21, 21 + b)
    cv.part(head, shaded(head, *JAY), outer="outline", inner=JAY[2])
    if not back:
        face = cv.ellipse(11, 14 + b, 20, 21 + b) & head
        cv.part(face, JWHITE[0], outer=None)
        for x, y in ((11, 18), (11, 19), (12, 20), (13, 21), (14, 21), (15, 21), (16, 21), (17, 21),
                     (18, 21), (19, 20), (20, 19), (20, 18)):
            cv.put(x, y + b, "outline")
        bl = phase == 2 and pose is None
        _bead(cv, 12, 15 + b, 2, bl); _bead(cv, 18, 15 + b, 2, bl)
        cv.put(15, 17 + b, "stone_dark"); cv.put(16, 17 + b, "stone_dark")
        cv.put(15, 18 + b, "outline"); cv.put(16, 18 + b, "stone")
        cv.put(13, 19 + b, "pink"); cv.put(18, 19 + b, "pink")
    else:
        for y in (13, 16):
            for x in range(13, 19):
                if (x, y + b) in head:
                    cv.put(x, y + b, JAY[2])
        for x in range(12, 20):
            if (x, 26 + b) in body:
                cv.put(x, 26 + b, "outline")
    return cv


def jay_side(phase, b, pose):
    cv = Canvas(32, 32)
    flap = {None: 0, "up": 2, "out": 1}.get(pose, 0)
    tf = [0, 0, -1, 0][phase] if pose is None else (1 if flap == 2 else 0)
    tail = cv.poly([(19, 23 + b), (28, 20 + b + tf), (29, 23 + b + tf), (21, 27 + b)])
    cv.part(tail, lambda x, y: JAY[2] if (x, y + 1) not in tail else JAY[0], outer="outline")
    for x in (22, 25):
        for y in range(16, 30):
            if (x, y) in tail:
                cv.put(x, y, "outline")
    cv.put(28, 21 + b + tf, "white_warm"); cv.put(28, 22 + b + tf, "white_warm")
    for lx in (13, 16):
        if pose is None:
            for y in (28, 29, 30):
                cv.put(lx, y, "stone_dark")
            for dx in (-2, -1, 0):
                cv.put(lx + dx, 31, "stone_dark")
        else:
            cv.put(lx, 28, "stone_dark"); cv.put(lx + 1, 29, "stone_dark")
    body = cv.ellipse(8, 17 + b, 22, 29)
    cv.part(body, shaded(body, *JAY), outer="outline", inner="outline")
    bl = cv.ellipse(7, 21 + b, 15, 29) & body
    cv.part(bl, lambda x, y: JWHITE[1] if (x, y + 1) not in bl else JWHITE[0], outer=None)
    if flap == 0:
        pts = [(12, 19 + b), (19, 19 + b), (24, 24 + b), (18, 27 + b), (13, 24 + b)]
    elif flap == 1:
        pts = [(12, 19 + b), (18, 14 + b), (24, 15 + b), (21, 20 + b), (14, 23 + b)]
    else:
        pts = [(12, 19 + b), (15, 11 + b), (20, 8 + b), (20, 13 + b), (16, 21 + b)]
    wg = cv.poly(pts)
    cv.part(wg, shaded(wg, *JAY), outer="outline", inner="outline")
    _bars(cv, wg, 3)
    for p in sorted(wg, key=lambda p: (p[1] if flap == 2 else -p[0], p[0]))[:2]:
        cv.put(*p, "white_warm")
    cs = [0, 0, 1, 1][phase] if pose is None else (1 if flap else 0)
    top = 7 + b + (1 if b else 0)
    cr = cv.poly([(8, 13 + b), (14 + cs, top), (15 + cs, top + 2), (14, 14 + b)])
    cv.part(cr, shaded(cr, *JAY), outer="outline", inner=JAY[2])
    head = cv.ellipse(4, 10 + b, 15, 21 + b)
    cv.part(head, shaded(head, *JAY), outer="outline", inner="outline")
    face = cv.ellipse(3, 14 + b, 11, 21 + b) & head
    cv.part(face, JWHITE[0], outer=None)
    for x, y in ((4, 18), (5, 20), (6, 21), (7, 21), (8, 21), (9, 20), (10, 19), (11, 17), (11, 18)):
        cv.put(x, y + b, "outline")
    if phase == 2 and pose is None:
        cv.put(6, 15 + b, "outline"); cv.put(7, 15 + b, "outline")
    else:   # 2x2 bead with a blue-lit top so it reads on the white face
        for x, y in ((6, 14), (7, 14), (6, 15), (7, 15)):
            cv.put(x, y + b, "outline")
        cv.put(7, 14 + b, "blue_light")
    for x, y, col in ((4, 16, "stone_dark"), (3, 16, "stone_dark"), (2, 17, "outline"),
                      (3, 17, "stone"), (4, 17, "stone_dark")):
        cv.put(x, y + b, col)
    cv.put(8, 18 + b, "pink")
    return cv


def _lifted(img, lift):
    if not lift:
        return img
    assert img.crop((0, 0, img.width, lift)).getbbox() is None, "hop clips the frame top"
    out = Image.new("RGBA", img.size, TRANSPARENT)
    out.alpha_composite(img, (0, -lift))
    return out


JAY_IDLE = [(0, None, 0), (0, None, 0), (1, None, 0), (1, None, 0)]
# hop-flutter: crouch -> wings out, 2 px up -> wings high, 3 px up -> wings out, landing
JAY_WALK = [(1, None, 0), (0, "out", 2), (0, "up", 3), (0, "out", 1)]


def build_blue_jay():
    sheet = Image.new("RGBA", (256, 128), TRANSPARENT)
    for r, d in enumerate(DIRS):
        for i, (b, pose, lift) in enumerate(JAY_IDLE + JAY_WALK):
            ph = i % 4
            cv = jay_front(ph, b, pose, d == "up") if d in ("down", "up") else jay_side(ph, b, pose)
            img = _lifted(cv.image(), lift)
            if d == "right":
                img = img.transpose(Image.FLIP_LEFT_RIGHT)
            sheet.alpha_composite(img, (i * 32, r * 32))
    return sheet


# ==========================================================================
# LARGE: Bramble Cub (bear cub, cream chest crescent, bramble crown). ~48 px, 64x64 cell.
# Redrawn at Large size with more form shading, fur clumps, toe pads and claws, a fuller crown.
# ==========================================================================
from gen_cinderkin import banded  # noqa: E402

CUB = ("brown_mid", "brown_light", "brown")      # base, light, dark
CUB_DEEP = "brown_dark"
MUZ = ("tan", "sand", "brown_light")


def cub_fill(mask):
    """Large-form fur: banded light/base/dark + 1px rim light on top edges + deep shadow at the bottom."""
    band = banded(mask, CUB[1], CUB[0], CUB[2], deep=CUB_DEEP, k=0.3)

    def f(x, y):
        if (x, y + 1) not in mask:
            return CUB_DEEP
        if (x, y - 1) not in mask and (x, y - 2) not in mask:
            return CUB[1]
        return band(x, y)
    return f


def fur_clumps(cv, mask, seed=0, col=None):
    """Scattered 2px fur strokes (darker hooks) inside a mask, deterministic."""
    col = col or CUB[2]
    for (x, y) in sorted(mask):
        h = (x * 73856093 ^ y * 19349663 ^ seed * 83492791) & 0xFFFF
        if h % 29 == 0 and (x + 1, y + 1) in mask and (x, y + 2) in mask:
            if cv.px.get((x, y)) in (CUB[0], CUB[1]):
                cv.put(x, y, col); cv.put(x + 1, y + 1, col)


def bramble64(cv, leaves, berries, sway=0):
    for i, (x, y) in enumerate(leaves):
        x += sway if i % 2 else 0
        lf = cv.ellipse(x - 2, y - 1.5, x + 2, y + 1.5)
        cv.part(lf, lambda xx, yy, y=y: "green_light" if yy < y - 0.5 else ("green_grass" if yy <= y else "green"),
                outer="green_dark", inner="green_dark")
        cv.put(x, y, "green_forest")
    for (x, y) in berries:
        x += sway
        bm = cv.ellipse(x - 1, y - 1, x + 1, y + 1)
        cv.part(bm, lambda xx, yy: "red" if yy <= y else "red_dark", outer="outline", inner="outline")
        cv.put(x - 1 if (x - 1, y - 1) in bm else x, y - 1, "pink")


def cub_front64(phase, b, step, back):
    cv = Canvas(64, 64)
    if not back:   # hind paws peeking out under the belly
        for fx in (13, 41):
            pm = cv.ellipse(fx, 55, fx + 9, 63)
            cv.part(pm, lambda x, y: CUB[2] if y < 62 else CUB_DEEP, outer="outline")
    body = cv.ellipse(10, 34 + b, 53, 63)
    cv.part(body, cub_fill(body), outer="outline", inner="outline")
    fur_clumps(cv, body, 3)
    if back:
        tl = cv.ellipse(28, 50 + b, 35, 56 + b)
        cv.part(tl, lambda x, y: CUB[1] if y < 53 + b else CUB[0], outer="outline", inner="outline")
        for fx in (13, 41):
            pm = cv.ellipse(fx, 56, fx + 10, 63)
            cv.part(pm, lambda x, y: CUB[2] if y < 62 else CUB_DEEP, outer="outline", inner="outline")
            for k in (2, 5, 8):   # pads on the soles
                cv.put(fx + k, 62, MUZ[0]); cv.put(fx + k, 61, MUZ[0])
    else:
        # cream crescent on the chest
        cres = (cv.ellipse(20, 42 + b, 43, 58 + b) - cv.ellipse(20, 38 + b, 43, 54 + b)) & body
        cv.part(cres, lambda x, y: "sand" if y >= 57 + b else "cream", outer=None)
        for x in (25, 29, 34, 38):   # fluffy lower edge
            if (x, 58 + b) in body:
                cv.put(x, 58 + b, "cream")
        # front paws (step lifts one); toe lines, claws, pads
        for fx, sd in ((17, "L"), (36, "R")):
            lift = 3 if step == sd else 0
            pm = cv.ellipse(fx, 51 - lift + b // 2, fx + 10, 63 - lift)
            cv.part(pm, cub_fill(pm), outer="outline", inner="outline")
            for k in (3, 7):
                cv.put(fx + k, 61 - lift, CUB_DEEP); cv.put(fx + k, 62 - lift, CUB_DEEP)
            for k in (2, 5, 8):
                cv.put(fx + k, 63 - lift, "stone_pale")
    # ears
    ef = [0, 0, 0, 1][phase] if step is None else 0
    for sd in (0, 1):
        def X(x):
            return x if sd == 0 else 63 - x
        x0, x1 = sorted((X(9), X(22)))
        dy = ef if sd == 1 else 0
        em = cv.ellipse(x0, 15 + b + dy, x1, 28 + b)
        cv.part(em, cub_fill(em), outer="outline", inner="outline")
        if not back:
            i0, i1 = sorted((X(12), X(19)))
            im = cv.ellipse(i0, 18 + b + dy, i1, 26 + b)
            cv.part(im, lambda x, y: MUZ[2] if y > 24 + b else MUZ[0], outer=None)
    head = cv.ellipse(10, 18 + b, 53, 51 + b)
    cv.part(head, cub_fill(head), outer="outline", inner=CUB[2])
    # cheek fur tufts breaking the outline
    for sd in (0, 1):
        def X(x):
            return x if sd == 0 else 63 - x
        for x, y in ((10, 38), (9, 40), (10, 42), (11, 44)):
            cv.put(X(x), y + b, "outline")
        cv.put(X(11), 40 + b, CUB[2]); cv.put(X(11), 39 + b, CUB[0])
    fur_clumps(cv, head, 5)
    if not back:
        mz = cv.ellipse(21, 35 + b, 42, 50 + b)
        cv.part(mz, lambda x, y: MUZ[2] if (x, y + 1) not in mz else (MUZ[1] if y < 39 + b else MUZ[0]),
                outer=CUB[2], inner=CUB[2])
        nose = cv.ellipse(27, 36 + b, 36, 41 + b)
        cv.part(nose, lambda x, y: "outline", outer=None)
        cv.put(29, 37 + b, "stone"); cv.put(30, 37 + b, "stone_light"); cv.put(29, 38 + b, "stone")
        for y in (42, 43):
            cv.put(31, y + b, CUB_DEEP); cv.put(32, y + b, CUB_DEEP)
        for x, y in ((27, 44), (28, 45), (29, 45), (30, 44), (33, 44), (34, 45), (35, 45), (36, 44)):
            cv.put(x, y + b, CUB_DEEP)
        if phase in (1, 2) and step is None:   # little tongue blep
            cv.put(31, 45 + b, "pink"); cv.put(32, 45 + b, "pink"); cv.put(31, 46 + b, "red"); cv.put(32, 46 + b, "pink")
        bl = phase == 3 and step is None
        for ex in (20, 41):
            if bl:
                for x in (ex - 1, ex, ex + 1, ex + 2):
                    cv.put(x, 33 + b, "outline")
                cv.put(ex - 1, 32 + b, CUB[0]); cv.put(ex + 2, 32 + b, CUB[0])
            else:
                for yy in range(30, 35):
                    cv.put(ex, yy + b, "outline"); cv.put(ex + 1, yy + b, "outline")
                cv.put(ex, 31 + b, "white_warm"); cv.put(ex + 1, 34 + b, "stone_dark")
        for x in (15, 16, 17, 46, 47, 48):
            cv.put(x, 40 + b, "pink"); cv.put(x, 41 + b, "pink" if x in (16, 47) else "red")
            if x in (15, 17, 46, 48):
                cv.put(x, 41 + b, CUB[0])
        # brow fur
        for x, y in ((19, 28), (20, 27), (21, 27), (42, 27), (43, 27), (44, 28)):
            cv.put(x, y + b, CUB[2])
    else:
        # back of the head: darker nape fur and a lighter crown stripe
        for x, y in ((26, 46), (27, 47), (30, 48), (33, 48), (36, 47), (37, 46)):
            cv.put(x, y + b, CUB[2])
    sw = [0, 0, 1, 0][phase] if step is None else 0
    bramble64(cv, [(19, 24 + b), (25, 20 + b), (31, 19 + b), (38, 20 + b), (44, 24 + b)],
              [(28, 18 + b), (35, 18 + b), (22, 21 + b)], sw)
    return cv


def cub_side64(phase, b, step):
    cv = Canvas(64, 64)
    lx = {None: (0, 0), 1: (-4, 4), 2: (4, -4)}[step]
    for fx in (17 + lx[1], 41 + lx[0]):   # far legs (darker)
        lm = cv.rect(fx, 47, fx + 8, 63) | cv.ellipse(fx - 1, 44, fx + 9, 52)
        cv.part(lm, lambda x, y: CUB_DEEP if y >= 62 else CUB[2], outer="outline")
    tl = cv.ellipse(51, 31 + b, 58, 38 + b)
    cv.part(tl, lambda x, y: CUB[1] if y < 34 + b else CUB[0], outer="outline")
    body = cv.ellipse(11, 26 + b, 58, 57 + b)
    cv.part(body, cub_fill(body), outer="outline", inner="outline")
    fur_clumps(cv, body, 7)
    for x, y in ((28, 27), (29, 27), (30, 27), (38, 27), (39, 27), (31, 28), (40, 28)):   # hump highlight
        if (x, y + b) in body:
            cv.put(x, y + b, CUB[1])
    for fx in (19 + lx[0], 43 + lx[1]):   # near legs
        lm = cv.rect(fx, 48 + b, fx + 8, 63) | cv.ellipse(fx - 2, 42 + b, fx + 10, 54 + b)
        cv.part(lm, cub_fill(lm), outer="outline", inner="outline")
        for k in (2, 5):
            cv.put(fx + k, 62, CUB_DEEP); cv.put(fx + k, 63, CUB_DEEP)
        cv.put(fx, 63, "stone_pale"); cv.put(fx + 1, 63, "stone_pale")
    # ear, head, muzzle
    ed = [0, 0, 0, 1][phase] if step is None else 0
    ear = cv.ellipse(17, 14 + b + ed, 28, 25 + b)
    cv.part(ear, cub_fill(ear), outer="outline", inner="outline")
    ie = cv.ellipse(20, 17 + b + ed, 25, 23 + b)
    cv.part(ie, MUZ[0], outer=None)
    head = cv.ellipse(4, 18 + b, 36, 47 + b)
    cv.part(head, cub_fill(head), outer="outline", inner="outline")
    fur_clumps(cv, head, 11)
    for x, y in ((35, 36), (36, 38), (36, 40)):   # neck ruff tufts
        cv.put(x, y + b, CUB[2])
    mz = cv.ellipse(0, 31 + b, 17, 45 + b)
    cv.part(mz, lambda x, y: MUZ[2] if (x, y + 1) not in mz else (MUZ[1] if y < 35 + b else MUZ[0]),
            outer="outline", inner=CUB[2])
    nose = cv.ellipse(0, 32 + b, 4, 36 + b)
    cv.part(nose, "outline", outer=None)
    cv.put(1, 33 + b, "stone"); cv.put(2, 33 + b, "stone_light")
    for x, y in ((3, 40), (4, 41), (5, 41), (6, 41), (7, 40), (8, 40)):
        cv.put(x, y + b, CUB_DEEP)
    if phase in (1, 2) and step is None:
        cv.put(5, 42 + b, "pink"); cv.put(6, 42 + b, "pink")
    if phase == 3 and step is None:
        for x in (13, 14, 15):
            cv.put(x, 30 + b, "outline")
    else:
        for yy in range(27, 31):
            cv.put(14, yy + b, "outline"); cv.put(15, yy + b, "outline")
        cv.put(14, 27 + b, "white_warm")
    for x, y in ((12, 25), (13, 24), (14, 24), (15, 24)):   # brow
        cv.put(x, y + b, CUB[2])
    for x in (18, 19, 20):
        cv.put(x, 36 + b, "pink")
    cres = cv.ellipse(10, 40 + b, 22, 54 + b) & body
    cres -= head
    cv.part(cres, lambda x, y: "sand" if y > 50 + b else "cream", outer=None)
    sw = [0, 0, 1, 0][phase] if step is None else 0
    bramble64(cv, [(11, 22 + b), (17, 18 + b), (24, 17 + b), (30, 20 + b)], [(14, 17 + b), (21, 15 + b)], sw)
    return cv


CUB_IDLE = [(0, None), (0, None), (1, None), (1, None)]
# lumbering walk: alternate strides with a heavy 1 px body dip on the passing frames
CUB_WALK_FRONT = [(0, "R"), (1, None), (0, "L"), (1, None)]
CUB_WALK_SIDE = [(0, 1), (1, None), (0, 2), (1, None)]


def build_bramble_cub():
    sheet = Image.new("RGBA", (512, 256), TRANSPARENT)
    for r, d in enumerate(DIRS):
        for i in range(8):
            ph = i % 4
            if d in ("down", "up"):
                b, st = (CUB_IDLE + CUB_WALK_FRONT)[i]
                img = cub_front64(ph, b, st, d == "up").image()
            else:
                b, st = (CUB_IDLE + CUB_WALK_SIDE)[i]
                img = cub_side64(ph, b, st).image()
                if d == "right":
                    img = img.transpose(Image.FLIP_LEFT_RIGHT)
            sheet.alpha_composite(img, (i * 64, r * 64))
    return sheet


BUILDERS = {"cinderkin": build_cinderkin, "moss_bun": build_moss_bun, "blue_jay": build_blue_jay,
            "bramble_cub": build_bramble_cub}

def validate(name, img):
    cell = CELL[SIZE_CLASS[name]]
    assert img.size == (cell * 8, cell * 4), (name, img.size)
    pal = set(RGBA)
    data = img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata()
    for px in data:
        assert px[3] in (0, 255), (name, "partial alpha", px)
        assert px[3] == 0 or px in pal, (name, "off-palette", px)
    for r in range(4):
        for col in range(8):
            f = img.crop((col * cell, r * cell, col * cell + cell, r * cell + cell))
            assert f.getbbox(), (name, r, col, "empty frame")
            if col < 4:   # grounded idle: feet on the last row
                assert f.crop((0, cell - 1, cell, cell)).getbbox(), (name, r, col, "feet not on last row")
        a = img.crop((0, cell, cell * 8, cell * 2))
        b = img.crop((0, cell * 2, cell * 8, cell * 3))
        for col in range(8):
            fa = a.crop((col * cell, 0, col * cell + cell, cell)).transpose(Image.FLIP_LEFT_RIGHT)
            assert fa.tobytes() == b.crop((col * cell, 0, col * cell + cell, cell)).tobytes(), (name, "mirror")


def outputs():
    return {f"assets/sprites/{n}.png": fn() for n, fn in BUILDERS.items()}


def main():
    outs = outputs()
    for rel, img in outs.items():
        validate(Path(rel).stem, img)
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(p)
        print("wrote", rel, img.size)
    if "--preview" in sys.argv:
        import preview_creature_sizes
        preview_creature_sizes.preview(sys.argv[sys.argv.index("--preview") + 1], outs)


if __name__ == "__main__":
    main()
