"""Forest look-test previews: tiles/props sheet 8x, 4x4 tiling check, mock 320x180 scene 1x/3x,
old-vs-new woodland compare. Inputs from /workspace/preview/forest (texture_tiles.py+pixelize)."""
import random
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent.parent
F = Path("/workspace/preview/forest"); OUT = Path("/workspace/preview")
T = 16
ld = lambda n: Image.open(F / n).convert("RGBA")
ground, path, dirt = ld("forest_ground.png"), ld("forest_path.png"), ld("forest_dirt.png")
G = [ground.crop((i * T, 0, i * T + T, T)) for i in range(ground.width // T)]
pick = lambda r: G[0] if r.random() < 0.7 or len(G) == 1 else r.choice(G[1:])  # base-dominant mix
PT = [path.crop((m * T, 0, m * T + T, T)) for m in range(16)]
props = {n: ld(f"prop_{n}.png") for n in ("bush", "rock", "log", "fern")}
tree = ld("tree_pine.png")
paper = (232, 222, 200, 255)


def tiles_sheet():
    S = 8
    row1 = G + [dirt]
    W = 8 + 16 * (T * S + 8)
    H = 8 + 2 * (T * S + 8) + 24 + 32 * S + 8 + 80 * S + 8
    out = Image.new("RGBA", (W, 8 + (T * S + 8) * 2 + 24 + 80 * S // 2 + 16), paper)
    d = ImageDraw.Draw(out)
    for i, t in enumerate(row1):
        out.paste(t.resize((T * S, T * S), Image.NEAREST), (8 + i * (T * S + 8), 8))
    d.text((8 + len(row1) * (T * S + 8), 16), "ground A/B/C + dirt", fill=(43, 29, 36))
    for m, t in enumerate(PT):
        out.paste(t.resize((T * S, T * S), Image.NEAREST), (8 + m * (T * S + 8), 8 + T * S + 8))
        d.text((10 + m * (T * S + 8), 10 + T * S + 8), str(m), fill=(255, 255, 255))
    y = 8 + 2 * (T * S + 8) + 8
    x = 8
    s2 = 4  # props + tree at 4x so the sheet stays a sane size
    for n in ("bush", "rock", "log", "fern"):
        im = props[n]
        z = im.resize((im.width * S, im.height * S), Image.NEAREST)
        bg = Image.new("RGBA", z.size, (200, 190, 170, 255)); bg.alpha_composite(z)
        out.paste(bg, (x, y)); d.text((x, y + z.height + 2), n, fill=(43, 29, 36)); x += z.width + 16
    z = tree.resize((tree.width * s2, tree.height * s2), Image.NEAREST)
    bg = Image.new("RGBA", z.size, (200, 190, 170, 255)); bg.alpha_composite(z)
    out = out.crop((0, 0, max(out.width, x + z.width + 8), max(out.height, y + z.height + 24)))
    out2 = Image.new("RGBA", out.size, paper); out2.paste(out, (0, 0)); out = out2
    out.paste(bg, (x, y)); ImageDraw.Draw(out).text((x, y + z.height + 2), "pine 48x80 (4x)", fill=(43, 29, 36))
    out.save(OUT / "forest_test_tiles_8x.png")


def tiling():
    rnd = random.Random(3)
    S = 4
    a = Image.new("RGBA", (T * 4, T * 4)); b = Image.new("RGBA", (T * 4, T * 4))
    for y in range(4):
        for x in range(4):
            a.paste(G[0], (x * T, y * T)); b.paste(pick(rnd), (x * T, y * T))
    c = Image.new("RGBA", (T * 4, T * 4))
    for y in range(4):
        for x in range(4):
            c.paste(dirt, (x * T, y * T))
    out = Image.new("RGBA", (3 * (64 * S + 8) + 8, 64 * S + 32), paper)
    d = ImageDraw.Draw(out)
    for k, (im, lab) in enumerate(((a, "base A x16"), (b, "A 70% / B,C random"), (c, "dirt x16"))):
        out.paste(im.resize((64 * S, 64 * S), Image.NEAREST), (8 + k * (64 * S + 8), 8))
        d.text((8 + k * (64 * S + 8), 64 * S + 14), lab, fill=(43, 29, 36))
    out.save(OUT / "forest_test_tiling.png")


def scene():
    rnd = random.Random(11)
    W, H = 320, 180
    s = Image.new("RGBA", (W, H))
    cols, rows = W // T, (H + T - 1) // T
    # path: comes from the left edge, runs east, turns south at column 9
    pathset = {(x, 5) for x in range(0, 10)} | {(9, y) for y in range(5, rows)}
    for y in range(rows):
        for x in range(cols):
            if (x, y) in pathset:
                m = ((x, y - 1) in pathset) * 1 + ((x + 1, y) in pathset) * 2 + \
                    ((x, y + 1) in pathset) * 4 + ((x - 1, y) in pathset) * 8
                if x == 0: m |= 8
                if y == rows - 1: m |= 4
                s.paste(PT[m], (x * T, y * T))
            else:
                s.paste(pick(rnd), (x * T, y * T))
    sprites = []  # (base_y, image, x)
    for (tx, ty) in [(1, 3), (4, 2), (13, 2), (16, 4), (18, 8), (14, 10), (2, 10), (5, 12), (18, 12), (0, 7)]:
        sprites.append((ty * T + 16, tree, tx * T - 16))
    for n, x, y in (("bush", 196, 92), ("rock", 120, 62), ("log", 40, 120), ("fern", 176, 120),
                    ("fern", 68, 66), ("rock", 250, 150), ("bush", 100, 140), ("fern", 300, 70)):
        im = props[n]; sprites.append((y + im.height, im, x - im.width // 2))
    farmer = Image.open(ROOT / "assets/sprites/player_base.png").convert("RGBA").crop((0, 0, 16, 32))
    ck = Image.open(ROOT / "assets/sprites/cinderkin_overworld.png").convert("RGBA")
    if ck.width > 32: ck = ck.crop((0, 0, 32, 32))
    sprites.append((100, farmer, 148)); sprites.append((101, ck, 116 + 0))
    for base, im, x in sorted(sprites, key=lambda t: t[0]):
        s.alpha_composite(im, (x, base - im.height)) if x >= 0 and x + im.width <= W and base - im.height >= 0 \
            else s.paste(im, (x, base - im.height), im)
    s.save(OUT / "forest_test_scene_1x.png")
    s.resize((W * 3, H * 3), Image.NEAREST).save(OUT / "forest_test_scene_3x.png")
    old = Image.open(ROOT / "assets/backgrounds/woodland_room.png").convert("RGBA").crop((0, 0, W, H))
    cmp_ = Image.new("RGBA", (W * 2 * 2 + 24, H * 2 + 32), paper)
    cmp_.paste(old.resize((W * 2, H * 2), Image.NEAREST), (8, 8))
    cmp_.paste(s.resize((W * 2, H * 2), Image.NEAREST), (W * 2 + 16, 8))
    d = ImageDraw.Draw(cmp_)
    d.text((8, H * 2 + 14), "OLD woodland (code-drawn), 2x", fill=(43, 29, 36))
    d.text((W * 2 + 16, H * 2 + 14), "NEW forest look test (generate + pixelize), 2x", fill=(43, 29, 36))
    cmp_.save(OUT / "forest_test_old_vs_new.png")


if __name__ == "__main__":
    tiles_sheet(); tiling(); scene(); print("ok")
