"""Grassland v2 previews (built with grassland_map from an ASCII template map):
grass_v2_scene_3x.png, grass_v2_seasons.png, grass_v2_sheet_4x.png + edge checks
(square corners AND staircases) on the scene in 4 seasons and a random-map sweep (--sweep)."""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import grassland_map as gm  # noqa: E402

OUT = Path("/workspace/preview")
INK, PAPER = (43, 29, 36), (232, 222, 200, 255)
SEASONS = ("spring", "summer", "fall", "winter")

SCENE = [
    "FFFFFFF..........==......",
    "FFFFFF...........==......",
    "FFFFF....TTTT....==......",
    "FFFF.....TTTT....==......",
    "FFF......TTTT....==......",
    "FF...............==......",
    "F................==......",
    "................===......",
    "..............====.......",
    "======......=============",
    "=========================",
    "..=======.........=====..",
    ".........................",
    ".........................",
    ".........................",
]
PREFABS = [("pond_bean", 20, 1), ("tall_patch_l", 2, 12), ("tall_patch_s", 18, 12)]
OBJECTS = [
    ("forest:tree_pine", 24, 30), ("forest:tree_round", 64, 46), ("forest:tree_pine", 14, 94),
    ("forest:tree_round", 100, 14), ("forest:bush_berry", 70, 78),
    ("tree_apple", 216, 110),
    ("wildflowers_daisy", 120, 120), ("wildflowers_pink", 262, 70), ("wildflowers_gold", 70, 126),
    ("wildflowers_blue", 300, 236), ("wildflowers_daisy", 160, 236), ("boulder", 250, 125),
    ("stones", 375, 116), ("shrub", 140, 40), ("shrub", 384, 200), ("tall_grass", 150, 70),
    ("tall_grass_seed", 236, 206), ("tall_grass", 290, 120), ("boulder", 120, 220),
    ("wildflowers_gold", 250, 30), ("stones", 40, 140), ("wildflowers_blue", 196, 90),
]


def chars():
    farmer = Image.open(gm.ROOT / "assets/sprites/player_base.png").convert("RGBA").crop((0, 0, 16, 32))
    ck = Image.open(gm.ROOT / "assets/sprites/cinderkin_overworld.png").convert("RGBA").crop((0, 0, 32, 32))
    ck = ck.crop((0, 0, 32, ck.getbbox()[3]))
    return [(farmer, 118, 170), (ck, 142, 171)]


def random_rows(seed, W=18, H=12):
    """random custom map: forest blob top-left, road band, tall + pond blobs (respecting the rules)."""
    rnd = random.Random(seed)
    def blob(cx, cy, rx, ry):
        g = np.zeros((H, W), bool)
        ph = [rnd.random() * 6.28 for _ in range(3)]
        for y in range(H):
            for x in range(W):
                th = np.arctan2(y - cy, x - cx)
                r = 1 + 0.25 * np.sin(2 * th + ph[0]) + 0.15 * np.sin(3 * th + ph[1])
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= r * r:
                    g[y, x] = True
        return g
    a = np.full((H, W), ".")
    a[blob(rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(3, 6), rnd.uniform(2, 5))] = "F"
    yr = rnd.randint(8, 9)
    for x in range(W):
        c = yr + 1.2 * np.sin(x / rnd.uniform(2.5, 4.5) + rnd.random())
        for y in range(H):
            if abs(y + 0.5 - c) <= rnd.choice([0.9, 1.2]):
                a[y, x] = "="
    F = a == "F"
    near_road = np.zeros_like(F)
    R = a == "="
    for y in range(H):
        for x in range(W):
            near_road[y, x] = R[max(0, y - 2):y + 3, max(0, x - 2):x + 3].any()
    a[F & near_road] = "."
    for kind, cx, cy in (("T", rnd.uniform(8, 12), rnd.uniform(2, 5)), ("~", rnd.uniform(12, 16), rnd.uniform(2, 5))):
        b = blob(cx, cy, rnd.uniform(1.5, 3.5), rnd.uniform(1.2, 2.5))
        ok = (a == ".") & b
        # 1 cell of meadow around tall/pond, no forest ring contact
        for y in range(H):
            for x in range(W):
                if ok[y, x] and not (np.isin(a[max(0, y - 1):y + 2, max(0, x - 1):x + 2], [".", kind]).all()):
                    ok[y, x] = False
        a[ok] = kind
    return ["".join(r) for r in a]


def sheet_preview(S):
    ts = S.sheet
    bg = Image.new("RGBA", ts.size, (60, 44, 38, 255)); bg.alpha_composite(ts)
    sp = Image.new("RGBA", (64 + 8 + S.props.width, 80), (60, 44, 38, 255))
    sp.alpha_composite(S.trees, (0, 0)); sp.alpha_composite(S.props, (72, 0))
    big = bg.resize((bg.width * 2, bg.height * 2), Image.NEAREST)
    sbig = sp.resize((sp.width * 4, sp.height * 4), Image.NEAREST)
    out = Image.new("RGBA", (big.width + sbig.width + 40, max(big.height, sbig.height) + 40), PAPER)
    out.paste(big, (12, 28)); out.paste(sbig, (big.width + 28, 28))
    d = ImageDraw.Draw(out)
    d.text((12, 8), "grassland_biome_summer.png @2x (full sheet: 4 sets x 4 variants x 83 tiles)", fill=INK)
    d.text((big.width + 28, 8), "trees + props (summer) @4x", fill=INK)
    notes = ["rows per variant: 47 blob + 36 diagonal tiles", "sets: meadow | blend (meadow over forest grass)",
             "      | tall grass | pond", "then: full tiles, macro corners x4 sets, road atlas,",
             "prefabs: pond_round / pond_bean / pond_long, tall_patch_s / _l"]
    for k, t in enumerate(notes):
        d.text((big.width + 28, sbig.height + 44 + k * 16), t, fill=INK)
    # closeup of the forest blend + a pond prefab + tall patch @4x
    return out


def main():
    S = {s: gm.Season(s) for s in SEASONS}
    img, lay = gm.render(S["summer"], SCENE, PREFABS, [(n, x, y) for n, x, y in OBJECTS], chars())
    img.save(OUT / "grass_v2_scene_1x.png")
    img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(OUT / "grass_v2_scene_3x.png")
    print("summer scene:", gm.check(lay, "summer"), flush=True)
    sheet_preview(S["summer"]).save(OUT / "grass_v2_sheet_4x.png")
    tiles = []
    for s in SEASONS:
        im, lay = gm.render(S[s], SCENE, PREFABS, OBJECTS, chars())
        if s != "summer":
            print(s, "scene:", gm.check(lay, s), flush=True)
        tiles.append((s, im.resize((im.width * 2, im.height * 2), Image.NEAREST)))
    w, h = tiles[0][1].size
    out = Image.new("RGBA", (2 * w + 24, 2 * h + 56), PAPER); d = ImageDraw.Draw(out)
    for k, (s, im) in enumerate(tiles):
        x, y = 8 + (k % 2) * (w + 8), 8 + (k // 2) * (h + 20)
        out.paste(im, (x, y)); d.text((x + 2, y + h + 3), s.upper(), fill=INK)
    out.save(OUT / "grass_v2_seasons.png")
    if "--sweep" in sys.argv:
        n = int(sys.argv[sys.argv.index("--sweep") + 1]) if len(sys.argv) > sys.argv.index("--sweep") + 1 else 30
        for s in ("summer", "winter"):
            tot = {}
            for seed in range(n):
                rows = random_rows(seed)
                _, lay = gm.render(S[s], rows)
                for k, v in gm.check(lay, s).items():
                    for kk, vv in v.items():
                        tot[f"{k}.{kk}"] = tot.get(f"{k}.{kk}", 0) + vv
                        if vv:
                            print("  hit", s, seed, k, kk, vv, flush=True)
            print(f"sweep {s} ({n} maps):", tot, flush=True)


if __name__ == "__main__":
    main()
