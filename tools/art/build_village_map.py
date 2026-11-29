#!/usr/bin/env python3
"""Builds the test village (Tim, 2026-11-29: "see if it will work"):
resources/biomes/village.tres (forest-biome ground, tree ring, scattered props,
painted by BiomeMap) and assets/maps/village_objects.json (Grok village pieces from
assets/sprites/village_props.png: houses, well, barrels, crates, fences, logs,
lanterns, signpost). 48x32 tiles; the road comes in from the west edge, which
is where the farm's east exit leads.

  python3 tools/art/build_village_map.py
"""
import json
import math
import random

W, H = 48, 32
TILE = 16
SEED = 1129
OUT_LAYOUT = "resources/biomes/village.tres"
OUT_OBJECTS = "assets/maps/village_objects.json"

SQUARE = (24, 17, 8.5, 5.5)  # centre x, y, radius x, y (cells)
ENTRY_Y = 17                 # road row at the west edge
SPAWN = (40, ENTRY_Y * TILE + 8)
EXIT = (0, (ENTRY_Y - 2) * TILE, 14, 4 * TILE)  # x, y, w, h px: walk into it to go home

rng = random.Random(SEED)
g = [["g"] * W for _ in range(H)]


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        g[y][x] = c


# Shade ring under the border trees (not across the road in the west).
for y in range(H):
    for x in range(W):
        d = min(y, W - 1 - x, H - 1 - y, x + (6 if abs(y - ENTRY_Y) <= 3 else 0))
        if d < 2.2 + 1.0 * math.sin(x * 0.5 + y * 0.3):
            g[y][x] = "s"


def road(points, width):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            r = width / 2
            for yy in range(int(cy - r - 1), int(cy + r + 2)):
                for xx in range(int(cx - r - 1), int(cx + r + 2)):
                    if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                        put(xx, yy, ".")


sx, sy, rx, ry = SQUARE
for y in range(H):
    for x in range(W):
        if ((x - sx) / rx) ** 2 + ((y - sy) / ry) ** 2 <= 1.0:
            g[y][x] = "."
road([(-1, ENTRY_Y), (6, ENTRY_Y), (11, ENTRY_Y - 1), (sx - rx + 1, ENTRY_Y)], 2.8)  # from the farm
road([(sx, sy - ry), (sx, 8)], 2.2)                        # to the big house
road([(sx - 5, sy - ry + 1), (13, 10)], 2.0)                # north-west house
road([(sx + 5, sy - ry + 1), (35, 10)], 2.0)                # north-east house
road([(sx + 4, sy + ry - 1), (34, 24), (37, 25)], 2.0)      # south-east house
road([(sx - 4, sy + ry - 1), (15, 25)], 2.0)                # garden

rows = ["".join(r) for r in g]

# --- Village objects (sprite base = bottom-centre, px) -------------------------
objects = []


def obj(kind, x, y):
    objects.append({"kind": kind, "pos": [int(x), int(y)]})


obj("house_c", sx * TILE, 8 * TILE + 10)          # big gabled house, north of the square
obj("house_a", 13 * TILE, 10 * TILE + 2)         # north-west
obj("house_b", 35 * TILE + 8, 10 * TILE + 2)     # north-east
obj("house_a", 38 * TILE, 26 * TILE)             # south-east
obj("well", sx * TILE, sy * TILE + 10)           # middle of the square
for lx, ly in ((sx - 6, sy - 3), (sx + 6, sy - 3), (sx - 6, sy + 4), (sx + 6, sy + 4)):
    obj("lantern", lx * TILE + 8, ly * TILE + 8)
obj("signpost", 7 * TILE, (ENTRY_Y - 2) * TILE + 6)
# Barrels and crates by the houses.
for kind, x, y in (("barrel", 17, 9.4), ("barrel", 18, 9.6), ("crate", 17.4, 10.6),
                   ("crate", 30, 9.2), ("barrel", 31, 9.6), ("barrel", 41.5, 25.2),
                   ("crate", 42.6, 25.6), ("crate", 42.2, 24.4), ("logs", 9, 11.4),
                   ("logs", 29, 6.8), ("barrel", 30.6, 20.2), ("crate", 31.6, 20.8)):
    obj(kind, x * TILE, y * TILE)
# A fenced garden in the south-west.
FENCE_STEP = 20  # px: the fence piece is ~21 px wide, so pieces touch
gx0, gx1 = 8 * TILE, 17 * TILE
x = gx0
while x <= gx1:
    if not (13 * TILE <= x <= 15 * TILE):  # gate gap where the path comes in
        obj("fence", x, 24 * TILE + 2)
    obj("fence", x, 28 * TILE + 6)
    x += FENCE_STEP

objects.sort(key=lambda o: (o["pos"][1], o["pos"][0]))

# --- Border trees (forest biome woodland set) ---------------------------------
KINDS = ["tree_pine", "tree_pine", "tree_oak", "tree_maple", "tree_birch"]
trees = []


def near_road(px, py, m):
    for yy in range(int((py - m) // TILE), int((py + m) // TILE) + 1):
        for xx in range(int((px - m) // TILE), int((px + m) // TILE) + 1):
            if 0 <= xx < W and 0 <= yy < H and g[yy][xx] == ".":
                return True
    return False


def clear_of_objects(px, py):
    """No tree trunk inside a house's footprint/front or right on a prop."""
    for o in objects:
        ox, oy = o["pos"]
        if o["kind"].startswith("house"):
            if abs(px - ox) < 62 and oy - 70 < py < oy + 30:
                return False
        elif math.hypot(px - ox, py - oy) < 22:
            return False
    return True


def add_tree(px, py, spacing=30):
    px, py = round(px), round(py)
    if near_road(px, py, 14) or not clear_of_objects(px, py):
        return
    if any(math.hypot(px - t[1], py - t[2]) < spacing for t in trees):
        return
    trees.append((rng.choice(KINDS), px, py))


for depth, step in ((20, 30), (44, 34)):
    x = 0.0
    while x <= W * TILE:
        add_tree(x + rng.uniform(-5, 5), depth + 30 + rng.uniform(-5, 5))
        add_tree(x + rng.uniform(-5, 5), H * TILE - depth + 26 + rng.uniform(-4, 4))
        x += step
    y = 70.0
    while y <= H * TILE:
        add_tree(W * TILE - depth + 10 + rng.uniform(-5, 5), y + rng.uniform(-5, 5))
        add_tree(depth - 10 + rng.uniform(-5, 5), y + rng.uniform(-5, 5))
        y += step
for _ in range(10):  # a few shade trees inside the village
    add_tree(rng.uniform(100, W * TILE - 100), rng.uniform(120, H * TILE - 90), spacing=70)
trees.sort(key=lambda t: (t[2], t[1]))

keep = [(SPAWN[0] - 30, SPAWN[1] - 50, 90, 70)]
for o in objects:
    ox, oy = o["pos"]
    if o["kind"].startswith("house"):
        keep.append((ox - 54, oy - 80, 108, 104))
    else:
        keep.append((ox - 14, oy - 24, 28, 32))

with open(OUT_LAYOUT, "w") as f:
    f.write('''[gd_resource type="Resource" script_class="BiomeLayout" load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/world/biome_layout.gd" id="1_layout"]

[resource]
script = ExtResource("1_layout")
rows = PackedStringArray(%s)
trees = Array[Dictionary]([%s])
tree_art = "woodland"
scatter = {"bush": 6, "bush_berry": 3, "bush_flower": 5, "rock_small": 3, "mushrooms": 3, "fern": 6, "flowers_pink": 8, "flowers_blue": 6, "tall_grass": 10, "tall_grass_seed": 5}
keep_clear = Array[Rect2]([%s])
scatter_seed = 11
prop_spacing = 22.0
''' % (", ".join('"%s"' % r for r in rows),
       ", ".join('{"kind": "%s", "pos": Vector2(%d, %d)}' % t for t in trees),
       ", ".join("Rect2(%d, %d, %d, %d)" % tuple(int(v) for v in k) for k in keep)))

with open(OUT_OBJECTS, "w") as f:
    json.dump({"size": [W, H], "spawn": list(SPAWN), "exit": list(EXIT), "objects": objects}, f, indent=1)
print("wrote", OUT_LAYOUT, len(trees), "trees;", OUT_OBJECTS, len(objects), "objects")
