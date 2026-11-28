"""Cinderkin overworld drawing (Tiny class, 32x32 cells): calm sheet + action sheet.

Design (lore, user 2026-11-27): a small sugar-glider x hedgehog. Calm most of the time: soft
grey-brown fur, cream face and belly, huge amber eyes, big pointed glider ears (pinkish-orange
inside), a dark dorsal stripe, gliding membranes folded along the flanks (darker edge), fluffy
tail. Its fur hides tiny spines of calcified Waxweed oil (faint waxy green/amber glints along the
back). Fire only in defense: spines extend, oil sprays, the heat ignites it.

Everything is drawn with the hard-edged mask engine from gen_cinderkin.py (palette only, alpha
0/255, deterministic). Feet on y = 31, pivot bottom-centre (16, 32).
"""
import math

from PIL import Image

from gen_cinderkin import Canvas, shaded, flame
from palette import TRANSPARENT

FUR = ("stone_light", "stone_pale", "stone")     # base, light, dark (warm grey-brown, 3 tones)
STRIPE = "brown_dark"
MEMB = ("brown_light", "brown")                  # membrane, darker edge stripe
EAR_IN = ("skin", "skin_shadow")                 # pinkish-orange ear insides
GLINT = ("green_pale", "ember_amber", "yellow_pale")
SPINE = ("cream", "yellow_pale", "green_pale")   # waxy spines: base, mid, tip
SMOKE = ("stone_pale", "stone_light")


def P(**kw):
    d = dict(b=0, hd=0, puff=0, lift=0, step=None, eyes="normal", nose=0, flick=(0, 0), tail=0,
             spines=0, fire=0, phase=0, oil=0, spark=False, smoke=0, mouth=None, moss=0, look=0)
    d.update(kw)
    return d


def fur_fill(mask):
    base = shaded(mask, *FUR)

    def f(x, y):
        c = base(x, y)
        if c == FUR[0] and (x * 3 + y * 5) % 13 == 0:   # tousled fleck
            return FUR[1]
        return c
    return f


def eye(cv, x0, y0, mode="normal", hl_left=True, look=0):
    """3x4 amber eye at (x0, y0) inside the head (outline ring added)."""
    if mode == "blink":
        for x in range(x0, x0 + 3):
            cv.put(x, y0 + 2, "outline")
        cv.put(x0 - 1, y0 + 1, "outline"); cv.put(x0 + 3, y0 + 1, "outline")
        return
    if mode == "happy":   # closed ^ ^ while eating
        cv.put(x0, y0 + 2, "outline"); cv.put(x0 + 1, y0 + 1, "outline"); cv.put(x0 + 2, y0 + 2, "outline")
        return
    m = cv.ellipse(x0, y0, x0 + 2, y0 + 3)
    cv.part(m, lambda x, y: "ember_amber" if y < y0 + 3 else "ember_orange", outer="outline", inner="outline")
    px = x0 + 1 + look
    if mode == "wide":
        cv.put(px, y0 + 2, "outline")
    else:
        cv.put(px, y0 + 1, "outline"); cv.put(px, y0 + 2, "outline")
        if mode != "down":
            cv.put(px + (1 if hl_left else -1) if 0 else px, y0 + 1, "outline")
    if mode == "down":
        cv.put(px, y0 + 3, "outline")
    hx = x0 if hl_left else x0 + 2
    cv.put(hx, y0, "white_warm")
    cv.put(x0 + 2 if hl_left else x0, y0 + 3, "ember_yellow")
    if mode == "fierce":   # angry brow slanting down toward the nose
        if hl_left:
            cv.put(x0, y0 - 1, "outline"); cv.put(x0 + 1, y0, "outline"); cv.put(x0 + 2, y0, "outline")
            cv.put(x0 + 3, y0, "outline")
        else:
            cv.put(x0 + 2, y0 - 1, "outline"); cv.put(x0 + 1, y0, "outline"); cv.put(x0, y0, "outline")
            cv.put(x0 - 1, y0, "outline")


def spines(cv, mask, cx, cy, angles, length, fire, phase, oil=0, spark=False):
    """Waxy spines pushed out of the fur along the silhouette; fire > 0 ignites the tips."""
    tips = []
    for k, a in enumerate(angles):
        ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
        r = 0.0
        while (round(cx + ux * r), round(cy + uy * r)) in mask and r < 30:
            r += 0.5
        bx, by = cx + ux * (r - 1), cy + uy * (r - 1)
        ln = length + (k + phase) % 2 * (0.5 if length > 2 else 0)
        tip = (bx + ux * (ln + 1), by + uy * (ln + 1))
        sp = cv.stroke([(bx, by), tip], 0.6, 0.3)
        for (x, y) in sp:
            d = math.dist((x, y), (bx, by))
            cv.put(x, y, SPINE[0] if d < 1.5 else (SPINE[1] if d < ln else SPINE[2]))
        tips.append((tip, ux, uy, k))
    if oil:   # oil droplets sprayed outward (amber/yellow beads)
        for tip, ux, uy, k in tips[::2]:
            dd = 1.5 + oil + (k % 3)
            x, y = round(tip[0] + ux * dd), round(tip[1] + uy * dd - (k % 2))
            cv.put(x, y, "ember_amber" if k % 4 else "yellow_pale")
            if oil > 1:
                cv.put(round(tip[0] + ux * (dd + 2)), round(tip[1] + uy * (dd + 2)), "yellow_pale")
    if spark:
        tip, ux, uy, k = tips[len(tips) // 2]
        x, y = round(tip[0] + ux), round(tip[1] + uy)
        for dx, dy, col in ((0, 0, "white_warm"), (1, 0, "ember_yellow"), (-1, 0, "ember_yellow"),
                            (0, 1, "ember_yellow"), (0, -1, "ember_yellow"), (1, -1, "ember_cream"),
                            (-1, 1, "ember_cream")):
            cv.put(x + dx, y + dy, col)
    if fire:
        fm = set()
        for tip, ux, uy, k in tips:
            sway = [0, 1, 0, -1][(phase + k) % 4] * 0.6
            h = fire + (0.8 if (phase + k) % 3 == 0 else 0)
            fm |= cv.stroke([tip, (tip[0] + ux * 0.8 + sway, tip[1] - h)], 0.5 + 0.35 * fire, 0.3)
        flame(cv, fm, hot=1 if fire < 2 else 0)


def smoke(cv, cx, top, level, phase):
    """Rising grey wisps after the flames go out."""
    for k in range(level + 1):
        x = cx - 5 + k * 4 + [0, 1, 0, -1][(phase + k) % 4]
        y = top - 2 - (phase % 2) - k % 2 * 2
        for dy in range(3):
            cv.put(x + (dy % 2), y - dy, SMOKE[dy % 2])


def moss_clump(cv, x, y, size):
    """Wet Waxweed clump held at the mouth (size 3 full .. 1 nearly eaten)."""
    if size <= 0:
        return
    w = size + 2
    m = cv.ellipse(x - w // 2, y - size + 1, x + w // 2, y + 1)
    cv.part(m, lambda xx, yy: "green_light" if yy <= y - size + 2 else ("green_grass" if (xx + yy) % 3 else "green"),
            outer="green_dark", inner="green_dark")
    cv.put(x + w // 2, y - size + 1, "blue_light")   # wet sheen


# --------------------------------------------------------------------------
# front (down) and back (up)
# --------------------------------------------------------------------------

def front(p, back=False):
    cv = Canvas(32, 32)
    b, hd, pf = p["b"] - p["lift"], p["hd"], p["puff"]
    # fluffy tail curling up behind the right side (in front of the body when seen from behind)
    tw = p["tail"]

    def tail():
        tm = cv.stroke([(19, 29 + b), (23, 28 + b), (25.5, 25 + b), (25.5 + tw, 21 + b), (24 + tw, 18.5 + b)], 2.2, 1.5)
        tm = {q for q in tm if q[1] <= 31}
        cv.part(tm, lambda x, y: STRIPE if y <= 18 + b else ("stone_light" if (x - 1, y) not in tm else
                                                             shaded(tm, *FUR)(x, y)),
                outer="outline", inner="outline")
        for x, y in ((27 + tw, 22 + b), (28, 25 + b), (25, 29 + b)):   # fluff notches
            if (x, y) in cv.px and (x + 1, y) not in tm:
                cv.put(x, y, "outline")
    if not back:
        tail()
    # membranes folded along the flanks (tan, darker edge)
    for s in (0, 1):
        def X(x):
            return x if s == 0 else 31 - x
        mm = cv.poly([(X(12), 24 + b), (X(8 - pf), 27 + b), (X(9 - pf), 30 + min(0, b)), (X(12), 30 + min(0, b))])
        cv.part(mm, lambda x, y, s=s: MEMB[1] if ((x - 1, y) not in mm if s == 0 else (x + 1, y) not in mm) or
                (x, y + 1) not in mm else MEMB[0], outer="outline", inner="outline")
    body = cv.ellipse(11 - pf, 24 + b - pf, 20 + pf, 31 + min(0, b) * 0)
    body = {q for q in body if q[1] <= 31 - p["lift"]} if p["lift"] else body
    cv.part(body, fur_fill(body), outer="outline", inner="outline")
    if not back:
        bel = cv.ellipse(13, 26 + b, 18, 32) & body
        cv.part(bel, lambda x, y: "sand" if (x, y + 1) not in bel or x == 18 else "cream", outer=None)
    else:
        for y in range(24 + b, 32):
            for x in (15, 16):
                if (x, y) in body:
                    cv.put(x, y, STRIPE)
        for k, y in enumerate(range(25 + b, 31, 2)):   # hidden spine glints beside the stripe
            for x in (13, 18):
                if (x + k % 2, y) in body:
                    cv.put(x + k % 2, y, GLINT[(k + (x > 16)) % 3])
    # feet
    for fx, sd in ((11, "L"), (18, "R")):
        up = 1 if p["step"] == sd else 0
        fy = 31 - p["lift"] - up
        fm = cv.ellipse(fx, fy - 2, fx + 2, fy)
        cv.part(fm, lambda x, y, fy=fy: "tan" if y == fy else "sand", outer="outline", inner="outline")
    # ears
    yb = b + hd
    for s in (0, 1):
        def X(x):
            return x if s == 0 else 31 - x
        fl = p["flick"][s]
        e = cv.poly([(X(7 + fl), 13.5 + yb + abs(fl)), (X(14), 19 + yb), (X(10), 23 + yb)])
        cv.part(e, shaded(e, *FUR) if s == 0 else shaded(e, FUR[0], FUR[2], FUR[2]), outer="outline", inner="outline")
        if not back:
            ie = cv.poly([(X(8.5 + fl), 15.5 + yb + abs(fl)), (X(12.5), 19 + yb), (X(10.5), 21.5 + yb)])
            cv.part(ie, lambda x, y: EAR_IN[1] if y >= 19 + yb else EAR_IN[0], outer=None)
        else:
            rim = {q for q in e if (q[0] + (1 if s == 0 else -1), q[1]) not in e}
            for q in rim:
                cv.put(*q, EAR_IN[1])
    # head
    head = cv.ellipse(10 - pf, 18 + yb - pf, 21 + pf, 27 + yb)
    cv.part(head, fur_fill(head), outer="outline", inner=FUR[2])
    for y in range(18 + yb - pf, 22 + yb + (6 if back else 0)):   # dorsal stripe starts on the forehead
        for x in (15, 16):
            if (x, y) in head:
                cv.put(x, y, STRIPE)
    if back:
        for x, y, col in ((12, 22, GLINT[0]), (19, 23, GLINT[1]), (13, 25, GLINT[1]), (18, 21, GLINT[0])):
            if (x, y + yb) in head:
                cv.put(x, y + yb, col)
        tail()
    else:
        mz = cv.ellipse(12, 23 + yb, 19, 28 + yb) & head
        cv.part(mz, lambda x, y: "sand" if (x, y + 1) not in mz else "cream", outer=None)
        eye(cv, 11, 20 + yb, p["eyes"], True, p["look"])
        eye(cv, 18, 20 + yb, p["eyes"], False, p["look"])
        ny = 24 + yb - p["nose"]
        cv.put(15, ny, "pink"); cv.put(16, ny, "pink")
        if p["mouth"] == "open":
            cv.put(15, 26 + yb, "outline"); cv.put(16, 26 + yb, "outline"); cv.put(15, 25 + yb, "red_dark")
        elif p["mouth"] == "o":
            cv.put(15, 26 + yb, "outline"); cv.put(16, 26 + yb, "outline")
            cv.put(15, 25 + yb, "outline"); cv.put(16, 25 + yb, "red_dark")
        else:
            cv.put(14, 25 + yb, "brown_mid"); cv.put(17, 25 + yb, "brown_mid")
            cv.put(15, 26 + yb, "brown_mid"); cv.put(16, 26 + yb, "brown_mid")
        cv.put(11, 25 + yb, "pink"); cv.put(20, 25 + yb, "pink")             # rosy cheeks
        cv.put(12, 26 + yb, FUR[2]); cv.put(19, 26 + yb, FUR[2])             # whisker dots
        for x, y, col in ((11, 19, GLINT[0]), (20, 19, GLINT[1])):          # spine glints in the crown fur
            if (x, y + yb) in head and cv.px.get((x, y + yb)) in FUR:
                cv.put(x, y + yb, col)
    if p["moss"]:
        moss_clump(cv, 16, 29 + yb, p["moss"])
    if p["spines"] or p["fire"]:
        sil = head | body
        angs = [150, 168, 186, 204, 222, 240, 258, 282, 300, 318, 336, 354, 12, 30]
        spines(cv, sil, 15.5, 24 + yb, angs, p["spines"], p["fire"], p["phase"], p["oil"], p["spark"])
    if p["smoke"]:
        smoke(cv, 16, 18 + yb, p["smoke"], p["phase"])
    return cv


# --------------------------------------------------------------------------
# side (left-facing; right = runtime/sheet mirror)
# --------------------------------------------------------------------------

def side(p):
    cv = Canvas(32, 32)
    b, hd, pf = p["b"] - p["lift"], p["hd"], p["puff"]
    tw = p["tail"]
    # fluffy tail behind, curling up
    tm = cv.stroke([(22, 29 + b), (26, 28 + b), (29, 25 + b), (29 + tw, 21 + b), (27 + tw, 18 + b)], 2.6, 1.7)
    tm = {q for q in tm if q[0] <= 30 and q[1] <= 31}
    cv.part(tm, lambda x, y: STRIPE if y <= 18 + b else shaded(tm, *FUR)(x, y), outer="outline", inner="outline")
    # legs (far legs darker)
    lx = {None: (0, 0), 1: (-2, 2), 2: (2, -2)}[p["step"]]
    for fx, dark in ((10 + lx[1], True), (19 + lx[0], True), (12 + lx[0], False), (21 + lx[1], False)):
        if dark:
            fm = cv.ellipse(fx, 28 - p["lift"], fx + 2, 31 - p["lift"])
            cv.part(fm, FUR[2], outer="outline")
    body = cv.ellipse(9 - pf, 21 + b - pf, 25 + pf, 31 - p["lift"])
    cv.part(body, fur_fill(body), outer="outline", inner="outline")
    # cream belly at the front-bottom
    bel = cv.ellipse(9, 26 + b, 17, 32) & body
    cv.part(bel, lambda x, y: "sand" if (x, y + 1) not in bel else "cream", outer=None)
    # dorsal stripe 1 px under the back line + spine glints above it
    top = {}
    for (x, y) in body:
        if x not in top or y < top[x]:
            top[x] = y
    for x, y in top.items():
        if 12 <= x <= 24:
            cv.put(x, y + 1, STRIPE)
            if (x + p["phase"] * 0) % 3 == 0:
                cv.put(x, y, GLINT[(x // 3) % 3])
    # membrane folded along the flank: tan band with a darker lower edge
    for x in range(12, 24):
        y0 = 26 + b
        if (x, y0) in body and (x, y0 + 1) in body:
            cv.put(x, y0, MEMB[0]); cv.put(x, y0 + 1, MEMB[1])
    # near legs
    for fx in (12 + lx[0], 21 + lx[1]):
        fm = cv.ellipse(fx, 28 - p["lift"], fx + 2, 31 - p["lift"])
        cv.part(fm, lambda x, y: "tan" if y == 31 - p["lift"] else "sand", outer="outline", inner="outline")
    # ear (big, upright, slightly back)
    yb = b + hd
    fl = p["flick"][0]
    e = cv.poly([(10 + fl, 10 + yb + abs(fl)), (15, 18 + yb), (9, 20 + yb)])
    cv.part(e, shaded(e, *FUR), outer="outline", inner="outline")
    ie = cv.poly([(10.5 + fl, 12.5 + yb + abs(fl)), (13.5, 18 + yb), (10, 19 + yb)])
    cv.part(ie, lambda x, y: EAR_IN[1] if y >= 17 + yb else EAR_IN[0], outer=None)
    head = cv.ellipse(3 - pf, 17 + yb - pf, 15 + pf, 27 + yb)
    cv.part(head, fur_fill(head), outer="outline", inner="outline")
    for x in range(9, 15):   # stripe running from the crown back
        for y in range(17 + yb - pf, 32):
            if (x, y) in head:
                cv.put(x, y, STRIPE)
                break
    mz = cv.ellipse(2, 22 + yb, 9, 28 + yb) & head
    cv.part(mz, lambda x, y: "sand" if (x, y + 1) not in mz else "cream", outer=None)
    eye(cv, 5, 19 + yb, p["eyes"], True, 0)
    ny = 23 + yb - p["nose"]
    cv.put(2, ny, "pink"); cv.put(3, ny, "pink")
    if p["mouth"] in ("open", "o"):
        cv.put(4, 25 + yb, "outline"); cv.put(5, 25 + yb, "red_dark")
    else:
        cv.put(4, 25 + yb, "brown_mid")
    cv.put(9, 24 + yb, "pink")
    cv.put(7, 25 + yb, FUR[2])
    if p["moss"]:
        moss_clump(cv, 3, 28 + yb, p["moss"])
    if p["spines"] or p["fire"]:
        angs = [200, 220, 240, 258, 276, 294, 312, 330, 348, 6]
        spines(cv, head | body, 16, 25 + yb, angs, p["spines"], p["fire"], p["phase"], p["oil"], p["spark"])
    if p["smoke"]:
        smoke(cv, 17, 18 + yb, p["smoke"], p["phase"])
    return cv


# --------------------------------------------------------------------------
# climb (facing up, clinging to a trunk) and glide (membranes spread, facing down)
# --------------------------------------------------------------------------

def climb(phase):
    cv = Canvas(32, 32)
    reach = [0, 1, 0, -1][phase]
    # tail hanging down
    tm = cv.stroke([(16, 27), (16 + reach, 30), (15, 31)], 2.0, 1.6)
    cv.part(tm, lambda x, y: shaded(tm, *FUR)(x, y), outer="outline", inner="outline")
    # limbs spread, alternating reach
    for (x0, y0, dx, dy) in ((12, 16, -3, -3 - reach), (19, 16, 3, -3 + reach), (12, 25, -3, 2 + reach),
                             (19, 25, 3, 2 - reach)):
        lm = cv.stroke([(x0, y0), (x0 + dx, y0 + dy)], 1.3, 1.2)
        cv.part(lm, FUR[0], outer="outline", inner="outline")
        cv.put(x0 + dx, y0 + dy, "sand")
    # membranes taut between the limbs (seen from behind, tucked)
    for s in (0, 1):
        def X(x):
            return x if s == 0 else 31 - x
        mm = cv.poly([(X(11), 17), (X(9), 18 - reach), (X(9), 24), (X(11), 26)])
        cv.part(mm, lambda x, y: MEMB[1] if (x, y + 1) not in mm else MEMB[0], outer="outline", inner="outline")
    body = cv.ellipse(11, 14, 20, 28)
    cv.part(body, fur_fill(body), outer="outline", inner="outline")
    for y in range(9, 29):
        for x in (15, 16):
            if (x, y) in body:
                cv.put(x, y, STRIPE)
    for k, y in enumerate(range(16, 27, 3)):
        cv.put(13 + k % 2, y, GLINT[k % 3]); cv.put(18 - k % 2, y + 1, GLINT[(k + 1) % 3])
    # head from behind, ears up
    for s in (0, 1):
        def X(x):
            return x if s == 0 else 31 - x
        e = cv.poly([(X(9), 3 + (phase % 2 if s else 0)), (X(14), 9), (X(11), 12)])
        cv.part(e, shaded(e, *FUR), outer="outline", inner="outline")
        for q in e:
            if (q[0] + (1 if s == 0 else -1), q[1]) not in e:
                cv.put(*q, EAR_IN[1])
    head = cv.ellipse(11, 7, 20, 16)
    cv.part(head, fur_fill(head), outer="outline", inner=FUR[2])
    for y in range(7, 17):
        for x in (15, 16):
            if (x, y) in head:
                cv.put(x, y, STRIPE)
    return cv


def glide(phase):
    cv = Canvas(32, 32)
    w = [0, 1, 0, -1][phase]   # membrane edge ripple
    b = [0, 0, 1, 1][phase]
    tm = cv.stroke([(16, 22 + b), (16 + w, 27 + b), (15, 30)], 2.0, 1.5)
    cv.part(tm, lambda x, y: STRIPE if y >= 29 else shaded(tm, *FUR)(x, y), outer="outline", inner="outline")
    # spread membrane: a kite from wrist to ankle on each side, scalloped trailing edge
    for s in (0, 1):
        def X(x):
            return x if s == 0 else 31 - x
        pts = [(X(13), 10 + b), (X(3), 9 + b - w), (X(1), 13 + b), (X(3), 18 + b + w), (X(5), 20 + b),
               (X(8), 22 + b), (X(13), 21 + b)]
        mm = cv.poly(pts)
        edge = {q for q in mm if any((q[0] + dx, q[1] + dy) not in mm for dx, dy in ((0, 1), (1 if s else -1, 0)))}
        cv.part(mm, lambda x, y: MEMB[1] if (x, y) in edge else (MEMB[0] if (x + y) % 5 else "tan"),
                outer="outline", inner="outline")
        for (x, y) in ((X(2), 9 + b - w), (X(3), 19 + b + w)):   # hands and feet at the corners
            cv.put(x, y, "sand")
    body = cv.ellipse(11, 9 + b, 20, 22 + b)
    cv.part(body, fur_fill(body), outer="outline", inner="outline")
    bel = cv.ellipse(13, 13 + b, 18, 22 + b) & body
    cv.part(bel, lambda x, y: "sand" if (x, y + 1) not in bel else "cream", outer=None)
    for s in (0, 1):
        def X(x):
            return x if s == 0 else 31 - x
        e = cv.poly([(X(9), 1 + b), (X(14), 6 + b), (X(11), 9 + b)])
        cv.part(e, shaded(e, *FUR), outer="outline", inner="outline")
        ie = cv.poly([(X(10), 2.5 + b), (X(13), 6 + b), (X(11.5), 7.5 + b)])
        cv.part(ie, EAR_IN[0], outer=None)
    head = cv.ellipse(10, 4 + b, 21, 13 + b)
    cv.part(head, fur_fill(head), outer="outline", inner=FUR[2])
    for y in range(4 + b, 7 + b):
        for x in (15, 16):
            if (x, y) in head:
                cv.put(x, y, STRIPE)
    mz = cv.ellipse(12, 9 + b, 19, 14 + b) & head
    cv.part(mz, "cream", outer=None)
    eye(cv, 11, 6 + b, "normal", True); eye(cv, 18, 6 + b, "normal", False)
    cv.put(15, 10 + b, "pink"); cv.put(16, 10 + b, "pink")
    cv.put(15, 12 + b, "outline"); cv.put(16, 12 + b, "red_dark")   # happy open mouth
    cv.put(11, 11 + b, "pink"); cv.put(20, 11 + b, "pink")
    return cv


# --------------------------------------------------------------------------
# sheets
# --------------------------------------------------------------------------
DIRS = ("down", "left", "right", "up")
# idle = foraging: look, sniff (nose twitch), head bob down to the ground, ear flick + blink
IDLE = [P(), P(nose=1, tail=1), P(hd=2, eyes="down", nose=1), P(flick=(1, 0), eyes="blink", tail=1)]
WALK = [P(step="R", b=1), P(b=0, tail=1), P(step="L", b=1), P(b=0, tail=-1)]
WALK_S = [P(step=1, b=1), P(step=None, tail=1), P(step=2, b=1), P(step=None, tail=-1)]


def _img(cv):
    return cv.image()


def calm_frame(d, i):
    if d in ("down", "up"):
        p = (IDLE + WALK)[i]
        return _img(front(p, back=(d == "up")))
    p = dict((IDLE + WALK_S)[i])
    if i < 4 and p["eyes"] == "down":
        p["eyes"] = "normal"
    img = _img(side(p))
    return img.transpose(Image.FLIP_LEFT_RIGHT) if d == "right" else img


def build_calm():
    sheet = Image.new("RGBA", (256, 128), TRANSPARENT)
    for r, d in enumerate(DIRS):
        for i in range(8):
            sheet.alpha_composite(calm_frame(d, i), (i * 32, r * 32))
    return sheet


# action sheet rows (32x32 cells, 8 columns). Right-facing = flip_h at runtime.
DEFENSE = [
    P(puff=1, eyes="wide", mouth="o", flick=(-1, -1)),                       # 0 alarmed puff
    P(puff=1, eyes="fierce", spines=2, flick=(-1, -1)),                     # 1 spines out
    P(puff=1, eyes="fierce", spines=3, oil=1, mouth="open", flick=(-1, -1)),   # 2 oil spray
    P(puff=1, eyes="fierce", spines=3, oil=2, spark=True, mouth="open"),    # 3 spark
    P(puff=1, eyes="fierce", spines=3, fire=1, phase=0, mouth="open"),      # 4 ignite
    P(puff=1, eyes="fierce", spines=3, fire=2, phase=1, mouth="open"),      # 5 flare
    P(puff=1, eyes="fierce", spines=3, fire=2, phase=2, mouth="open", b=1),  # 6 burn loop a
    P(puff=1, eyes="fierce", spines=3, fire=2, phase=3, mouth="open"),      # 7 burn loop b
]
BURN_L = [P(puff=1, eyes="fierce", spines=3, fire=2, phase=k, mouth="open", b=k % 2) for k in range(4)]
CALM_L = [P(puff=1, eyes="fierce", spines=2, fire=1, smoke=1, phase=0),
          P(eyes="normal", spines=2, smoke=2, phase=1),
          P(eyes="normal", spines=1, smoke=2, phase=2, b=1),
          P(eyes="blink", smoke=1, phase=3)]
EAT = [P(moss=3, eyes="happy", hd=1, mouth="open"), P(moss=3, eyes="happy", hd=2),
       P(moss=2, eyes="happy", hd=1, mouth="open", nose=1), P(moss=1, eyes="normal", hd=1)]
STARTLE = [P(eyes="wide", flick=(-1, -1), puff=1, lift=2, mouth="o"), P(eyes="wide", puff=1, lift=3, flick=(-1, -1)),
           P(eyes="wide", puff=1, lift=1, look=0), P(eyes="wide", tail=1)]


def build_actions():
    sheet = Image.new("RGBA", (256, 128), TRANSPARENT)
    frames = [[_img(front(p)) for p in DEFENSE],
              [_img(side(p)) for p in BURN_L + CALM_L],
              [_img(climb(k)) for k in range(4)] + [_img(glide(k)) for k in range(4)],
              [_img(front(p)) for p in EAT + STARTLE]]
    for r, row in enumerate(frames):
        for i, img in enumerate(row):
            sheet.alpha_composite(img, (i * 32, r * 32))
    return sheet
