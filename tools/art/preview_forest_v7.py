"""Forest v7 previews: multiply-style shadows that darken the ground.

Writes /workspace/preview/forest_v7_summer_3x.png, forest_v7_seasons.png,
forest_v7_shadows_8x.png (before/after: tree on grass, tree on dirt, a bush, mushrooms).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import preview_forest_v5 as v5  # noqa: E402
import preview_forest_v3 as v3  # noqa: E402
import shadows as shd  # noqa: E402

T = 16
OUT = Path("/workspace/preview")
BEFORE = Path("/workspace/preview/forest_v6_summer_1x.png")
INK = (43, 29, 36)
PAPER = v3.PAPER
SPJ = json.loads((v3.ROOT / "assets/sprites/forest_sprites.json").read_text())


def compose(S, W=25, H=15, seed=4, chars=True):
    grass, shade, trees, props, rnd = v3.layout(W, H, seed)
    img, plan = v3.ground(S, grass, shade, rnd)
    items = []
    for tx, ty, kind in trees:
        cx, by = tx * T + 8, ty * T + 14
        shd.apply_shadow(img, S.spr("shadows", f"shadow_tree_{kind}"), cx, by)
        items.append((by, S.spr("trees", f"tree_{kind}"), cx))
    for n, cx, by in props:
        sp = S.spr("props", n)
        if sp is None:
            continue
        # no soft shadow on props — baked contact only
        items.append((by, sp, cx))
    if chars:
        farmer = Image.open(v3.ROOT / "assets/sprites/player_base.png").convert("RGBA").crop((0, 0, 16, 32))
        ck = Image.open(v3.ROOT / "assets/sprites/cinderkin_overworld.png").convert("RGBA").crop((0, 0, 32, 32))
        ck = ck.crop((0, 0, 32, ck.getbbox()[3]))
        for cx in (186, 210):
            shd.apply_shadow(img, S.spr("shadows", "shadow_small"), cx, 118)
        items += [(118, farmer, 186), (119, ck, 210)]
    for by, im, cx in sorted(items, key=lambda t: t[0]):
        img.paste(im, (int(cx - im.width / 2), int(by - im.height)), im)
    return img, plan


# 1x scene crops (25x15 layout, seed 4)
CLOSE = {
    "tree on grass": (8, 22, 72, 58),      # round at (2, 2)
    "tree on dirt": (332, 118, 388, 156),  # pine at (22, 8)
    "bush": (54, 40, 86, 68),              # bush_berry
    "mushrooms": (189, 54, 221, 80),
}


def shadows_sheet(after_1x):
    before = Image.open(BEFORE).convert("RGBA")
    S = 8
    cols = []
    for name, box in CLOSE.items():
        b = before.crop(box).resize(((box[2] - box[0]) * S, (box[3] - box[1]) * S), Image.NEAREST)
        a = after_1x.crop(box).resize(b.size, Image.NEAREST)
        cell = Image.new("RGBA", (b.width * 2 + 24, b.height + 36), PAPER)
        d = ImageDraw.Draw(cell)
        d.text((8, 4), name + "  BEFORE (v6 coloured oval)", fill=INK)
        d.text((b.width + 20, 4), "AFTER (darkens the ground)", fill=INK)
        cell.paste(b, (8, 22)); cell.paste(a, (b.width + 20, 22))
        cols.append(cell)
    pad = 12
    w = max(c.width for c in cols)
    h = sum(c.height for c in cols) + pad * (len(cols) + 1) + 22
    out = Image.new("RGBA", (w + pad * 2, h), PAPER)
    d = ImageDraw.Draw(out)
    d.text((pad, 6), "v7 shadows @8x: ground is darkened along its own ramp; no painted oval", fill=INK)
    y = 28
    for c in cols:
        out.paste(c, (pad, y)); y += c.height + pad
    return out


def main():
    Seasons = {s: v5.Season(s) for s in ("spring", "summer", "fall", "winter")}
    summer, _ = compose(Seasons["summer"])
    summer.save(OUT / "forest_v7_summer_1x.png")
    summer.resize((summer.width * 3, summer.height * 3), Image.NEAREST).save(OUT / "forest_v7_summer_3x.png")
    shadows_sheet(summer).save(OUT / "forest_v7_shadows_8x.png")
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
        d.text((x + 2, y + h + 3), s.upper() + " (v7 shadows)", fill=INK)
    out.save(OUT / "forest_v7_seasons.png")
    print("previews written")


if __name__ == "__main__":
    main()
