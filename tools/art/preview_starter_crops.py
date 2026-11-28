"""Starter crops previews: crops_starter_v1_8x.png (labelled sheet + icons) and
crops_starter_v1_field_3x.png (crops on tilled soil beside the farmer; waxweed under a tree)."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import grassland_map as gm  # noqa: E402

ROOT = HERE.parent.parent
OUT = Path("/workspace/preview")
INK, PAPER = (43, 29, 36), (232, 222, 200, 255)
ROWS = ["waxweed", "carrot", "strawberry", "potato", "cabbage"]
STAGES = ["seed", "sprout", "growing", "ripe"]
ICONS = ["waxweed", "waxweed_dried", "carrot", "strawberry", "potato", "cabbage"]
T = 16


def sheet_preview(v="v1"):
    sh = Image.open(ROOT / "assets/sprites/crops_starter.png").convert("RGBA")
    S = 8
    W = 150 + 4 * T * S + 40 + 6 * T * S // 2 * 0 + 0
    out = Image.new("RGBA", (150 + 64 * S + 30, 40 + 80 * S + 190), PAPER)
    d = ImageDraw.Draw(out)
    for k, s in enumerate(STAGES):
        d.text((150 + k * 16 * S + 40, 14), f"{k} {s}", fill=INK)
    for r, n in enumerate(ROWS):
        y = 34 + r * 16 * S
        d.rectangle((146, y, 150 + 64 * S + 2, y + 16 * S), fill=(122, 90, 60, 255))
        d.text((10, y + 60), f"row {r}: {n}", fill=INK)
        for c in range(4):
            fr = sh.crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16)).resize((16 * S, 16 * S), Image.NEAREST)
            out.alpha_composite(fr, (150 + c * 16 * S, y))
    y0 = 34 + 5 * 16 * S + 30
    d.text((10, y0 - 18), "harvest icons (item_<name>.png, 16x16) at 8x:", fill=INK)
    for i, n in enumerate(ICONS):
        ic = Image.open(ROOT / f"assets/sprites/item_{n}.png").convert("RGBA").resize((16 * 6, 16 * 6), Image.NEAREST)
        x = 10 + i * (16 * 6 + 10)
        d.rectangle((x - 2, y0 - 2, x + 16 * 6 + 2, y0 + 16 * 6 + 2), fill=(122, 90, 60, 255))
        out.alpha_composite(ic, (x, y0))
        d.text((x, y0 + 16 * 6 + 6), n, fill=INK)
    return out


def field(season="summer"):
    S = gm.Season(season)
    rows = ["." * 22 for _ in range(12)]
    farmer = Image.open(ROOT / "assets/sprites/player_base.png").convert("RGBA").crop((0, 0, 16, 32))
    objects = [("forest:tree_round", 56, 84), ("forest:tree_round", 300, 60), ("wildflowers_daisy", 330, 24),
               ("tall_grass", 20, 120)]
    img, _ = gm.render(S, rows, [], objects, [(farmer, 232, 132)])
    ft = Image.open(ROOT / "assets/tilesets/farm_tiles.png").convert("RGBA")
    dry, wet = ft.crop((4 * T, 0, 5 * T, T)), ft.crop((5 * T, 0, 6 * T, T))
    sh = Image.open(ROOT / "assets/sprites/crops_starter.png").convert("RGBA")

    def plant(tx, ty, row, stage, soil):
        img.paste(soil, (tx * T, ty * T))
        img.alpha_composite(sh.crop((stage * 16, row * 16, stage * 16 + 16, row * 16 + 16)), (tx * T, ty * T))

    # waxweed: planted in the tilled strip right under the oak (needs a tree beside it)
    for k in range(4):
        plant(1 + k, 5, 0, k, dry if k % 2 == 0 else wet)
    # field: one row per crop, stages left to right, a second ripe tile at the end
    for r in range(1, 5):
        for k in range(5):
            plant(8 + k, 4 + r, r, min(k, 3), wet if r % 2 else dry)
    return img


def main():
    sheet_preview().save(OUT / "crops_starter_v1_8x.png")
    f = field()
    f.resize((f.width * 3, f.height * 3), Image.NEAREST).save(OUT / "crops_starter_v1_field_3x.png")


if __name__ == "__main__":
    main()
