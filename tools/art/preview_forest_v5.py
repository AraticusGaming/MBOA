"""Forest v5 season previews: forest_v5_seasons.png (2x2) + forest_v5_{spring,fall,winter}_3x.png
and a per-season corner check (overlay shape incl. fringe, no smoothing)."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import preview_forest_v3 as v3  # noqa: E402
from palette import IDX, RGB  # noqa: E402

T = 16
OUT = Path("/workspace/preview")
INK = (43, 29, 36)


class Season(v3.Season):
    def spr(self, kind, name):
        key = {"trees": "forest_trees_{season}.png", "props": "forest_props_{season}.png",
               "shadows": "forest_shadows.png"}[kind]
        x, y, w, h = v3.SPJ[key][name]
        im = getattr(self, kind).crop((x, y, x + w, y + h)); bb = im.getbbox()
        return None if bb is None else im.crop((bb[0], bb[1], bb[2], h))


def compose(S, W=25, H=15, seed=4, chars=True):
    grass, shade, trees, props, rnd = v3.layout(W, H, seed)
    img, plan = v3.ground(S, grass, shade, rnd)
    items = []
    for tx, ty, kind in trees:
        cx, by = tx * T + 8, ty * T + 14
        v3.shadow_on(img, S.spr("shadows", f"shadow_tree_{kind}"), cx, by)
        items.append((by, S.spr("trees", f"tree_{kind}"), cx))
    for n, cx, by in props:
        sp = S.spr("props", n)
        if sp is None:  # hidden this season (flowers / mushrooms in winter)
            continue
        sname = {"bush_berry": "shadow_bush", "bush_flower": "shadow_bush", "bush": "shadow_bush",
                 "rock_large": "shadow_rock", "log": "shadow_log", "stump": "shadow_rock"}.get(n, "shadow_small")
        v3.shadow_on(img, S.spr("shadows", sname), cx, by - 1)
        items.append((by, sp, cx))
    if chars:
        farmer = Image.open(v3.ROOT / "assets/sprites/player_base.png").convert("RGBA").crop((0, 0, 16, 32))
        ck = Image.open(v3.ROOT / "assets/sprites/cinderkin_overworld.png").convert("RGBA").crop((0, 0, 32, 32))
        ck = ck.crop((0, 0, 32, ck.getbbox()[3]))
        for cx in (186, 210):
            v3.shadow_on(img, S.spr("shadows", "shadow_small"), cx, 118)
        items += [(118, farmer, 186), (119, ck, 210)]
    for by, im, cx in sorted(items, key=lambda t: t[0]):
        img.paste(im, (int(cx - im.width / 2), int(by - im.height)), im)
    return img, plan


def overlay_mask(S, g, rnd, lip_rgb):
    """grass overlay only (no dirt), alpha>0 minus the dirt-lip colour -> terrain shape."""
    H, W = g.shape
    im = Image.new("RGBA", (W * T, H * T), (0, 0, 0, 0))
    plan = v3.macro_plan(g)
    full = v3.IDXJ["full"]
    for y in range(H):
        for x in range(W):
            if not g[y, x]:
                continue
            m = v3.mask_at(g, x, y)
            cr = plan.get((x, y)) or (full[rnd.choice(["grass_a", "grass_b", "grass_c", "grass_d"])] if m == 255
                                      else v3.IDXJ["grass_blob"][rnd.choice("ABCD")][str(m)])
            im.alpha_composite(S.tile(cr), (x * T, y * T))
    a = np.asarray(im)
    lip = np.all(a[..., :3] == np.array(lip_rgb), -1)
    return (a[..., 3] > 0) & ~lip, len(plan) // 3


LIP = {"spring": "earth_dark", "summer": "earth_dark", "fall": "earth_dark", "winter": "brown"}


def corner_check(S, season):
    lip = RGB[IDX[LIP[season]]]
    g, rnd = v3.random_map(9, 18, 11)
    m, _ = overlay_mask(S, g, rnd, lip)
    shown = len(v3.square_corners(m))
    total, nmac = 0, 0
    for s in range(30):
        gg, rr = v3.random_map(100 + s, 20, 14, p=0.5 + 0.02 * (s % 5), smooth=s % 2)
        mm, nm = overlay_mask(S, gg, rr, lip); nmac += nm
        total += len(v3.square_corners(mm))
    return shown, total, nmac


def main():
    S = {s: Season(s) for s in ("spring", "summer", "fall", "winter")}
    for s in ("spring", "fall", "winter"):
        img, _ = compose(S[s])
        img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(OUT / f"forest_v5_{s}_3x.png")
    tiles = []
    for s in ("spring", "summer", "fall", "winter"):
        im, _ = compose(S[s], W=16, H=10, seed=4)
        tiles.append((s, im.resize((im.width * 2, im.height * 2), Image.NEAREST)))
    w, h = tiles[0][1].size
    out = Image.new("RGBA", (2 * w + 24, 2 * h + 56), v3.PAPER); d = ImageDraw.Draw(out)
    for k, (s, im) in enumerate(tiles):
        x, y = 8 + (k % 2) * (w + 8), 8 + (k // 2) * (h + 20)
        out.paste(im, (x, y))
        d.text((x + 2, y + h + 3), s.upper() + (" (v4 master, approved)" if s == "summer" else " (v5 hand-tuned)"), fill=INK)
    out.save(OUT / "forest_v5_seasons.png")
    for s in ("spring", "summer", "fall", "winter"):
        print(s, "corner check shown/sweep/macros:", corner_check(S[s], s))


if __name__ == "__main__":
    main()
