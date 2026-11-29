#!/usr/bin/env python3
"""Builds resources/biomes/woodland_training.tres: the Woodland training ground
(the Assessment area behind the farm portal), a 64x40 forest clearing painted
by BiomeMap with ART's forest biome sheets.

  python3 tools/art/build_woodland_training.py

Layout: a shaded tree ring round the edge, a winding packed-earth path from
the exit stone (bottom left) through a central clearing to the far side, a
couple of side spurs, shaded groves inside. Trees are placed by hand-ish
rules (ring + groves) with a fixed seed, so the map is the same every build.
Edit the constants below and re-run.
"""
import math
import random

W, H = 64, 40
TILE = 16
SEED = 2026
OUT = "resources/biomes/woodland_training.tres"

# Exit stone / spawn (px). Keep in sync with assessment_room.tscn.
EXIT_PX = (88, 584)
SPAWN_PX = (136, 568)
CLEARING = (32, 20, 7)  # centre cell x, y, radius in cells

rng = random.Random(SEED)
grid = [["g"] * W for _ in range(H)]


def put(x, y, ch):
    if 0 <= x < W and 0 <= y < H:
        grid[y][x] = ch


# Shaded ring (dark forest floor under the border trees), wobbly inner edge.
for y in range(H):
    for x in range(W):
        d = min(x, y, W - 1 - x, H - 1 - y)
        wob = 2.5 + 1.2 * math.sin(x * 0.45 + y * 0.2) + 0.8 * math.cos(y * 0.6 - x * 0.15)
        if d < wob:
            grid[y][x] = "s"


def path(points, width):
    """Packed-earth path along a polyline of cell points."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            cx = x0 + (x1 - x0) * t
            cy = y0 + (y1 - y0) * t
            r = width / 2.0
            for yy in range(int(cy - r - 1), int(cy + r + 2)):
                for xx in range(int(cx - r - 1), int(cx + r + 2)):
                    if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                        put(xx, yy, ".")


ex, ey = EXIT_PX[0] // TILE, EXIT_PX[1] // TILE
cx, cy, cr = CLEARING
# Main path: exit -> clearing -> north-east edge.
path([(ex, ey + 1), (ex + 3, ey - 2), (10, 31), (16, 27), (22, 25), (cx - 4, cy + 2)], 2.6)
path([(cx + 4, cy - 2), (40, 15), (46, 13), (52, 10), (58, 8), (62, 6)], 2.4)
# Side spurs.
path([(cx, cy + 3), (34, 26), (38, 30), (44, 33), (50, 34)], 2.0)
path([(cx - 3, cy - 3), (26, 13), (21, 9), (14, 7)], 2.0)
# Central clearing: a ring of packed earth round grass, so it reads as a glade.
for y in range(H):
    for x in range(W):
        d = math.hypot(x - cx, (y - cy) * 1.25)
        if cr - 1.6 <= d <= cr:
            put(x, y, ".")
        elif d < cr - 1.6 and grid[y][x] == ".":
            grid[y][x] = "g"

# Shaded groves inside (trees go in them).
groves = [(14, 14, 4), (48, 26, 5), (24, 32, 3), (54, 18, 3), (40, 8, 3)]
for gx, gy, gr in groves:
    for y in range(gy - gr - 1, gy + gr + 2):
        for x in range(gx - gr - 1, gx + gr + 2):
            if 0 <= x < W and 0 <= y < H and math.hypot(x - gx, y - gy) <= gr + rng.random() * 0.8 \
                    and grid[y][x] == "g":
                grid[y][x] = "s"

rows = ["".join(r) for r in grid]

# --- Trees -------------------------------------------------------------------
KINDS = ["tree_pine", "tree_pine", "tree_oak", "tree_maple", "tree_birch"]
trees = []


def near_path(px, py, margin):
    for yy in range(int((py - margin) // TILE), int((py + margin) // TILE) + 1):
        for xx in range(int((px - margin) // TILE), int((px + margin) // TILE) + 1):
            if 0 <= xx < W and 0 <= yy < H and grid[yy][xx] == ".":
                return True
    return False


def free(px, py, spacing):
    return all(math.hypot(px - t[1], py - t[2]) >= spacing for t in trees)


keep = [(EXIT_PX[0] - 70, EXIT_PX[1] - 90, 190, 150), (cx * TILE - cr * TILE, cy * TILE - cr * TILE,
        2 * cr * TILE, 2 * cr * TILE)]


def in_keep(px, py):
    return any(x <= px <= x + w and y <= py <= y + h for x, y, w, h in keep)


def add_tree(px, py, spacing=30, path_margin=14):
    px, py = round(px), round(py)
    if px < 4 or px > W * TILE - 4 or py < 30 or py > H * TILE + 30:
        return
    if near_path(px, py, path_margin) or in_keep(px, py) or not free(px, py, spacing):
        return
    trees.append((rng.choice(KINDS), px, py))


# Border ring: two staggered rows on every side.
for depth, step in ((22, 30), (46, 34)):
    x = 0.0
    while x < W * TILE:
        add_tree(x + rng.uniform(-6, 6), depth + 30 + rng.uniform(-6, 6))         # top
        add_tree(x + rng.uniform(-6, 6), H * TILE - depth + 26 + rng.uniform(-4, 4))  # bottom
        x += step
    y = 70.0
    while y < H * TILE:
        add_tree(depth - 10 + rng.uniform(-6, 6), y + rng.uniform(-6, 6))        # left
        add_tree(W * TILE - depth + 10 + rng.uniform(-6, 6), y + rng.uniform(-6, 6))  # right
        y += step
# Groves.
for gx, gy, gr in groves:
    for _ in range(gr * 3):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0, gr) * TILE
        add_tree(gx * TILE + math.cos(a) * r, gy * TILE + math.sin(a) * r + 12, spacing=34)
# A few lone trees in the open.
for _ in range(14):
    add_tree(rng.uniform(120, W * TILE - 120), rng.uniform(140, H * TILE - 80), spacing=60, path_margin=20)

trees.sort(key=lambda t: (t[2], t[1]))


def v2(p):
    return "Vector2(%d, %d)" % p


tree_txt = ", ".join('{"kind": "%s", "pos": %s}' % (k, v2((x, y))) for k, x, y in trees)
rows_txt = ", ".join('"%s"' % r for r in rows)
keep_txt = ", ".join("Rect2(%d, %d, %d, %d)" % k for k in keep + [(0, 0, W * TILE, 40)])

with open(OUT, "w") as f:
    f.write('''[gd_resource type="Resource" script_class="BiomeLayout" load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/world/biome_layout.gd" id="1_layout"]

[resource]
script = ExtResource("1_layout")
rows = PackedStringArray(%s)
trees = Array[Dictionary]([%s])
tree_art = "woodland"
scatter = {"bush": 10, "bush_berry": 6, "bush_flower": 6, "rock_large": 3, "rock_small": 6, "stump": 3, "log": 3, "mushrooms": 8, "fern": 12, "flowers_pink": 8, "flowers_blue": 6, "tall_grass": 16, "tall_grass_seed": 8}
keep_clear = Array[Rect2]([%s])
scatter_seed = 7
prop_spacing = 22.0
''' % (rows_txt, tree_txt, keep_txt))
print("wrote", OUT, "-", len(trees), "trees")
