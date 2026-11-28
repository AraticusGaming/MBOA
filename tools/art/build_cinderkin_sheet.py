"""Cinderkin overworld sheet v1 + action sheet v1, built from PIPELINE output only.

Bases (no hand-typed sprite grids, no procedural fur):
  down  = assets/sprites/cinderkin_overworld.png (A2, approved; frame 0 is pixel-identical)
  left  = pixelize(ck_sheet_side.jpg),   up = pixelize(ck_sheet_back.jpg)
  glide / eat / climb / defense = pixelize(ck_sheet_<pose>.jpg)
Raw generations: /workspace/reference/gen/ck_sheet_*.jpg (same locked STYLE_PROMPT base prompt,
gen_a + A2 8x as reference images). Each base gets a small fix list in cell coords
(tools/art/fixes/ck_sheet_<pose>.json). Animation frames are made only by moving regions of
the base (bob, ear flick, tail sway, paw lift), swapping eye pixels (blink) and cycling the
flame colours that are already in the defense base.

Usage: python3 tools/art/build_cinderkin_sheet.py [OUT_SHEET.png OUT_ACTIONS.png] [--feet-y 31]\n(defaults: assets/sprites/cinderkin.png and cinderkin_actions.png, feet on y = 31)
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import pixelize as px  # noqa: E402
from palette import PALETTE  # noqa: E402

GEN = Path("/workspace/reference/gen")
RGB = {n: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for n, h in PALETTE}
NAME = {v: k for k, v in RGB.items()}
CK = px.RAMPS["cinderkin"]
POSES = {  # pose: (generation, content height, allowed colours)
    "side": ("ck_sheet_side.jpg", 18, CK),
    "back": ("ck_sheet_back.jpg", 19, CK),
    "glide": ("ck_sheet_glide.jpg", 18, CK),
    "eat": ("ck_sheet_eat.jpg", 18, CK + ["green_forest", "green", "green_grass"]),
    "climb": ("ck_sheet_climb.jpg", 24, CK),
    "defense": ("ck_sheet_defense.jpg", 21, CK + ["ember_yellow", "ember_cream"]),
}


def base(pose):
    if pose == "down":  # A2 as committed; ck_sheet_down.json holds the v1b mid-leg pixels only
        a = np.array(Image.open(ROOT / "assets/sprites/cinderkin_overworld.png").convert("RGBA"))
    else:
        src, h, only = POSES[pose]
        idx = px.pixelize(str(GEN / src), h, "feature", 0, "wrap", 28.0, 0.45, 0.5, (), None, None,
                          only, 1.5, True)
        a = np.array(px.place(px.to_image(idx), (32, 32)))
    fx = HERE / "fixes" / f"ck_sheet_{pose}.json"
    if fx.exists():
        put(a, {k: v for k, v in json.loads(fx.read_text()).items() if not k.startswith("_")})
    return a


# ---------- frame ops (all work on 32x32x4 uint8 arrays, return new arrays) ----------
def put(a, pts):
    for k, v in pts.items():
        x, y = (int(t) for t in k.split(","))
        a[y, x] = (0, 0, 0, 0) if v is None else (*RGB[v], 255)
    return a


def edit(a, pts):
    return put(a.copy(), pts)


def shift(a, box, dx=0, dy=0, keep=False):
    """Cut the opaque pixels in box=(x0,y0,x1,y1) (exclusive ends) and paste them moved.
    keep=True leaves the originals underneath (a 1px stretch instead of a gap)."""
    x0, y0, x1, y1 = box
    b = a.copy()
    reg = a[y0:y1, x0:x1].copy()
    if not keep:
        b[y0:y1, x0:x1] = 0
    m = reg[..., 3] > 0
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        ty, tx = y0 + y + dy, x0 + x + dx
        if 0 <= ty < 32 and 0 <= tx < 32:
            b[ty, tx] = reg[y, x]
    return b


def move(a, dx=0, dy=0):
    return shift(a, (0, 0, 32, 32), dx, dy)


def swap(a, pairs, box=(0, 0, 32, 32)):
    """Swap palette colours inside box, e.g. [("ember_yellow", "ember_orange")]."""
    b = a.copy()
    x0, y0, x1, y1 = box
    for p, q in pairs:
        reg = a[y0:y1, x0:x1, :3]
        mp = np.all(reg == RGB[p], -1) & (a[y0:y1, x0:x1, 3] > 0)
        mq = np.all(reg == RGB[q], -1) & (a[y0:y1, x0:x1, 3] > 0)
        b[y0:y1, x0:x1][mp, :3] = RGB[q]
        b[y0:y1, x0:x1][mq, :3] = RGB[p]
    return b


def recolour(a, src, dst, box=(0, 0, 32, 32)):
    b = a.copy()
    x0, y0, x1, y1 = box
    reg = b[y0:y1, x0:x1]
    for s in src:
        m = np.all(reg[..., :3] == RGB[s], -1) & (reg[..., 3] > 0)
        if dst is None:
            reg[m] = 0
        else:
            reg[m, :3] = RGB[dst]
    return b


def stride(a, legs):
    """Walk-cycle leg move. legs = [(x0, y0, x1, y1, dx, dy), ...] drawn back-to-front.
    All leg boxes are cut first; each is pasted skewed: the top row moves ~dx/2, lower rows dx
    (the leg angles from the hip), and the whole leg moves dy (-1 = lifted paw)."""
    b = a.copy()
    regs = []
    for x0, y0, x1, y1, dx, dy in legs:
        regs.append(a[y0:y1, x0:x1].copy())
        b[y0:y1, x0:x1] = 0
    for (x0, y0, x1, y1, dx, dy), reg in zip(legs, regs):
        for j in range(y1 - y0):
            ddx = dx if j else int(dx / 2)
            for i in range(x1 - x0):
                if reg[j, i, 3]:
                    ty, tx = y0 + j + dy, x0 + i + ddx
                    if 0 <= ty < 32 and 0 <= tx < 32:
                        b[ty, tx] = reg[j, i]
    return seal(b)


def seal(a, y0=25):
    """Underside cleanup after legs move: a fill pixel left with nothing below it becomes outline,
    so no fur edge is left open."""
    b = a.copy()
    o = (*RGB["outline"], 255)
    for y in range(y0, 31):
        for x in range(32):
            if a[y, x, 3] and tuple(a[y, x, :3]) != RGB["outline"] and not a[y + 1, x, 3]:
                b[y, x] = o
    return b


def flip(a):
    return a[:, ::-1].copy()


# ---------- overworld sheet: rows down, left, right (= flipped left), up; cols 0-3 idle, 4-7 walk
def row_down(d):
    eyes_shut = {"12,19": "fur_grey_light", "13,19": "fur_grey_light", "17,19": "fur_grey_light",
                 "18,19": "fur_grey", "12,20": "outline", "13,20": "outline", "17,20": "outline",
                 "18,20": "outline"}
    tail = (20, 24, 26, 30)
    breath = shift(d, (0, 0, 32, 23), dy=-1, keep=True)     # inhale: head rises 1px, chest stretches
    ear = shift(d, (19, 13, 24, 17), dx=1, keep=True)        # right ear flicks out
    blink = shift(edit(d, eyes_shut), tail, dx=1, keep=True)           # blink + tail sway
    idle = [d, breath, ear, blink]
    # walk toward camera: the stepping paw comes forward = 1px lower and 1px outward, the other
    # paw stays planted; head + wings shift 1px over the planted side, tail counter-sways.
    top = (0, 0, 32, 25)
    lstep = shift(shift(d, (11, 27, 15, 30), dx=-1, dy=1, keep=True), top, dx=1)
    rstep = shift(shift(d, (16, 27, 20, 30), dx=1, dy=1, keep=True), top, dx=-1)
    lstep, rstep = seal(shift(lstep, tail, dx=-1, keep=True)), seal(shift(rstep, tail, dx=1, keep=True))
    up = shift(d, (0, 0, 32, 27), dy=-1, keep=True)          # passing: body rises 1px
    walk = [lstep, up, rstep, up]      # passing: tail stays planted while the body rises
    return idle + walk


def row_left(s):
    eye_shut = {"8,20": "outline", "9,20": "outline", "8,21": "fur_cream_shade", "9,21": "fur_grey",
                "8,19": "fur_grey", "9,19": "fur_grey"}
    tail = (20, 17, 27, 24)
    near_f, far_f, hind = (11, 28, 15, 31), (6, 28, 11, 31), (19, 28, 24, 31)
    breath = shift(s, (0, 0, 32, 24), dy=-1, keep=True)
    ear = shift(s, (13, 13, 17, 17), dx=1, dy=1)
    blink = shift(edit(s, eye_shut), tail, dy=1, keep=True)
    idle = [s, breath, ear, blink]
    body_up = lambda a: shift(a, (0, 0, 32, 28), dy=-1, keep=True)
    # legs (facing left, forward = -x): A far-front, B near-front, C far-hind, D near-hind.
    # Trot: diagonal pairs B+C and A+D move together. Far legs listed first (drawn behind).
    A, B, C, D = (7, 28, 11, 31), (11, 28, 15, 31), (15, 27, 18, 30), (19, 28, 23, 31)
    leg = lambda box, dx, dy=0: (*box, dx, dy)
    c1 = stride(s, [leg(A, 1), leg(C, -1), leg(B, -2), leg(D, 2)])              # B+C reach
    p1 = body_up(stride(s, [leg(A, -1, -1), leg(C, 0), leg(B, 0), leg(D, -1, -1)]))  # A+D swing
    c2 = stride(s, [leg(A, -2), leg(C, 1), leg(B, 1), leg(D, -2)])              # A+D reach
    p2 = body_up(stride(s, [leg(A, 0), leg(C, 0, -1), leg(B, -1, -1), leg(D, 0)]))   # B+C swing
    walk = [c1, shift(p1, tail, dy=1, keep=True), shift(c2, tail, dx=1, keep=True), shift(p2, tail, dy=1, keep=True)]
    return idle + walk


def row_up(b):
    tail = (9, 26, 17, 31)
    ears = (8, 12, 24, 16)
    breath = shift(b, (0, 0, 32, 24), dy=-1, keep=True)
    ear = shift(b, (19, 12, 24, 16), dx=1, dy=1)
    sway = shift(b, tail, dx=-1, keep=True)
    idle = [b, breath, ear, sway]
    # walking away: the visible right hind paw steps back toward camera (1px lower) then tucks
    # up under the body; body sways 1px, tail counter-sways.
    paw, top = (16, 27, 20, 30), (0, 0, 32, 26)
    step = seal(shift(shift(shift(b, paw, dx=1, dy=1, keep=True), top, dx=-1), tail, dx=1, keep=True))
    tuck = seal(shift(shift(shift(b, paw, dy=-1), top, dx=1), tail, dx=-1, keep=True))
    up = shift(b, (0, 0, 32, 27), dy=-1, keep=True)
    walk = [step, up, tuck, up]
    return idle + walk


def build_sheet():
    d, s, b = base("down"), base("side"), base("back")
    rows = [row_down(d), row_left(s), [flip(f) for f in row_left(s)], row_up(b)]
    return rows


# ---------- action sheet (layout kept from v4, see assets/ART_NOTES.md) ----------
FLAME_BOX = (8, 8, 23, 20)       # spines + flames on the defense base (ears sit outside / below)
HOT = ["ember_yellow", "ember_cream", "ember_amber"]


def spines_cold(df):
    """Defense base with the fire put out: hot pixels become waxy cream spine tips, the
    orange flame body above the spine line becomes cream-shade wax; ears untouched."""
    a = recolour(df, HOT, "cream", FLAME_BOX)
    a = recolour(a, ["ember_orange", "ember_deep", "ember_vein"], "fur_cream_shade", (8, 8, 23, 15))
    a = recolour(a, ["ember_orange", "ember_deep", "ember_vein"], "fur_grey_dark", (8, 15, 17, 20))
    return a


def flicker(df, n):
    a = df
    if n % 2:
        a = swap(a, [("ember_yellow", "ember_orange")], FLAME_BOX)
    if n >= 2:
        a = shift(a, (8, 8, 23, 14), dy=-1, keep=True)   # tongues lick 1px higher
    return a


def build_actions():
    d, df = base("down"), base("defense")
    gl, eat, cl = base("glide"), base("eat"), base("climb")
    cold = spines_cold(df)
    ears_up = shift(shift(d, (7, 13, 13, 17), dy=-1, keep=True), (19, 13, 25, 17), dy=-1, keep=True)
    oil = {"10,10": "ember_cream", "16,9": "ember_cream", "20,11": "ember_cream", "13,8": "ember_cream"}
    spark = {"10,10": "ember_yellow", "16,9": "ember_cream", "20,11": "ember_yellow", "12,12": "ember_yellow",
             "18,12": "ember_yellow"}
    small = shift(df, (8, 8, 23, 14), dy=1)                  # flames only on the spine tips
    small = recolour(small, ["ember_cream"], "ember_yellow", FLAME_BOX)
    defense = [ears_up, cold, edit(cold, oil), edit(cold, spark), small, flicker(df, 2),
               df, flicker(df, 1)]
    burn = [flicker(df, n) for n in range(4)]
    smoke = {"11,10": "fur_grey_light", "16,8": "fur_grey_light", "19,10": "fur_grey_light"}
    smoke2 = {"12,7": "fur_grey_light", "17,6": "fur_grey_light", "20,8": "fur_grey_light"}
    calm = [recolour(small, ["ember_yellow"], "ember_orange", FLAME_BOX), edit(cold, smoke),
            edit(cold, smoke2), row_down(d)[3]]
    # climb: diagonal paw pairs reach up; glide: membranes beat, body floats
    cl_a = shift(shift(cl, (9, 13, 12, 15), dy=-1), (18, 23, 22, 26), dy=-1)
    cl_b = shift(shift(cl, (20, 13, 23, 15), dy=-1), (10, 23, 14, 26), dy=-1)
    ctail = (12, 27, 19, 31)
    climb = [cl_a, shift(cl, ctail, dx=1), cl_b, shift(cl, ctail, dx=-1)]
    wings_up = shift(shift(gl, (3, 19, 10, 26), dy=-1), (20, 19, 29, 26), dy=-1)
    glide = [gl, wings_up, move(gl, dy=-1), move(wings_up, dy=-1)]
    chew = shift(eat, (0, 0, 32, 22), dy=-1, keep=True)
    etail = (19, 24, 26, 31)
    eat_r = [eat, chew, shift(eat, etail, dx=1), shift(chew, etail, dx=1)]
    startled = [ears_up, move(ears_up, dy=-2), move(ears_up, dy=-1), ears_up]
    return [defense, burn + calm, climb + glide, eat_r + startled]


def save_sheet(rows, path):
    im = Image.new("RGBA", (256, 32 * len(rows)), (0, 0, 0, 0))
    for r, frames in enumerate(rows):
        for c, f in enumerate(frames):
            im.alpha_composite(Image.fromarray(f), (c * 32, r * 32))
    im.save(path)
    return im


if __name__ == "__main__":
    # Usage: build_cinderkin_sheet.py [SHEET] [ACTIONS] [--feet-y 31|30]
    # Frames are built on A2's cell placement (feet on y = 30). The game sheets drop every cell
    # 1px so feet stand on y = 31, the pivot convention of cinderkin_frames.tres / tests
    # (AnimatedSprite2D offset (0, -16)). --feet-y 30 reproduces the v1-v1d preview PNGs.
    args = [a for a in sys.argv[1:]]
    feet = 31
    if "--feet-y" in args:
        i = args.index("--feet-y"); feet = int(args[i + 1]); del args[i:i + 2]
    out_sheet = args[0] if len(args) > 0 else str(ROOT / "assets/sprites/cinderkin.png")
    out_act = args[1] if len(args) > 1 else str(ROOT / "assets/sprites/cinderkin_actions.png")
    drop = lambda rows: [[move(f, dy=feet - 30) for f in r] for r in rows]
    save_sheet(drop(build_sheet()), out_sheet)
    save_sheet(drop(build_actions()), out_act)
    print(out_sheet, out_act, "feet y =", feet)
