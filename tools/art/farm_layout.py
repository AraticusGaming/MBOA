"""The 80x48 farm (docs/FARM_REBUILD.md, Ledan's plan) as data for build_farm_map.py.

Ground glyphs (grassland_map.parse): F forest  . meadow  = dirt (roads + start field)
T tall grass  ~ pond. Everything else here (buildings, fences, gates, zones, tillable
rects, the plan's fixed farm trees) is written to the baked json under "layout" so the
farm scene / Cody's FarmLayout + FarmZone resources can hook into the same numbers.

All rects are TILES (x, y, w, h); 1 tile = 16 px.

Deviations from the plan's ASCII (kept small, see docs/art/GRASSLAND_BIOME.md):
* roads are 2 cells wide (user rule) instead of the plan's 1-wide row 30 / 7-wide strip;
* the north gates into Zone A sit at x 12-13 (plan x 6-9 is directly above the house) and
  x 32-33 (plan 32-35), so the yard road clears the Woodland pen fence;
* the start field is 12x8 at (20, 34) (plan (20, 31)), one road + one gap row lower so the
  2-wide yard road fits between the buildings' doors and the field fence;
* pasture is (35, 41, 5, 6) (plan y 40) so the east gate road at rows 39-40 fits between
  the Woodland pen and the pasture.
"""
import math

W, H = 80, 48

# ---------------------------------------------------------------- zones (plan section 1)
ZONES = [
    {"id": "start", "name": "Start Yard", "rect": [0, 24, 40, 24], "unlock": "open",
     "locked_look": "", "gates": [], "tillable": [[20, 34, 12, 8]], "overgrowth": 0.0},
    {"id": "north_field", "name": "North Field", "rect": [0, 0, 40, 24], "unlock": "clear",
     "locked_look": "overgrowth", "gates": [[12, 24, 2, 1], [32, 24, 2, 1]],
     "tillable": [[15, 16, 12, 6], [17, 4, 14, 6]], "orchard": [[4, 5, 8, 7]], "overgrowth": 0.5},
    {"id": "east_meadow", "name": "East Meadow", "rect": [40, 24, 40, 24], "unlock": "buy",
     "locked_look": "fence", "gates": [[40, 39, 1, 2]],
     "tillable": [[45, 28, 12, 7]], "pasture": [[61, 28, 13, 8]], "overgrowth": 0.3},
    {"id": "prize_land", "name": "Prize Land", "rect": [40, 0, 40, 24], "unlock": "tournament",
     "locked_look": "gate", "gates": [[40, 15, 1, 2], [60, 24, 2, 1]],
     "tillable": [[44, 4, 11, 7]], "pasture": [[66, 3, 9, 8]], "overgrowth": 0.6},
]

# ---------------------------------------------------------------- start yard buildings
# rect = footprint in tiles; door = door cell(s) (south side); kind = scene node to use.
BUILDINGS = [
    {"id": "house", "rect": [3, 25, 8, 6], "door": [6, 30, 2, 1], "node": "House (FarmFootprint, new)"},
    {"id": "barn", "rect": [15, 25, 5, 5], "door": [17, 29, 1, 1], "node": "Barn (MonsterPen BARN)"},
    {"id": "nursery", "rect": [21, 25, 5, 4], "door": [23, 28, 1, 1], "node": "Nursery"},
    {"id": "woodland_pen", "rect": [34, 32, 6, 7], "door": [36, 38, 2, 1], "node": "Habitat (MonsterPen STARTING_HABITAT)"},
    {"id": "pasture", "rect": [35, 41, 5, 6], "door": [35, 43, 1, 2], "node": "Pasture (MonsterPen PASTURE)"},
    {"id": "shipping_bin", "rect": [17, 41, 2, 2], "door": [17, 41, 2, 2], "node": "ShippingBin (FarmFootprint, new)"},
    {"id": "exit", "rect": [15, 47, 2, 1], "door": [15, 47, 2, 1], "node": "south exit (road off the map)"},
]
FIELD = [20, 34, 12, 8]
FIELD_FENCE = [19, 33, 14, 10]
FIELD_GAPS = [[19, 37], [19, 38], [25, 33], [26, 33]]

# The plan's six "T" farm trees (grown oak / pine / birch / maple): (kind, foot px x, y).
FIXED_TREES = [
    ("tree_oak", 284, 586), ("tree_birch", 286, 642),      # west of the field (Waxweed)
    ("tree_maple", 456, 448), ("tree_pine", 500, 436),     # near the nursery
    ("tree_pine", 70, 694), ("tree_oak", 110, 716),        # southwest meadow
]

# Roads: filled tile rects, all 2 wide.
ROADS = [
    [6, 31, 28, 2],    # yard road, house door -> north gate 2
    [6, 30, 2, 1],     # house door step (inside the footprint's door row)
    [17, 29, 2, 2],    # barn door spur (row 29 sits under the barn's door)
    [23, 29, 2, 2],    # nursery door spur
    [12, 24, 2, 7],    # north gate 1 -> yard road
    [32, 24, 2, 7],    # north gate 2 -> yard road
    [15, 33, 2, 15],   # main road south to the exit (off the map edge)
    [17, 43, 18, 2],   # south road -> east (row 47 keeps its tree line)
    [33, 39, 2, 6],    # up to the east gate row
    [35, 39, 38, 2],   # east gate (40, 39-40) and on through Zone B
    # Zone A: loop from both north gates
    [12, 12, 2, 12], [32, 12, 2, 12], [12, 12, 22, 2],
    # Zone D: west gate road and south gate road
    [41, 15, 30, 2], [60, 17, 2, 7],
]
# Ponds: the hand-shaped grassland pond stamps (prefabs), (name, x, y) in tiles.
POND_STAMPS = [("pond_long", 5, 34), ("pond_bean", 58, 5)]
_STAMP_SIZE = {"pond_long": (6, 4), "pond_bean": (5, 4), "pond_round": (4, 3)}

# Tall grass: the hand-shaped tall_patch stamps plus 2-row rects (both score 0 square corners
# and 0 staircases in grassland_map.check). Patches never touch (>= 1 meadow cell apart),
# because merged patches grow concave bumps. Locked zones get clusters (overgrown look).
TALL_STAMPS = [
    ("tall_patch_l", 16, 16), ("tall_patch_l", 22, 18), ("tall_patch_s", 17, 20),   # Zone A field 1
    ("tall_patch_l", 18, 5), ("tall_patch_l", 25, 6), ("tall_patch_s", 21, 9),      # Zone A field 2
    ("tall_patch_l", 5, 6), ("tall_patch_s", 7, 10),                                # Zone A orchard
    ("tall_patch_l", 46, 29), ("tall_patch_l", 52, 30), ("tall_patch_s", 48, 33),   # Zone B field
    ("tall_patch_l", 62, 29), ("tall_patch_l", 68, 29), ("tall_patch_s", 65, 33),   # Zone B pasture
    ("tall_patch_l", 45, 5), ("tall_patch_s", 51, 6),                               # Zone D field
    ("tall_patch_l", 67, 5), ("tall_patch_s", 70, 9),                               # Zone D pasture
]
TALL = [
    [(9, 40, 4, 2)],                                                  # start yard, by the pond
    [(4, 17, 4, 2)], [(27, 17, 4, 2)], [(8, 20, 3, 2)], [(36, 20, 3, 2)],   # Zone A debris
    [(52, 42, 8, 2)],                                                 # Zone B south
    [(46, 9, 5, 2)], [(46, 19, 6, 2)], [(66, 19, 8, 2)],              # Zone D
]


def _h(x, y, s):
    v = math.sin(x * 12.9898 + y * 78.233 + s * 37.719) * 43758.5453
    return v - math.floor(v)


def _noise(t, s, scale=6.0):
    """smooth 1d value noise in [0, 1]."""
    i = math.floor(t / scale)
    f = t / scale - i
    a, b = _h(i, 0, s), _h(i + 1, 0, s)
    f = f * f * (3 - 2 * f)
    return a + (b - a) * f


def forest_depth(edge, t):
    """forest thickness (cells) for edge n/s/w/e at position t along it."""
    if edge == "n":
        return 2 + round(_noise(t, 1) * 2.4)
    if edge == "e":
        return 2 + round(_noise(t, 2) * 2.2)
    if edge == "w":
        # start yard: a thin line (house at x 3); Zone A: deeper
        return 1 if t >= 24 else 2 + round(_noise(t, 3) * 2.0)
    # south: one row in the yard, deeper under Zone B
    return 1 if t < 40 else 1 + round(_noise(t, 4) * 2.0)


def _cleanup(g):
    """no 1-cell meadow pockets in the forest and no 1-cell forest spurs (smooth ring)."""
    for _ in range(3):
        for y in range(H):
            for x in range(W):
                n4 = [g[y + dy][x + dx] == "F" if 0 <= x + dx < W and 0 <= y + dy < H else True
                      for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                if g[y][x] != "F" and sum(n4) >= 3:
                    g[y][x] = "F"
                elif g[y][x] == "F" and sum(n4) <= 1:
                    g[y][x] = "."


def build():
    g = [["." for _ in range(W)] for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if (y < forest_depth("n", x) or x >= W - forest_depth("e", y) or x < forest_depth("w", y)
                    or y >= H - forest_depth("s", x)):
                g[y][x] = "F"
    roads = set()
    for x0, y0, w, h in ROADS:
        for y in range(y0, min(H, y0 + h)):
            for x in range(x0, min(W, x0 + w)):
                roads.add((x, y))
    fx, fy, fw, fh = FIELD
    for y in range(fy, fy + fh):
        for x in range(fx, fx + fw):
            roads.add((x, y))
    # forest keeps >= 2 cells from any road (grassland rule), exit road runs off the map
    _cleanup(g)
    for (x, y) in roads:
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                xx, yy = x + dx, y + dy
                if 0 <= xx < W and 0 <= yy < H and g[yy][xx] == "F":
                    g[yy][xx] = "."
    for (x, y) in roads:
        g[y][x] = "="
    for patch in TALL:
        for x0, y0, w, h in patch:
            for y in range(y0, y0 + h):
                for x in range(x0, x0 + w):
                    near = any((x + dx, y + dy) in roads for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                    ring = any(g[y + dy][x + dx] == "F" for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                    assert not near and not ring and g[y][x] in ".T", f"tall patch at {x},{y} too close to road/forest"
                    g[y][x] = "T"
    return ["".join(r) for r in g]


def water_rects():
    """pond water collision: one px rect inside each stamp, inset from the sand shore."""
    out = []
    for name, x, y in POND_STAMPS:
        w, h = _STAMP_SIZE[name]
        out.append([x * 16 + 14, y * 16 + 10, w * 16 - 28, h * 16 - 22])
    return out


def layout_json():
    return {
        "zones": ZONES, "buildings": BUILDINGS, "field": FIELD, "field_fence": FIELD_FENCE,
        "field_gaps": FIELD_GAPS, "roads": ROADS,
        "fixed_trees": [list(t) for t in FIXED_TREES],
        "note": "tiles; see tools/art/farm_layout.py + docs/art/GRASSLAND_BIOME.md (farm 80x48)",
    }


if __name__ == "__main__":
    for i, r in enumerate(build()):
        print(f"{i:2d} {r}")
