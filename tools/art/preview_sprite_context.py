"""Context preview for pixelize output: each sprite at 8x, at 4x next to the farmer (down-idle)
on the woodland forest floor, and an optional portrait at 2x for a consistency check.
Usage: python3 tools/art/preview_sprite_context.py OUT.png SPRITE.png [SPRITE.png ...]
           [--portrait assets/portraits/x.png] [--labels "A|B"]"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent.parent


def scene(spr):
    tiles = Image.open(ROOT / "assets/tilesets/woodland_tiles.png").convert("RGBA")
    fa, fb = tiles.crop((0, 0, 16, 16)), tiles.crop((16, 0, 32, 16))
    farmer = Image.open(ROOT / "assets/sprites/player_base.png").convert("RGBA").crop((0, 0, 16, 32))
    s = Image.new("RGBA", (64, 48))
    for y in range(0, 48, 16):
        for x in range(0, 64, 16):
            s.paste(fa if (x // 16 + y // 16) % 3 else fb, (x, y))
    s.alpha_composite(farmer, (14, 12))
    s.alpha_composite(spr, (30, 48 - spr.height - 3))
    return s


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out"); p.add_argument("sprites", nargs="+")
    p.add_argument("--portrait"); p.add_argument("--labels", default="")
    a = p.parse_args()
    sp = [Image.open(s).convert("RGBA") for s in a.sprites]
    labels = a.labels.split("|") if a.labels else [Path(s).stem for s in a.sprites]
    cw = max(256, max(s.width * 8 for s in sp))
    W = 8 + len(sp) * (cw + 8) + (136 if a.portrait else 0)
    H = 8 + 256 + 8 + 192 + 28
    out = Image.new("RGBA", (W, H), (232, 222, 200, 255)); d = ImageDraw.Draw(out)
    for k, s in enumerate(sp):
        x = 8 + k * (cw + 8)
        t = Image.new("RGBA", (s.width * 8, s.height * 8), (200, 190, 170, 255))
        t.alpha_composite(s.resize((s.width * 8, s.height * 8), Image.NEAREST)); out.paste(t, (x, 8))
        out.paste(scene(s).resize((256, 192), Image.NEAREST), (x, 272))
        d.text((x + 2, H - 18), labels[k], fill=(43, 29, 36))
    if a.portrait:
        por = Image.open(a.portrait).convert("RGBA")
        x = 8 + len(sp) * (cw + 8)
        out.alpha_composite(por.resize((por.width * 2, por.height * 2), Image.NEAREST), (x, 8))
        d.text((x, 16 + por.height * 2), "portrait 2x", fill=(43, 29, 36))
    out.save(a.out); print("wrote", a.out)


if __name__ == "__main__":
    main()
