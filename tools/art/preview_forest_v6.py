"""Forest v6 previews: grounded trees/bushes.

Writes /workspace/preview/forest_v6_seasons.png, forest_v6_summer_3x.png,
forest_v6_grounding_8x.png (before/after closeups). Soft shadows are drawn so the
sprite sits ON them; tight contact is baked into the sprite."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import grounding as gd  # noqa: E402
import preview_forest_v5 as v5  # noqa: E402
import preview_forest_v3 as v3  # noqa: E402

T = 16
OUT = Path("/workspace/preview")
BEFORE = Path("/workspace/preview/forest/v6_before_1x.png")
INK = (43, 29, 36)
PAPER = v3.PAPER


def shadow_on(base, sh, cx, by, alpha=gd.SHADOW_ALPHA):
    if sh is None:
        return
    a = np.asarray(sh).copy()
    a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
    x, y = gd.shadow_pos(cx, by, sh)
    base.alpha_composite(Image.fromarray(a), (x, y))


def compose(S, W=25, H=15, seed=4, chars=True):
    grass, shade, trees, props, rnd = v3.layout(W, H, seed)
    img, plan = v3.ground(S, grass, shade, rnd)
    items = []
    for tx, ty, kind in trees:
        cx, by = tx * T + 8, ty * T + 14
        shadow_on(img, S.spr("shadows", f"shadow_tree_{kind}"), cx, by)
        items.append((by, S.spr("trees", f"tree_{kind}"), cx))
    for n, cx, by in props:
        sp = S.spr("props", n)
        if sp is None:
            continue
        sname = {"bush_berry": "shadow_bush", "bush_flower": "shadow_bush", "bush": "shadow_bush",
                 "rock_large": "shadow_rock", "log": "shadow_log", "stump": "shadow_rock"}.get(n, "shadow_small")
        shadow_on(img, S.spr("shadows", sname), cx, by)
        items.append((by, sp, cx))
    if chars:
        farmer = Image.open(v3.ROOT / "assets/sprites/player_base.png").convert("RGBA").crop((0, 0, 16, 32))
        ck = Image.open(v3.ROOT / "assets/sprites/cinderkin_overworld.png").convert("RGBA").crop((0, 0, 32, 32))
        ck = ck.crop((0, 0, 32, ck.getbbox()[3]))
        for cx in (186, 210):
            shadow_on(img, S.spr("shadows", "shadow_small"), cx, 118)
        items += [(118, farmer, 186), (119, ck, 210)]
    for by, im, cx in sorted(items, key=lambda t: t[0]):
        img.paste(im, (int(cx - im.width / 2), int(by - im.height)), im)
    return img, plan


# closeup boxes in the 1x 25x15 scene (same as the saved before image)
CLOSE = {
    "tree_round": (176, 34, 224, 72),   # (12,3) tree
    "bush_berry": (54, 40, 86, 68),
    "bush": (214, 180, 246, 208),
}


def grounding_sheet(after_1x):
    before = Image.open(BEFORE).convert("RGBA")
    S = 8
    cols = []
    for name, box in CLOSE.items():
        b = before.crop(box).resize(((box[2] - box[0]) * S, (box[3] - box[1]) * S), Image.NEAREST)
        a = after_1x.crop(box).resize(b.size, Image.NEAREST)
        cap_h = 36
        cell = Image.new("RGBA", (b.width * 2 + 24, b.height + cap_h + 8), PAPER)
        d = ImageDraw.Draw(cell)
        d.text((8, 4), name + "  BEFORE", fill=INK)
        d.text((b.width + 20, 4), "AFTER", fill=INK)
        cell.paste(b, (8, 22)); cell.paste(a, (b.width + 20, 22))
        cols.append(cell)
    pad = 12
    w = max(c.width for c in cols)
    h = sum(c.height for c in cols) + pad * (len(cols) + 1) + 22
    out = Image.new("RGBA", (w + pad * 2, h), PAPER)
    d = ImageDraw.Draw(out)
    d.text((pad, 6), "v6 grounding @8x: tufts overlap the base, tight baked contact shadow, soft shadow sits under the sprite", fill=INK)
    y = 28
    for c in cols:
        out.paste(c, (pad, y)); y += c.height + pad
    return out


def main():
    Seasons = {s: v5.Season(s) for s in ("spring", "summer", "fall", "winter")}
    summer, _ = compose(Seasons["summer"])
    summer.resize((summer.width * 3, summer.height * 3), Image.NEAREST).save(OUT / "forest_v6_summer_3x.png")
    summer.save(OUT / "forest_v6_summer_1x.png")
    grounding_sheet(summer).save(OUT / "forest_v6_grounding_8x.png")
    tiles = []
    for s in ("spring", "summer", "fall", "winter"):
        im, _ = compose(Seasons[s], W=16, H=10, seed=4)
        tiles.append((s, im.resize((im.width * 2, im.height * 2), Image.NEAREST)))
    w, h = tiles[0][1].size
    out = Image.new("RGBA", (2 * w + 24, 2 * h + 56), PAPER)
    d = ImageDraw.Draw(out)
    for k, (s, im) in enumerate(tiles):
        x, y = 8 + (k % 2) * (w + 8), 8 + (k // 2) * (h + 20)
        out.paste(im, (x, y))
        d.text((x + 2, y + h + 3), s.upper() + " (v6 grounded)", fill=INK)
    out.save(OUT / "forest_v6_seasons.png")
    print("previews written")


if __name__ == "__main__":
    main()
