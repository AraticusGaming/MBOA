"""Cinderkin 64x64 portrait, reference-driven (stage 1: crop -> alpha -> area downscale -> palette quantize).
Stage 2 (hand cleanup edits) is appended below in the EDITS section.
Usage: python3 tools/art/gen_cinderkin_portrait_ref.py [outdir]
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

def _dil(m):
    o = m.copy()
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o

def _flood_from_border(cand):
    seed = np.zeros_like(cand)
    seed[0] = seed[-1] = True; seed[:, 0] = seed[:, -1] = True
    seed &= cand
    while True:
        n = _dil(seed) & cand
        if (n == seed).all():
            return seed
        seed = n

sys.path.insert(0, str(Path(__file__).parent))
import palette as P

REF = Path("/workspace/reference/cinderkin_ref_v2.png")
OUT = Path(sys.argv[1]) if (__name__ == "__main__" and len(sys.argv) > 1) else Path("/workspace/preview")

# crop boxes (x0,y0,size) in reference pixels; middle creature, head at ~ (950..1500, 520..900)
CROPS = {
    "A": (790, 345, 700),   # close bust: head, ears, flames, ruff
    "B": (700, 330, 920),   # wider: wings at shoulders
}

def load_rgba():
    im = Image.open(REF).convert("RGBA")
    a = np.array(im).astype(np.float32)
    rgb = a[..., :3]
    mn = rgb.min(-1)
    cand = (mn > 232) | (a[..., 3] < 10)
    bg = _flood_from_border(cand)
    # eat the pale antialias halo: 2 px dilation into light pixels
    for _ in range(2):
        d = _dil(bg) & (mn > 205)
        bg |= d
    a[..., 3] = np.where(bg, 0, 255)
    return a


# ---------------------------------------------------------------------------------------------
# material-aware downsample: classify every reference pixel (flame / fur grey / cream / dark),
# take the MAJORITY material per output pixel (no colour blending across material borders), then
# map that material's brightness onto a hand-picked palette ramp.
# ---------------------------------------------------------------------------------------------
BG, DARK, FLAME, GREY, CREAM = 0, 1, 2, 3, 4

EXTRA = []  # fur greys / ruff shade / ember_vein now live in tools/art/palette.py (indices 52-56)

def pal():
    names = [n for n, _ in P.PALETTE] + [n for n, _ in EXTRA]
    hexes = [h for _, h in P.PALETTE] + [h for _, h in EXTRA]
    rgb = np.array([P._rgb(h) for h in hexes], np.float32)
    return names, rgb

NAMES, PRGB = pal()
I = {n: i for i, n in enumerate(NAMES)}

RAMPS = {
    FLAME: ["ember_deep", "ember_vein", "ember_orange", "ember_amber", "ember_yellow", "ember_cream"],
    GREY:  ["fur_grey_dark", "fur_grey", "fur_grey_light", "stone_pale"],
    CREAM: ["fur_cream_shade", "sand", "cream", "white_warm"],
}

def hsv(rgb):
    r, g, b = rgb[..., 0] / 255, rgb[..., 1] / 255, rgb[..., 2] / 255
    mx, mn = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rc = m & (mx == r); gc = m & (mx == g) & ~rc; bc = m & ~rc & ~gc
    h[rc] = ((g - b)[rc] / d[rc]) % 6
    h[gc] = (b - r)[gc] / d[gc] + 2
    h[bc] = (r - g)[bc] / d[bc] + 4
    return h * 60, np.where(mx > 0, d / np.maximum(mx, 1e-6), 0), mx

def classify(a):
    rgb = a[..., :3]
    h, s, v = hsv(rgb)
    cls = np.full(h.shape, GREY, np.uint8)
    flame = (s > 0.52) & ((h < 58) | (h > 340)) & (v > 0.42)
    cls[flame] = FLAME
    cls[(s > 0.30) & (h >= 30) & (h < 62) & (v > 0.86)] = FLAME      # yellow-white flame core
    cream = (s >= 0.07) & (s <= 0.30) & (h >= 18) & (h < 62) & (v > 0.74) & ~flame
    cls[cream] = CREAM
    cls[(v < 0.30)] = DARK
    cls[a[..., 3] < 128] = BG
    return cls

def crop_cls(a, box):
    x0, y0, s = box
    sub = a[y0:y0 + s, x0:x0 + s]
    pad = np.zeros((s, s, 4), np.float32)
    pad[:sub.shape[0], :sub.shape[1]] = sub
    return pad

def downsample(a, box, size=64):
    sub = crop_cls(a, box)
    s = sub.shape[0]
    cls = classify(sub)
    h, _, v = hsv(sub[..., :3])
    heat = sub[..., 1]  # green channel: rises red -> orange -> yellow -> white
    f = s / size
    idx = np.full((size, size), -1, np.int16)
    raw = {FLAME: np.zeros((size, size)), GREY: np.zeros((size, size)), CREAM: np.zeros((size, size))}
    mat = np.zeros((size, size), np.uint8)
    for y in range(size):
        for x in range(size):
            y0, y1, x0, x1 = int(y * f), int((y + 1) * f), int(x * f), int((x + 1) * f)
            c = cls[y0:y1, x0:x1].ravel()
            n = c.size
            cnt = np.bincount(c, minlength=5) / n
            if cnt[BG] > 0.5:
                continue
            fg = cnt.copy(); fg[BG] = 0
            if fg[DARK] > 0.30:
                m = DARK
            else:
                fg[DARK] = 0
                m = int(fg.argmax())
            mat[y, x] = m
            if m in raw:
                sel = (cls[y0:y1, x0:x1] == m)
                src = heat if m == FLAME else v
                raw[m][y, x] = src[y0:y1, x0:x1][sel].mean()
    return mat, raw

def ramp_index(mat, raw):
    idx = np.full(mat.shape, -1, np.int16)
    idx[mat == DARK] = I["outline"]
    for m, ramp in RAMPS.items():
        sel = mat == m
        if not sel.any():
            continue
        vals = raw[m][sel]
        lo, hi = np.percentile(vals, 3), np.percentile(vals, 97)
        t = np.clip((raw[m] - lo) / max(hi - lo, 1e-6), 0, 0.999)
        k = (t * len(ramp)).astype(int)
        idx[sel] = np.array([I[n] for n in ramp])[k[sel]]
    return idx

def to_image(idx):
    out = np.zeros(idx.shape + (4,), np.uint8)
    m = idx >= 0
    out[m, :3] = PRGB[idx[m]].astype(np.uint8)
    out[m, 3] = 255
    return Image.fromarray(out, "RGBA")


# =============================================================================================
# EDITS: explicit pixel-level hand cleanup on top of the reference-derived base
# =============================================================================================
def put(idx, x, y, name):
    if 0 <= x < idx.shape[1] and 0 <= y < idx.shape[0]:
        idx[y, x] = -1 if name is None else I[name]

def stamp(idx, x0, y0, rows, legend):
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch == " ":
                continue
            put(idx, x0 + dx, y0 + dy, legend[ch])

def fill(idx, x0, y0, x1, y1, name):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(idx, x, y, name)

EYE_BIG = [
    " OOOOOO ",
    "OOOOOOOO",
    "OWWOOOOO",
    "OWWOOOOO",
    "OOOOOOOO",
    "OODDDDOO",
    "ODAAAADO",
    "OAEEEEAO",
    " OOOOOO ",
]
EYE_SMALL = [
    " OOO ",
    "OWOOO",
    "OOOOO",
    "ODAAO",
    "OAEAO",
    " OOO ",
]
EYE_LEG = {"O": "outline", "W": "white_warm", "D": "ember_deep", "A": "ember_amber", "E": "ember_yellow"}
# landmark positions in the reference image (full-res px)
REF_EYE_L, REF_EYE_R, REF_NOSE = (980, 730), (1140, 738), (1038, 787)

def to_px(variant, X, Y):
    x0, y0, s = CROPS[variant]
    return (X - x0) * 64.0 / s, (Y - y0) * 64.0 / s

def ellipse(idx, cx, cy, rx, ry, name, only_fg=True):
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0:
                put(idx, x, y, name)

def edit_face(idx, variant):
    big = variant == "A"
    tpl = EYE_BIG if big else EYE_SMALL
    w, h = len(tpl[0]), len(tpl)
    pos = []
    for ref in (REF_EYE_L, REF_EYE_R):
        cx, cy = to_px(variant, *ref)
        pos.append((int(round(cx - w / 2.0)), int(round(cy - h / 2.0))))
    (lx, ly), (rx_, ry_) = pos
    ey = (ly + ry_) // 2
    mid = (lx + rx_ + w) / 2.0             # face centre line (x, in pixel-edge coords)
    # --- face base: grey fur oval between the ears, lighter nose bridge, darker temples
    ellipse(idx, mid, ey + h / 2.0 + 0.5, (rx_ + w - lx) / 2.0 + 1.5, h / 2.0 + 4.5, "fur_grey")
    ellipse(idx, mid, ey + 1.0, 3.0, h / 2.0 + 2.0, "fur_grey_light")
    # --- cream muzzle / cheek ruff
    my = ey + h + 2.0
    ellipse(idx, mid, my, (rx_ + w - lx) / 2.0 - 3.5, 3.6 if big else 2.6, "cream")
    ellipse(idx, mid, my + 0.4, (rx_ + w - lx) / 2.0 - 5.5, 2.6 if big else 2.0, "white_warm")
    for dx in (-1, 0):                       # shaded chin line under the muzzle
        pass
    # --- eyes
    for (ex, eyy) in pos:
        fill(idx, ex + 1, eyy - 1, ex + w - 2, eyy - 1, "fur_grey_dark")    # brow shadow, lid only
        stamp(idx, ex, eyy, tpl, EYE_LEG)
        put(idx, ex + w - 2, eyy + h - 4, "ember_cream")       # tiny secondary glint, lower right
    # --- forehead fur texture: dark tufts at the temples, a few pale hairs on the bridge
    m0 = int(mid)
    for dx, dy, nm in [(-7, -6, "fur_grey_dark"), (-6, -5, "fur_grey_dark"), (6, -6, "fur_grey_dark"), (5, -5, "fur_grey_dark"),
                       (-4, -4, "fur_grey_dark"), (4, -4, "fur_grey_dark"), (-1, -7, "stone_pale"), (1, -5, "stone_pale"),
                       (0, -3, "stone_pale"), (-2, -2, "fur_grey"), (2, -2, "fur_grey")]:
        put(idx, m0 + dx, ey + dy, nm)
    # --- nose + smile, centred on the face
    nx, ny = int(mid), int(round(my - (1.2 if big else 0.8)))
    put(idx, nx - 1, ny, "pink"); put(idx, nx, ny, "pink")
    put(idx, nx - 1, ny, "skin"); put(idx, nx, ny, "pink")
    put(idx, nx - 2, ny + 1, "skin_shadow"); put(idx, nx + 1, ny + 1, "skin_shadow")
    if big:
        put(idx, nx - 1, ny + 2, "brown_mid"); put(idx, nx, ny + 2, "brown_mid")
    else:
        put(idx, nx - 1, ny + 1, "brown_mid"); put(idx, nx, ny + 1, "brown_mid")
        put(idx, nx - 2, ny + 1, "cream"); put(idx, nx + 1, ny + 1, "cream")
    return dict(mid=mid, eyes=pos, nose=(nx, ny))

def stage1(variant):
    a = load_rgba()
    mat, raw = downsample(a, CROPS[variant])
    return ramp_index(mat, raw)

def despeckle(idx, passes=2):
    idx = idx.copy()
    for _ in range(passes):
        pad = np.pad(idx, 1, constant_values=-2)
        u, d, l, r = pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]
        m = (u == d) & (l == r) & (u == l) & (idx != u) & (u != -2)
        idx[m] = u[m]
    return idx

FUR = {I[n] for n in ("fur_grey_dark", "fur_grey", "fur_grey_light", "stone_pale", "fur_cream_shade", "sand",
                      "cream", "white_warm")}

def nb4(idx):
    pad = np.pad(idx, 1, constant_values=9999)   # frame edge is not "empty": no outline on the border
    return pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]

def outline_pass(idx):
    """Crisp 1px dark outline on fur silhouettes (flames stay un-outlined)."""
    u, d, l, r = nb4(idx)
    edge = ((u == -1) | (d == -1) | (l == -1) | (r == -1)) & np.isin(idx, list(FUR))
    idx = idx.copy()
    idx[edge] = I["outline"]
    return idx

def remove_islands(idx, min_size=3):
    """Drop opaque 4-connected islands smaller than min_size (stray sparks / noise)."""
    idx = idx.copy()
    seen = np.zeros(idx.shape, bool)
    H, W = idx.shape
    for y in range(H):
        for x in range(W):
            if idx[y, x] < 0 or seen[y, x]:
                continue
            stack, comp = [(y, x)], []
            seen[y, x] = True
            while stack:
                cy, cx = stack.pop(); comp.append((cy, cx))
                for ny_, nx_ in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                    if 0 <= ny_ < H and 0 <= nx_ < W and not seen[ny_, nx_] and idx[ny_, nx_] >= 0:
                        seen[ny_, nx_] = True; stack.append((ny_, nx_))
            if len(comp) < min_size:
                for cy, cx in comp:
                    idx[cy, cx] = -1
    return idx

EMBER = [I[n] for n in ("ember_deep", "ember_vein", "ember_orange", "ember_amber", "ember_yellow", "ember_cream")]

def flame_components(idx):
    m = np.isin(idx, EMBER)
    H, W = m.shape
    lab = np.zeros((H, W), int); n = 0
    for y in range(H):
        for x in range(W):
            if m[y, x] and not lab[y, x]:
                n += 1; st = [(y, x)]; lab[y, x] = n
                while st:
                    cy, cx = st.pop()
                    for a_, b_ in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= a_ < H and 0 <= b_ < W and m[a_, b_] and not lab[a_, b_]:
                            lab[a_, b_] = n; st.append((a_, b_))
    return lab, n

FUR_RAMP = {"ember_deep": "fur_grey_dark", "ember_vein": "fur_grey", "ember_orange": "fur_grey", "ember_amber": "fur_grey_light",
            "ember_yellow": "stone_pale", "ember_cream": "stone_pale"}
CALM_RAMP = {"ember_cream": "ember_yellow", "ember_yellow": "ember_amber", "ember_amber": "ember_orange"}

def make_calm(idx, mid, ey, k):
    """C: no fire. Plumes removed, crest + tail + toe glow repainted as fur, ear/wing membranes toned down."""
    idx = idx.copy()
    lab, n = flame_components(idx)
    for c in range(1, n + 1):
        ys, xs = np.where(lab == c)
        size = len(ys)
        if size <= 20 and abs(ys.mean() - ey) < 8:
            continue                                   # eye glow, keep
        if size <= 10:
            idx[lab == c] = -1                         # stray sparks
        ymin, ymax, xmin, xmax = ys.min(), ys.max(), xs.min(), xs.max()
        sel = lab == c
        if ymin < ey - 22 * k:                           # ear-tip plumes: remove
            idx[sel] = -1
        elif xmin <= mid <= xmax and ymax < ey - 3 * k:   # forehead flame crest -> fur tuft
            for nm, to in FUR_RAMP.items():
                idx[sel & (idx == I[nm])] = I[to]
        elif ymin > ey + 14 * k or (ymin > ey + 3 * k and xmin > mid and size < 120 and xmax >= 62):
            for nm, to in FUR_RAMP.items():              # tail / paws -> fur
                idx[sel & (idx == I[nm])] = I[to]
        else:                                            # ear interiors, membranes: calmer ramp
            for nm, to in CALM_RAMP.items():
                idx[sel & (idx == I[nm])] = I[to]
    return idx

def build(variant, calm=False):
    idx = stage1(variant)
    idx = remove_islands(idx, 3)
    idx = despeckle(idx)
    info = edit_face(idx, variant)
    if calm:
        idx = make_calm(idx, info["mid"], (info["eyes"][0][1] + info["eyes"][1][1]) // 2 + 4, 700.0 / CROPS[variant][2])
        idx = remove_islands(idx, 3)
    idx = outline_pass(idx)
    return idx

def make_compare(imgs, out):
    from PIL import ImageDraw
    S, pad, top = 8, 24, 36
    W = pad + 3 * (64 * S + pad)
    sheet = Image.new("RGBA", (W, 64 * S + top + pad), (104, 120, 116, 255))
    d = ImageDraw.Draw(sheet)
    labels = ["A  close bust (reference-faithful)", "B  wider, wings at shoulders", "C  calm, no fire"]
    for i, (im, lab) in enumerate(zip(imgs, labels)):
        x = pad + i * (64 * S + pad)
        sheet.alpha_composite(im.resize((64 * S, 64 * S), Image.NEAREST), (x, top))
        d.text((x, 12), lab, fill=(255, 255, 255, 255))
    sheet.save(out)

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    ims = []
    for tag, v, calm in (("A", "A", False), ("B", "B", False), ("C", "A", True)):
        im = to_image(build(v, calm))
        assert im.size == (64, 64) and set(np.unique(np.array(im)[..., 3])) <= {0, 255}
        im.save(OUT / f"cinderkin_portrait_ref_{tag}.png")
        im.resize((512, 512), Image.NEAREST).save(OUT / f"cinderkin_portrait_ref_{tag}_8x.png")
        ims.append(im)
    make_compare(ims, OUT / "cinderkin_portrait_ref_compare_8x.png")
    print("wrote", OUT)
