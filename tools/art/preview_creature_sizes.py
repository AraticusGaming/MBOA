"""Preview renders for gen_creature_sizes.py (written OUTSIDE the repo; nothing here ships).
  sizes_lineup.png        all four creatures beside the player (16x32) on a 16 px grid, at 1x / 4x / 8x
  sizes_<name>.png        each sheet at 8x on a checker so transparency and cells are visible
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent.parent
NAMES = ("cinderkin", "moss_bun", "blue_jay", "bramble_cub")
BG = (88, 118, 72, 255)
GRID = (70, 96, 58, 255)


def cell(sheet, r, c):
    n = sheet.width // 8
    return sheet.crop((c * n, r * n, c * n + n, r * n + n))


def up(img, s):
    return img.resize((img.width * s, img.height * s), Image.NEAREST)


def lineup(sheets):
    player = Image.open(ROOT / "assets/sprites/player_base.png").convert("RGBA")
    W, H = 224, 80
    img = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 16):
        d.line([(x, 0), (x, H)], fill=GRID)
    for y in range(0, H, 16):
        d.line([(0, y), (W, y)], fill=GRID)
    ground = 64   # feet rest on the line y = 64 (pixel row 63)
    x = 16
    pf = player.crop((0, 0, 16, 32))
    img.alpha_composite(pf, (x, ground - 32)); x += 32
    for n in NAMES:
        sh = sheets[n]
        k = sh.width // 8
        f = cell(sh, 0, 0)
        # centre the cell's anchor (bottom-centre) on a tile edge
        img.alpha_composite(f, (x - k // 2 + 8, ground - k)); x += max(32, k)
    return img


def preview(outdir, outs):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    sheets = {Path(rel).stem: img for rel, img in outs.items()}
    ln = lineup(sheets)
    combo = Image.new("RGBA", (ln.width * 8 + 16, ln.height * (1 + 4 + 8) + 48), (30, 26, 32, 255))
    y = 8
    for s in (1, 4, 8):
        combo.alpha_composite(up(ln, s), (8, y)); y += ln.height * s + 16
    combo.save(out / "sizes_lineup.png")
    up(ln, 8).save(out / "sizes_lineup_8x.png")
    for n, sh in sheets.items():
        k = sh.width // 8
        chk = Image.new("RGBA", sh.size, (60, 52, 62, 255))
        d = ImageDraw.Draw(chk)
        for r in range(4):
            for c in range(8):
                if (r + c) % 2:
                    d.rectangle((c * k, r * k, c * k + k - 1, r * k + k - 1), fill=(72, 64, 74, 255))
        chk.alpha_composite(sh)
        up(chk, 8).save(out / f"sizes_{n}.png")
