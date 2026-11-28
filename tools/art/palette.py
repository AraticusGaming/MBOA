"""MBOA master palette (32 base colors + 6 ember + 4 woodland + 10 tree + 5 cinderkin fur/vein + 8 forest lush + 3 fall grass, 68 total). All game art must use ONLY these colors
(plus fully transparent pixels). Warm, slightly desaturated, cozy 16-bit look.

Run directly to regenerate tools/art/palette.png (8-column grid of 16x16 swatches,
index order left-to-right, top-to-bottom)."""
from pathlib import Path

PALETTE = [
    # idx  name             hex
    ("outline",      "#2b1d24"),  # 0  dark plum-brown, default outline (never pure black)
    ("brown_dark",   "#4a2f2a"),  # 1
    ("brown",        "#6e4433"),  # 2
    ("brown_mid",    "#8f5f3f"),  # 3
    ("brown_light",  "#b07d4f"),  # 4
    ("tan",          "#d4a46a"),  # 5
    ("sand",         "#e8c88e"),  # 6
    ("cream",        "#f6e7c1"),  # 7
    ("green_dark",   "#24452f"),  # 8
    ("green_forest", "#36643a"),  # 9
    ("green",        "#4f8a3c"),  # 10
    ("green_grass",  "#6fa640"),  # 11
    ("green_light",  "#9cc44f"),  # 12
    ("green_pale",   "#c9de78"),  # 13
    ("soil_dark",    "#3d2622"),  # 14
    ("soil_wet",     "#5a3a30"),  # 15
    ("stone_dark",   "#4d4a55"),  # 16
    ("stone",        "#7a7472"),  # 17
    ("stone_light",  "#a8a094"),  # 18
    ("stone_pale",   "#cfc6b4"),  # 19
    ("red_dark",     "#7a2e2e"),  # 20
    ("red",          "#b8443a"),  # 21
    ("orange",       "#e07a3c"),  # 22
    ("yellow",       "#f2c14e"),  # 23
    ("yellow_pale",  "#f9e79f"),  # 24
    ("skin_shadow",  "#c27c5a"),  # 25
    ("skin",         "#eab08a"),  # 26
    ("blue_dark",    "#2f3e66"),  # 27
    ("blue",         "#4a6aa5"),  # 28
    ("blue_light",   "#7fa8d4"),  # 29
    ("pink",         "#d97c8e"),  # 30
    ("white_warm",   "#fffaf0"),  # 31
    # --- ember extension (Cinderkin, appended; indices 0-31 never change) ---
    ("ember_deep",   "#c23b22"),  # 32 deep red-orange, flame edges
    ("ember_orange", "#f26b2a"),  # 33 hot orange, flame body
    ("ember_amber",  "#ffa23a"),  # 34 amber, flame mid / eyes
    ("ember_yellow", "#ffd25a"),  # 35 bright yellow, flame core
    ("ember_cream",  "#fff2c2"),  # 36 pale yellow-cream, hottest highlight
    ("ember_glow",   "#e8894e"),  # 37 soft glow orange, ear interiors / membranes
    # --- woodland extension (slice 3 Woodland room, appended; indices 0-37 never change) ---
    ("loam",         "#5b4a31"),  # 38 olive-brown forest floor
    ("loam_dark",    "#3f3427"),  # 39 forest floor shade, shadows under the canopy
    ("moss",         "#85963d"),  # 40 muted olive moss
    ("canopy_deep",  "#1a3126"),  # 41 deepest canopy shadow (gaps in the tree wall)
    # --- woodland trees extension (seasonal tree sheets, appended; indices 0-41 never change) ---
    ("rust",         "#a4532e"),  # 42 fall oak leaves (orange-brown mid tone)
    ("gold_dark",    "#b07f24"),  # 43 fall birch leaves (golden shade)
    ("pine",         "#2c5847"),  # 44 pine needles, blue-green mid tone
    ("pine_light",   "#4a805c"),  # 45 pine needles, lit tone
    ("snow",         "#eef3f4"),  # 46 snow, cool white
    ("snow_shade",   "#b3c5d6"),  # 47 snow shadow, pale blue
    # --- woodland trees detail extension (rework, appended; indices 0-47 never change) ---
    ("bark_grey",       "#5f544d"),  # 48 maple bark, grey-brown mid
    ("bark_grey_light", "#8a7d6f"),  # 49 maple bark, lit side
    ("gold",            "#d9a23a"),  # 50 fall gold between gold_dark and yellow
    ("crimson",         "#9e2b2e"),  # 51 fall maple deep red
    # --- cinderkin reference portrait extension (appended; indices 0-51 never change) ---
    ("fur_grey_dark",   "#5e5855"),  # 52 Cinderkin fur shadow
    ("fur_grey",        "#8c8480"),  # 53 Cinderkin fur mid
    ("fur_grey_light",  "#b8afa6"),  # 54 Cinderkin fur lit
    ("fur_cream_shade", "#d9c7a3"),  # 55 ruff / muzzle shadow
    ("ember_vein",      "#d4551f"),  # 56 ear/wing vein, between ember_deep and ember_orange
    # --- forest biome v2 "lush" extension (appended; indices 0-56 never change) ---
    ("lush_shadow",     "#1d4634"),  # 57 deep teal-green: canopy undersides, foliage outline, shade
    ("lush_dark",       "#2c6238"),  # 58 foliage / grass shadow
    ("lush_mid",        "#44873b"),  # 59 foliage / grass body
    ("lush_light",      "#6aa843"),  # 60 sunlit grass and leaves
    ("lush_hi",         "#a5cb5a"),  # 61 brightest leaf tips (top-left light)
    ("earth_dark",      "#83482f"),  # 62 path shadow under the grass lip, pebbles
    ("earth",           "#ae6a3d"),  # 63 warm path dirt body
    ("earth_light",     "#cd8f54"),  # 64 path dirt highlights
    # --- seasons extension (fall grass; appended; indices 0-64 never change) ---
    ("grass_fall_dark", "#5c5a22"),  # 65 fall grass shadow / roots
    ("grass_fall",      "#94893a"),  # 66 fall grass body (olive)
    ("grass_fall_light","#c4ad48"),  # 67 fall grass blades / tips (straw gold)
    # --- grassland biome extension (meadow + pond; appended; indices 0-67 never change) ---
    ("meadow_dark",     "#3d7a33"),  # 68 meadow grass shadow / roots (between lush_dark and lush_mid)
    ("meadow_mid",      "#5c9c3d"),  # 69 meadow grass body, sunnier than lush_mid
    ("meadow_light",    "#86bd4b"),  # 70 sunlit meadow blades
    ("meadow_hi",       "#bcd968"),  # 71 brightest meadow tips
    ("water_deep",      "#2f5d82"),  # 72 pond depth
    ("water",           "#4384a6"),  # 73 pond body
    ("water_light",     "#78b8cf"),  # 74 shallow rim / glints
]

def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

RGB = [_rgb(h) for _, h in PALETTE]
RGBA = [c + (255,) for c in RGB]
IDX = {name: i for i, (name, _) in enumerate(PALETTE)}
TRANSPARENT = (0, 0, 0, 0)

def c(name_or_idx):
    """RGBA tuple for a palette name or index."""
    i = IDX[name_or_idx] if isinstance(name_or_idx, str) else name_or_idx
    return RGBA[i]

def write_swatch(path, cell=16, cols=8):
    from PIL import Image
    rows = (len(RGB) + cols - 1) // cols
    img = Image.new("RGBA", (cols * cell, rows * cell), TRANSPARENT)
    px = img.load()
    for i, col in enumerate(RGBA):
        x0, y0 = (i % cols) * cell, (i // cols) * cell
        for y in range(cell):
            for x in range(cell):
                px[x0 + x, y0 + y] = col
    img.save(path)

if __name__ == "__main__":
    out = Path(__file__).with_name("palette.png")
    write_swatch(out)
    print("wrote", out)
