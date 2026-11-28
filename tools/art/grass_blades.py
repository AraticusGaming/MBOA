"""Hand-drawn grass blade stamps -> seamless 16x16 grass textures and bladed tall-grass props.

Roles (summer palette; seasons remap them later):
  B base  = lush_mid    calm flat ground between tufts
  D dark  = lush_dark   roots / gaps between blades
  L blade = lush_light  blade body (lit)
  H tip   = lush_hi     a few sunlit tips (kept rare so the field stays calm)
Tufts are stamped with wrap-around, so the BASE tile is periodic; variants keep every tuft that
touches the tile's outer 3px ring and only change interior tufts, so any mix tiles seamlessly.
"""
import numpy as np

from palette import IDX

T = 16
ROLE = {"B": IDX["lush_mid"], "D": IDX["lush_dark"], "L": IDX["lush_light"], "H": IDX["lush_hi"],
        "S": IDX["lush_shadow"], "M": IDX["lush_mid"]}

# blade clusters ('.' = leave ground); drawn by hand: blades 2-4 px, tips up, dark roots below
TUFTS = [
    ["..L..",
     "L.L.L",
     "L.LDL",
     "DLDL.",
     ".DD.."],
    [".H..",
     ".L.L",
     "LLDL",
     "DD.."],
    ["...L...",
     ".L.L.L.",
     ".L.LDLH",
     "LDLDLL.",
     ".DDDDD."],
    ["L.L",
     "LDL",
     ".D."],
    [".L..L.",
     ".LL.L.",
     "DLDLLD",
     ".DD.D."],
]
SPECKS = [["D"], ["L"]]  # rare single-pixel mottling in the flat areas


def stamp(tex, occ, rows, x0, y0):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                tex[(y0 + j) % T, (x0 + i) % T] = ROLE[ch]
                occ[(y0 + j) % T, (x0 + i) % T] = True


def fits(occ, rows, x0, y0, pad=1):
    h, w = len(rows), len(rows[0])
    for j in range(-pad, h + pad):
        for i in range(-pad, w + pad):
            if occ[(y0 + j) % T, (x0 + i) % T]:
                return False
    return True


def touches_ring(rows, x0, y0, ring=3):
    h, w = len(rows), len(rows[0])
    return x0 < ring or y0 < ring or x0 + w > T - ring or y0 + h > T - ring


def grass_tiles(n_variants=4, seed=11, density=5):
    """-> list of [16,16] index arrays: base + variants (shared outer ring)."""
    rng = np.random.default_rng(seed)
    base = np.full((T, T), ROLE["B"]); occ = np.zeros((T, T), bool)
    ring_tufts = []
    tries = 0
    while len(ring_tufts) < 2 and tries < 400:  # tufts crossing/near the border (wrap)
        tries += 1
        t = TUFTS[rng.integers(len(TUFTS))]; x, y = rng.integers(T), rng.integers(T)
        if touches_ring(t, x, y) and fits(occ, t, x, y):
            stamp(base, occ, t, x, y); ring_tufts.append((t, x, y))
    for _ in range(6):  # sparse specks for a little life in the flat areas
        x, y = rng.integers(T), rng.integers(T)
        if not occ[y, x]:
            base[y, x] = ROLE[SPECKS[rng.integers(2)][0]]
    out = []
    for v in range(n_variants):
        tex, o = base.copy(), occ.copy()
        k, tries = 0, 0
        want = (3, 2, 3, 2)[v % 4]
        while k < want and tries < 300:  # interior tufts (fully inside the ring)
            tries += 1
            t = TUFTS[rng.integers(len(TUFTS))]
            x, y = rng.integers(3, T - 3 - len(t[0]) + 1), rng.integers(3, T - 3 - len(t) + 1)
            if fits(o, t, x, y):
                stamp(tex, o, t, x, y); k += 1
        out.append(tex)
    return out


# bladed tall-grass props (16x16 cells), outline added automatically in lush_shadow
TALL = {
    "tall_grass": [
        "......H.....",
        "..H...L..H..",
        "..L..LL..L..",
        "H.L..L.L.L.H",
        "L.LL.L.L.LL.",
        ".L.L.LL.L.L.",
        ".L.LLL.LLL..",
        "..LLMLLLML..",
        "..MLMMLMML..",
        "..MDMMDMMD..",
        "...DDDDDD...",
    ],
    "tall_grass_seed": [
        "..y.....y...",
        ".yy..H..yy..",
        "..y..L...y.y",
        "..L..L...L.y",
        "..L.LL..L..L",
        "H.L.L.L.L.L.",
        "L..LL.L.LL..",
        ".L.L.LL.L...",
        ".LLLLMLLL...",
        "..MLMMLMML..",
        "..MDMMDMMD..",
        "...DDDDDD...",
    ],
}
TALL_ROLE = dict(ROLE, y=IDX["gold"])


def tall_grass(name):
    rows = TALL[name]
    h, w = len(rows) + 2, len(rows[0]) + 2
    a = np.full((h, w), -1)
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != ".":
                a[j + 1, i + 1] = TALL_ROLE[ch]
    o = a.copy()
    for j in range(h):
        for i in range(w):
            if a[j, i] < 0 and any(0 <= j + dj < h and 0 <= i + di < w and a[j + dj, i + di] >= 0
                                   for dj, di in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                o[j, i] = IDX["lush_shadow"]
    return o
