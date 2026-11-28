"""Forest biome v2: trees + props from generated sources (/workspace/reference/gen/forest2_*).
Writes assets/sprites/forest_trees.png, forest_props.png, forest_shadows.png (+ a JSON index).
Each sprite: pixelize (feature method, wrap outline in lush_shadow), then outline pixels that
touch bark/stone/dirt colours are re-coloured to a warm dark so trunks/rocks are not outlined
in green. Shadows are separate binary-alpha ellipses meant to be drawn at ~45% opacity."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import pixelize as px  # noqa: E402
from palette import IDX, RGB  # noqa: E402

G = Path("/workspace/reference/gen")
WARM = {IDX[n] for n in ("brown_dark", "brown", "brown_mid", "brown_light", "earth", "earth_dark",
                         "earth_light", "tan", "sand", "stone_dark", "stone", "stone_light",
                         "stone_pale", "red_dark", "red", "cream", "white_warm", "pink", "gold",
                         "yellow", "blue", "blue_light")}


def crop_grid(path, cols, rows, k):
    im = Image.open(path).convert("RGB"); w, h = im.width // cols, im.height // rows
    c, r = k % cols, k // cols
    tmp = Path("/tmp") / f"{Path(path).stem}_{k}.png"
    m = int(w * 0.04)  # inset so neighbours' tips never leak into the cell
    im.crop((c * w + m, r * h + m, c * w + w - m, r * h + h - m)).save(tmp)
    return tmp


def warm_outline(idx):
    """outline pixels next to warm (bark/stone/flower) fill -> outline plum instead of green."""
    H, W = idx.shape; out = idx.copy()
    for y in range(H):
        for x in range(W):
            if idx[y, x] != IDX["lush_shadow"]:
                continue
            nb = [idx[y + dy, x + dx] for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))
                  if 0 <= y + dy < H and 0 <= x + dx < W]
            if sum(n in WARM for n in nb) >= 2 and not any(n in (IDX["lush_mid"], IDX["lush_light"],
                                                            IDX["lush_hi"]) for n in nb):
                out[y, x] = IDX["outline"]
    return out


def make(src, height, cell, ramp, contrast=1.0, width=None, max_colors=12, tol=40.0):
    px.set_outline("lush_shadow")
    idx = px.pixelize(str(src), height, method="feature", max_colors=max_colors, outline="wrap", tol=tol,
                      edge_share=0.45, contrast=contrast, only=px.RAMPS[ramp], width=width)
    idx = warm_outline(idx)
    return px.place(px.to_image(idx), cell)


SPRITES = {
    # name: (source, height, cell, ramp, extra kwargs)
    "tree_round": (G / "forest2_tree_round.jpg", 76, (64, 80), "leaf", {"contrast": 0.6, "max_colors": 11}),
    "tree_pine": (G / "forest2_pine.jpg", 74, (48, 80), "leaf", {"contrast": 0.6, "max_colors": 11}),
}
PROPS_A = ["bush_berry", "bush_flower", "bush", "rock_large", "rock_small", "stump", "log",
           "mushrooms", "fern"]
PROPS_A_SIZE = {"bush_berry": (18, (32, 32)), "bush_flower": (18, (32, 32)), "bush": (18, (32, 32)),
                "rock_large": (16, (32, 32)), "rock_small": (10, (16, 16)), "stump": (18, (32, 32)),
                "log": (13, (32, 16)), "mushrooms": (15, (16, 16)), "fern": (16, (32, 32))}
PROPS_B = ["flowers_pink", "flowers_blue", "tall_grass", "tall_grass_seed"]
PROPS_B_SIZE = {"flowers_pink": (12, (16, 16)), "flowers_blue": (13, (16, 16)),
                "tall_grass": (14, (16, 16)), "tall_grass_seed": (15, (16, 16))}


def ellipse(w, h, color="lush_shadow"):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); p = im.load()
    for y in range(h):
        for x in range(w):
            if ((x + 0.5 - w / 2) / (w / 2)) ** 2 + ((y + 0.5 - h / 2) / (h / 2)) ** 2 <= 1:
                p[x, y] = RGB[IDX[color]] + (255,)
    return im


def build(out_dir):
    out = {}
    for n, (src, h, cell, ramp, kw) in SPRITES.items():
        out[n] = make(src, h, cell, ramp, **kw)
    for k, n in enumerate(PROPS_A):
        h, cell = PROPS_A_SIZE[n]
        out[n] = make(crop_grid(G / "forest2_props_a.jpg", 3, 3, k), h, cell, "props2",
                      2.0 if n == "mushrooms" else 1.2)
    for k, n in enumerate(PROPS_B):
        h, cell = PROPS_B_SIZE[n]
        out[n] = make(crop_grid(G / "forest2_props_b.jpg", 2, 2, k), h, cell, "props2", 1.2)
    for n, im in out.items():  # content must fit its cell
        bb = im.getbbox()
        assert bb and bb[2] - bb[0] <= im.width, n
    return out


SHADOWS = {"shadow_tree_round": (44, 12), "shadow_tree_pine": (30, 9), "shadow_bush": (22, 7),
           "shadow_rock": (18, 6), "shadow_small": (12, 4), "shadow_log": (26, 6)}


def sheet(items, cell, cols):
    rows = (len(items) + cols - 1) // cols
    s = Image.new("RGBA", (cols * cell[0], rows * cell[1]), (0, 0, 0, 0)); index = {}
    for k, (n, im) in enumerate(items):
        x, y = (k % cols) * cell[0], (k // cols) * cell[1]
        s.paste(im, (x + (cell[0] - im.width) // 2, y + cell[1] - im.height)); index[n] = [x, y, cell[0], cell[1]]
    return s, index


def main():
    out = build(None)
    adir = ROOT / "assets/sprites"
    trees, ti = sheet([("tree_round", out["tree_round"]), ("tree_pine", out["tree_pine"])], (64, 80), 2)
    props, pi = sheet([(n, out[n]) for n in PROPS_A + PROPS_B], (32, 32), 7)
    sh, si = sheet([(n, ellipse(*wh)) for n, wh in SHADOWS.items()], (48, 16), 6)
    trees.save(adir / "forest_trees.png"); props.save(adir / "forest_props.png"); sh.save(adir / "forest_shadows.png")
    (adir / "forest_sprites.json").write_text(json.dumps({"forest_trees.png": ti, "forest_props.png": pi,
                                                          "forest_shadows.png": si}, indent=1))
    for n, im in out.items():
        im.save(f"/tmp/forest2_{n}.png")
    print("ok", {n: im.getbbox() for n, im in out.items()})


if __name__ == "__main__":
    main()
