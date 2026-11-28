"""Forest v4 previews: packed-earth path (dirt only changed). Writes /workspace/preview/forest_v4_*.png."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import preview_forest_v3 as v3  # noqa: E402
from palette import RGB, IDX  # noqa: E402

OUT = Path("/workspace/preview")
PAPER = (245, 239, 224, 255)
OLD_TILESET = Path("/workspace/preview/forest/v3_summer_tileset.png")
T = 16


def old_dirt_tiles():
    a = np.asarray(Image.open(OLD_TILESET))
    return [a[20 * T:21 * T, (4 + i) * T:(5 + i) * T] for i in range(3)]


def tile_grid(tiles, nx, ny, pick):
    """nx x ny grid of 16px tiles; pick(x,y) -> tile array."""
    im = Image.new("RGBA", (nx * T, ny * T))
    for y in range(ny):
        for x in range(nx):
            t = pick(x, y)
            im.paste(Image.fromarray(t), (x * T, y * T))
    return im


def label(im, text, scale_note=""):
    out = Image.new("RGBA", (im.width, im.height + 22), PAPER)
    out.paste(im, (0, 0))
    ImageDraw.Draw(out).text((8, im.height + 5), text + scale_note, fill=(43, 29, 36))
    return out


def path_preview(summer):
    olds = old_dirt_tiles()
    rng = np.random.default_rng(1)
    old_6 = tile_grid(olds, 6, 6, lambda x, y: olds[int(rng.choice([0, 0, 0, 0, 0, 1, 2]))])
    # new: 4x4 period, 6x6 placement
    dinfo = v3.IDXJ["dirt"]
    nx, ny = dinfo["period"]
    grid = [[np.asarray(summer.tile(cr)) for cr in row] for row in dinfo["tiles"]]
    new_6 = tile_grid(grid, 6, 6, lambda x, y: grid[y % ny][x % nx])
    # closeups: 3x2 tiles at 8x (old random vs new period)
    old_c = tile_grid(olds, 3, 2, lambda x, y: olds[(x + 2 * y) % 3])
    new_c = tile_grid(grid, 3, 2, lambda x, y: grid[y % ny][x % nx])
    S8, S4 = 8, 4
    old_c8 = old_c.resize((old_c.width * S8, old_c.height * S8), Image.NEAREST)
    new_c8 = new_c.resize((new_c.width * S8, new_c.height * S8), Image.NEAREST)
    old_64 = old_6.resize((old_6.width * S4, old_6.height * S4), Image.NEAREST)
    new_64 = new_6.resize((new_6.width * S4, new_6.height * S4), Image.NEAREST)
    # also a path-in-context closeup from the scene (dirt + grass lip)
    scene, _ = v3.compose(summer, W=25, H=15, seed=4, chars=False)
    # crop a path stretch (around the winding dirt in the middle-left of the 25x15 layout)
    ctx = scene.crop((150, 50, 230, 100)).resize((80 * S8, 50 * S8), Image.NEAREST)
    pad, gap = 16, 16
    w = pad + old_c8.width + gap + new_c8.width + pad
    # two rows of closeups, then 6x6, then context
    col_w = max(old_c8.width, old_64.width)
    width = pad * 2 + col_w + gap + col_w
    # heights
    y = pad
    rows = [
        (8, "closeup 3x2 tiles @8x"),
        (old_c8.height, None),
        (8, "6x6 tiling @4x (old: random a/b/c; new: 4x4 period, shows 1.5 repeats)"),
        (old_64.height, None),
        (8, "path in scene @8x (dirt + grass lip, unchanged rim)"),
        (ctx.height, None),
    ]
    # recompute width from content
    width = pad * 2 + max(old_c8.width + gap + new_c8.width,
                          old_64.width + gap + new_64.width,
                          ctx.width)
    height = pad + sum((h if cap is None else 22) for h, cap in rows) + pad + 8
    out = Image.new("RGBA", (width, height), PAPER)
    d = ImageDraw.Draw(out)
    y = pad
    d.text((pad, y), "OLD closeup 3x2 @8x", fill=(43, 29, 36))
    d.text((pad + old_c8.width + gap, y), "NEW closeup 3x2 @8x", fill=(43, 29, 36))
    y += 18
    out.paste(old_c8, (pad, y)); out.paste(new_c8, (pad + old_c8.width + gap, y))
    y += old_c8.height + 10
    d.text((pad, y), "OLD 6x6 tiling @4x  (random dirt_a/b/c — 16px stipple)", fill=(43, 29, 36))
    d.text((pad + old_64.width + gap, y), "NEW 6x6 tiling @4x  (4x4 period, packed earth)", fill=(43, 29, 36))
    y += 18
    out.paste(old_64, (pad, y)); out.paste(new_64, (pad + old_64.width + gap, y))
    y += old_64.height + 10
    d.text((pad, y), "NEW dirt in a path (8x): mostly flat mid-tone, soft light/shade patches, sparse pebbles/cracks, 1px darker lip under grass kept", fill=(43, 29, 36))
    y += 18
    out.paste(ctx, (pad, y))
    return out


def main():
    summer = v3.Season("summer")
    img, plan = v3.compose(summer)
    img.save(OUT / "forest_v4_scene_1x.png")
    img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(OUT / "forest_v4_scene_3x.png")
    print("scene macros", len(plan) // 3)
    path_preview(summer).save(OUT / "forest_v4_path_8x.png")
    # seasons, same small scene as v3
    tiles = []
    for s in ("spring", "summer", "fall", "winter"):
        im, _ = v3.compose(v3.Season(s), W=16, H=10, seed=4)
        tiles.append((s, im.resize((im.width * 2, im.height * 2), Image.NEAREST)))
    w, h = tiles[0][1].size
    out = Image.new("RGBA", (2 * w + 24, 2 * h + 56), PAPER)
    d = ImageDraw.Draw(out)
    for k, (s, im) in enumerate(tiles):
        x, y = 8 + (k % 2) * (w + 8), 8 + (k // 2) * (h + 20)
        out.paste(im, (x, y))
        d.text((x + 2, y + h + 3),
               s.upper() + (" (built)" if s == "summer" else " (palette remap + extras, proof)"),
               fill=(43, 29, 36))
    out.save(OUT / "forest_v4_seasons.png")
    # corner check must stay 0 (dirt is under the grass overlay; still verify)
    g, rnd = v3.random_map(9, 18, 11)
    im, _ = v3.ground(summer, g, None, rnd)
    hits = v3.square_corners(v3.greenmask(im))
    total, seen, nmac = 0, set(), 0
    for s in range(30):
        gg, rr = v3.random_map(100 + s, 20, 14, p=0.5 + 0.02 * (s % 5), smooth=s % 2)
        seen |= {v3.mask_at(gg, x, y) for y in range(gg.shape[0]) for x in range(gg.shape[1]) if gg[y, x]}
        ii, pl = v3.ground(summer, gg, None, rr)
        nmac += len(pl) // 3
        total += len(v3.square_corners(v3.greenmask(ii)))
    print("corner test: shown", len(hits), "sweep", total, "masks", len(seen), "macros", nmac)


if __name__ == "__main__":
    main()
