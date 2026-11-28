"""Grassland (meadow) ground textures from hand-drawn stamps, same method as grass_blades.py.

Meadow roles (summer; seasons remap later):
  B base = meadow_mid   D root/gap = meadow_dark   L blade = meadow_light   H tip = meadow_hi
Blades are longer than the forest's (5-7 px) and lean/curve (wavy), and a few tiles carry one
tiny wildflower. Tufts that touch the outer 3px ring are shared by every variant (wrap stamped),
so all variants tile with each other.

Also: tall-grass texture (dense swaying blades), pond water texture, shore sand texture.
"""
import numpy as np

from palette import IDX

T = 16
ROLE = {"B": IDX["meadow_mid"], "D": IDX["meadow_dark"], "L": IDX["meadow_light"],
        "H": IDX["meadow_hi"], "S": IDX["lush_dark"],
        # wildflower specks
        "w": IDX["white_warm"], "y": IDX["yellow"], "p": IDX["pink"], "u": IDX["blue_light"],
        "o": IDX["yellow_pale"]}

# long, wavy blade clusters: tips curl left/right, dark roots at the base
TUFTS = [
    ["...H...",
     "..L....",
     "..L..L.",
     ".L..L..",
     ".L.LL.L",
     "LDLDLDL",
     ".DD.DD."],
    [".H....",
     "..L..H",
     "..L.L.",
     ".LL.L.",
     "LDLLD.",
     ".DDD.."],
    ["L....L.",
     ".L..L..",
     ".L.LL.H",
     "..LDL.L",
     ".LDLDL.",
     "..DDD.."],
    ["..H..",
     ".L...",
     ".L.L.",
     "LDLDL",
     ".DD.."],
    [".....H..",
     "H...L...",
     ".L..L.L.",
     ".L.L..L.",
     "..LDL.L.",
     ".LDLDLD.",
     "..DD.DD."],
]
SPECKS = [["D"], ["L"], ["D"]]
FLOWERS = [  # tiny wildflowers in the lawn (rare)
    [".w.", "wyw", ".w."],
    [".p.", "pop", ".p."],
    ["u.", ".u"],
    ["y"],
    ["w"],
]


def _stamp(tex, occ, rows, x0, y0, wrap=True):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                y, x = (y0 + j) % T, (x0 + i) % T
                tex[y, x] = ROLE[ch]; occ[y, x] = True


def _fits(occ, rows, x0, y0, pad=1):
    h, w = len(rows), len(rows[0])
    for j in range(-pad, h + pad):
        for i in range(-pad, w + pad):
            if occ[(y0 + j) % T, (x0 + i) % T]:
                return False
    return True


def _touches_ring(rows, x0, y0, ring=3):
    h, w = len(rows), len(rows[0])
    return x0 < ring or y0 < ring or x0 + w > T - ring or y0 + h > T - ring


def meadow_tiles(n_variants=4, seed=17):
    rng = np.random.default_rng(seed)
    base = np.full((T, T), ROLE["B"]); occ = np.zeros((T, T), bool)
    k = tries = 0
    while k < 2 and tries < 500:
        tries += 1
        t = TUFTS[rng.integers(len(TUFTS))]; x, y = rng.integers(T), rng.integers(T)
        if _touches_ring(t, x, y) and _fits(occ, t, x, y):
            _stamp(base, occ, t, x, y); k += 1
    for _ in range(7):
        x, y = rng.integers(T), rng.integers(T)
        if not occ[y, x]:
            base[y, x] = ROLE[SPECKS[rng.integers(len(SPECKS))][0]]
    out = []
    for v in range(n_variants):
        tex, o = base.copy(), occ.copy()
        want = (2, 1, 2, 1)[v % 4]
        k = tries = 0
        while k < want and tries < 400:
            tries += 1
            t = TUFTS[rng.integers(len(TUFTS))]
            x = rng.integers(3, T - 3 - len(t[0]) + 1); y = rng.integers(3, T - 3 - len(t) + 1)
            if _fits(o, t, x, y):
                _stamp(tex, o, t, x, y); k += 1
        if v in (1, 3):  # occasional wildflower (interior only)
            f = FLOWERS[(v + seed) % len(FLOWERS)] if v == 1 else FLOWERS[3]
            for tries in range(200):
                x = rng.integers(3, T - 3 - len(f[0]) + 1); y = rng.integers(3, T - 3 - len(f) + 1)
                if _fits(o, f, x, y):
                    _stamp(tex, o, f, x, y); break
        out.append(tex)
    return out


# tall grass: a dense stand of tall swaying blades (overlay over the meadow)
TALL_STAMPS = [
    ["..H.",
     ".L..",
     ".L..",
     "L.L.",
     "LL.L",
     "LDLD"],
    [".H..",
     "..L.",
     "..L.",
     ".L.L",
     ".LDL",
     "DLD."],
    ["H...",
     ".L.H",
     ".L.L",
     "..LL",
     ".LDL",
     "LD.D"],
]


def tall_tiles(n_variants=2, seed=29):
    """dense periodic tall-grass texture: dark gaps (meadow_dark / lush_dark), many blades."""
    out = []
    for v in range(n_variants):
        rng = np.random.default_rng(seed + v * 0)  # same base -> seamless mix
        tex = np.full((T, T), ROLE["D"])
        # deep gaps (lush_dark) dotted in so the stand reads as volume
        for y in range(T):
            for x in range(T):
                if (x * 7 + y * 3) % 11 == 0:
                    tex[y, x] = ROLE["S"]
        occ = np.zeros((T, T), bool)
        pts = [(x, y) for y in range(0, T, 4) for x in range(0, T, 4)]
        for (x, y) in pts:
            t = TALL_STAMPS[rng.integers(len(TALL_STAMPS))]
            jx, jy = rng.integers(0, 2), rng.integers(0, 2)
            _stamp(tex, occ, t, x + jx, y + jy)
        if v == 1:  # second variant: a couple of seed heads in the interior
            for (x, y) in ((5, 4), (10, 9)):
                tex[y, x] = IDX["tan"]; tex[y + 1, x] = IDX["meadow_light"]
        out.append(tex)
    return out


def water_tiles(n_variants=2, seed=5):
    """pond body: calm water with a few short horizontal glints (periodic)."""
    out = []
    glints = [(2, 3, 3), (9, 6, 2), (5, 11, 3), (12, 13, 2)]
    for v in range(n_variants):
        tex = np.full((T, T), IDX["water"])
        for y in range(T):
            for x in range(T):
                if ((x + 2 * y + v * 5) % 9 == 0) and (y % 4 == 1):
                    tex[y, x] = IDX["water_deep"]
        gl = glints if v == 0 else [(4, 2, 3), (11, 7, 2), (1, 12, 2), (8, 14, 3)]
        for x0, y0, n in gl:
            for i in range(n):
                tex[y0, (x0 + i) % T] = IDX["water_light"]
            tex[y0, x0 % T] = IDX["white_warm"] if n == 3 else tex[y0, x0 % T]
        out.append(tex)
    return out


def sand_tile(seed=3):
    tex = np.full((T, T), IDX["sand"])
    rng = np.random.default_rng(seed)
    for _ in range(14):
        x, y = rng.integers(T), rng.integers(T)
        tex[y, x] = IDX["tan"] if rng.random() < 0.7 else IDX["cream"]
    return tex


def meadow_tall_prop(rows_name="tall_grass"):
    """meadow-coloured copy of the forest's bladed tall-grass prop."""
    import grass_blades as gb
    a = gb.tall_grass(rows_name)
    m = {IDX["lush_dark"]: IDX["meadow_dark"], IDX["lush_mid"]: IDX["meadow_mid"],
         IDX["lush_light"]: IDX["meadow_light"], IDX["lush_hi"]: IDX["meadow_hi"],
         IDX["lush_shadow"]: IDX["lush_dark"]}
    o = a.copy()
    for k, v in m.items():
        o[a == k] = v
    return o
