"""Soft ground shadows for the forest biome (v7).

The shadow *sheet* is a multiply mask, not palette-locked terrain art:
  * cool near-black core + cool dark-grey rim (2-step falloff; rim is dithered so
    there is no hard oval)
  * binary alpha (0/255)
  * all seasons share one sheet (`assets/sprites/forest_shadows.png`)

In Godot, draw it on the ground under the sprite with a CanvasItemMaterial set to
**Multiply** (preferred). Do not modulate a lush-green ellipse at 0.45 alpha — that
paints a stain. Multiply makes the shadow darken whatever is underneath.

In the art preview we do the same thing on-palette: each covered ground pixel is
mapped to the next (rim) or second (core) darker tone of its own ramp
(grass -> dark grass, dirt -> dark dirt, snow -> cool blue-grey).

Placement (origin = sprite bottom-center `(cx, by)`), after cropping the 64x16 cell
to its opaque bbox:

    top-left = (cx - sh.width/2, by + FORWARD - sh.height)   # FORWARD = 1

so the shadow sits under / behind the canopy, centered on the trunk, and extends
at most 2px in front of the trunk base.

Props, stump and log do not use a soft shadow — the baked contact in the sprite is
enough (a second oval read as a halo). A tiny `shadow_small` remains for characters.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from palette import IDX, RGB  # noqa: E402

# multiply-mask colours (NOT in the game palette; this sheet is a mask)
CORE_RGB = (22, 24, 32)    # cool near-black
RIM_RGB = (90, 94, 108)    # cool dark grey
CELL = (64, 16)
FORWARD = 1  # px the shadow may peek in front of the trunk base

# (width, height) of the ellipse; short and wide, under the canopy
TREE_SHADOWS = {
    "shadow_tree_round": (52, 6),
    "shadow_tree_pine": (38, 5),
}
# characters only; prop keys exist in the sheet but are empty (do not draw)
CHAR_SHADOWS = {
    "shadow_small": (8, 3),
}
SKIP_DRAW = ("shadow_bush", "shadow_rock", "shadow_log")  # baked contact is enough


# light -> dark ramps: a covered pixel moves one (rim) or two (core) steps down
_RAMPS = (
    # summer grass / foliage on the ground
    ("lush_hi", "lush_light", "lush_mid", "lush_dark", "lush_shadow", "canopy_deep"),
    # meadow (grassland biome) -> shares the forest's dark end
    ("meadow_hi", "meadow_light", "meadow_mid", "meadow_dark", "lush_dark", "lush_shadow"),
    # pond
    ("water_light", "water", "water_deep", "blue_dark"),
    # spring grass
    ("green_pale", "green_light", "green_grass", "green", "green_forest", "green_dark", "canopy_deep"),
    # fall grass + litter
    ("grass_fall_light", "grass_fall", "grass_fall_dark", "loam_dark", "outline"),
    ("gold", "gold_dark", "rust", "red_dark", "outline"),
    ("yellow_pale", "yellow", "gold", "gold_dark", "rust"),
    ("orange", "rust", "red_dark", "outline"),
    ("ember_amber", "orange", "rust", "red_dark"),
    ("crimson", "red_dark", "outline"),
    ("red", "red_dark", "outline"),
    # packed earth
    ("tan", "earth_light", "earth", "earth_dark", "soil_wet", "soil_dark"),
    ("earth_light", "earth", "earth_dark", "soil_wet", "soil_dark"),
    ("sand", "tan", "brown_light", "brown_mid", "brown", "brown_dark", "soil_dark"),
    ("brown_light", "brown_mid", "brown", "brown_dark", "soil_dark"),
    ("brown_mid", "brown", "brown_dark", "soil_dark"),
    ("earth", "earth_dark", "soil_wet", "soil_dark"),
    ("earth_dark", "soil_wet", "soil_dark"),
    # stone / pebble
    ("stone_pale", "stone_light", "stone", "stone_dark", "outline"),
    # snow
    ("white_warm", "snow", "snow_shade", "blue_light", "blue", "blue_dark"),
    ("snow", "snow_shade", "blue_light", "blue_dark"),
    ("cream", "tan", "brown_mid", "brown"),
    # leftovers
    ("pine_light", "pine", "canopy_deep"),
    ("moss", "loam", "loam_dark"),
    ("loam", "loam_dark", "outline"),
    ("pink", "red", "red_dark"),
    ("blue_light", "blue", "blue_dark"),
    ("bark_grey_light", "bark_grey", "outline"),
)


def _darken_map():
    m = {}
    for ramp in _RAMPS:
        ids = [IDX[n] for n in ramp]
        for i in range(len(ids) - 1):
            m.setdefault(ids[i], ids[i + 1])
    return m


DARKEN = _darken_map()
RGB2I = {tuple(RGB[i]): i for i in range(len(RGB))}


def darken_rgb(rgb, steps=1):
    """map a palette RGB triple `steps` tones darker along its ramp; unknown colours stay."""
    idx = RGB2I.get(tuple(int(c) for c in rgb[:3]))
    if idx is None:
        return tuple(rgb[:3])
    for _ in range(steps):
        idx = DARKEN.get(idx, idx)
    return tuple(int(c) for c in RGB[idx])


def _hash(*v):
    h = 2166136261
    for x in v:
        h = ((h ^ (int(x) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 16; h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13; h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 0xFFFFFFFF


def soft_ellipse(w, h):
    """int array [h,w]: 0 clear, 1 rim (dithered), 2 core. No hard oval outline."""
    out = np.zeros((h, w), np.uint8)
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    rx, ry = max(w / 2.0, 0.75), max(h / 2.0, 0.75)
    core = 0.62
    for y in range(h):
        for x in range(w):
            nx, ny = (x - cx) / rx, (y - cy) / ry
            d = (nx * nx + ny * ny) ** 0.5
            if d <= core:
                out[y, x] = 2
            elif d <= 1.0:
                t = (d - core) / (1.0 - core)
                # irregular nibble, not a checkerboard (that read as grit on packed earth)
                hsh = _hash(x, y, w)
                if t < 0.4:
                    out[y, x] = 2 if hsh < 0.65 else 1
                elif hsh < 0.55 * (1.0 - t):
                    out[y, x] = 1
    return out


def ellipse_image(w, h):
    lv = soft_ellipse(w, h)
    a = np.zeros((h, w, 4), np.uint8)
    a[lv == 2, :3] = CORE_RGB
    a[lv == 1, :3] = RIM_RGB
    a[lv > 0, 3] = 255
    return Image.fromarray(a, "RGBA")


def shadow_pos(cx, by, sh, forward=FORWARD):
    """top-left of a tightly cropped shadow so at most `forward` px sits in front of `by`."""
    return int(cx - sh.width / 2), int(by + forward - sh.height)


def apply_shadow(base, sh, cx, by, forward=FORWARD):
    """darken `base` (PIL RGBA) under the multiply mask `sh`. In-place."""
    if sh is None:
        return
    bb = sh.getbbox()
    if bb is None:
        return
    sh = sh.crop(bb)
    x0, y0 = shadow_pos(cx, by, sh, forward)
    dst = np.array(base, copy=True)
    src = np.asarray(sh)
    H, W = dst.shape[:2]
    shh, shw = src.shape[:2]
    for y in range(shh):
        yy = y0 + y
        if yy < 0 or yy >= H:
            continue
        for x in range(shw):
            if src[y, x, 3] == 0:
                continue
            xx = x0 + x
            if xx < 0 or xx >= W or dst[yy, xx, 3] == 0:
                continue
            r, g, b = darken_rgb(dst[yy, xx, :3], 1)
            dst[yy, xx, 0] = r
            dst[yy, xx, 1] = g
            dst[yy, xx, 2] = b
    # dst is a view of base if we used np.asarray on a writable image; re-copy to be safe
    base.paste(Image.fromarray(dst), (0, 0))


def build_sheet():
    """64x16 cells, 6 columns: two tree shadows, then empty prop slots, then shadow_small."""
    names = ["shadow_tree_round", "shadow_tree_pine", "shadow_bush", "shadow_rock",
             "shadow_small", "shadow_log"]
    cw, ch = CELL
    sheet = Image.new("RGBA", (cw * len(names), ch), (0, 0, 0, 0))
    index = {}
    sizes = {}
    for i, n in enumerate(names):
        if n in TREE_SHADOWS:
            w, h = TREE_SHADOWS[n]
            im = ellipse_image(w, h)
            sizes[n] = [w, h]
        elif n in CHAR_SHADOWS:
            w, h = CHAR_SHADOWS[n]
            im = ellipse_image(w, h)
            sizes[n] = [w, h]
        else:
            im = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
            sizes[n] = [0, 0]
        # bottom-center in the cell
        x = i * cw + (cw - im.width) // 2
        y = ch - im.height
        sheet.paste(im, (x, y), im)
        index[n] = [i * cw, 0, cw, ch]
    return sheet, index, sizes


def write(sdir):
    sdir = Path(sdir)
    sheet, index, sizes = build_sheet()
    sheet.save(sdir / "forest_shadows.png")
    path = sdir / "forest_sprites.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    old["forest_shadows.png"] = index
    old["shadow_draw"] = {
        "note": (
            "Soft shadows are a MULTIPLY mask, not a coloured ellipse. "
            "Sheet uses cool near-black (core) and cool dark-grey (dithered rim) at alpha 0/255 — "
            "these two neutrals are mask values, not game-palette colours. "
            "In Godot: CanvasItemMaterial with Blend Mode = Multiply, drawn on the ground under the "
            "sprite (do not use modulate.a = 0.45 on a lush-green oval; that paints a stain). "
            "Multiply darkens whatever is underneath (grass stays green but darker, dirt stays brown "
            "but darker, snow goes cool blue-grey). "
            "Origin = sprite bottom-center (cx, by). Crop the 64x16 cell to its opaque bbox, then "
            f"top-left = (cx - sh.width/2, by + {FORWARD} - sh.height) so the shadow sits under/"
            "behind the canopy and peeks at most 2px in front of the trunk base. "
            "Do not draw soft shadows for bushes, rocks, stump, log, fern, mushrooms or flowers — "
            "the tight contact shadow baked into the sprite is enough (a second oval reads as a halo). "
            "shadow_small is for characters only."
        ),
        "blend": "multiply",
        "godot": "CanvasItemMaterial blend_mode=multiply; no extra modulate alpha needed "
                 "(the mask's two grey values already give a 2-step falloff).",
        "forward_px": FORWARD,
        "cell": list(CELL),
        "sizes": sizes,
        "skip_draw": list(SKIP_DRAW),
        "core_rgb": list(CORE_RGB),
        "rim_rgb": list(RIM_RGB),
    }
    path.write_text(json.dumps(old, indent=1))
    return sheet


if __name__ == "__main__":
    write(HERE.parent.parent / "assets/sprites")
    print("wrote forest_shadows.png + shadow_draw")
