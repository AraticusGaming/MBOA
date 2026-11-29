"""The open 80x64 farm (docs/FARM_REBUILD.md, open-farm rulings 2026-11-28) as data
for build_farm_map.py.

PLAN below is the plan's map, copied glyph for glyph (legend in FARM_REBUILD.md
section 1). build() turns it into ground glyphs for grassland_map:
  F forest   = dirt (field, clearing, starter patch, lane, buildings, roads)
  . meadow (grass patches, the pasture, a grass ring round ponds, the blend band
    inside the forest)   ~ pond
Roads also get their own "road" layer in the baked json (packed-earth path tiles
from the forest sheet) so they read as paths on the dirt field.

What build() adds to the plan map (ART's job per the plan: "shapes the inner edge
organically, up to about 6 deep, with the grassland blend ring"):
* forest edge: 3 rows/cols minimum, plus smooth noise up to 6 deep, never over
  anything the plan places (buildings, clearing, patch, pasture, roads, lane);
* a meadow band 2 cells wide inside the forest (the forest blend needs meadow, and
  forest must stay >= 2 cells from dirt) and a 1-cell grass ring round each pond;
* no 1-cell meadow or dirt features (they draw as odd strips).

layout_json() is the gameplay data Cody's FarmLayout reads: buildings and doors,
pasture and its gate, exits, the lane, the starter patch, the home clearing, the
shop counter, the Assessment portal, roads, and the tillable mask (every dirt cell
except roads, buildings, the pasture and its fence). No zones, no Woodland pen.
All rects are TILES (x, y, w, h); 1 tile = 16 px.
"""
import math

W, H = 80, 64

PLAN = """\
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFxxFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
FFF..........................................................................FFF
FFF..................'................'...........,,,,,,,,,,,,,,,,,,,,,,,,,.'FFF
FFF.................''...............'............,,,,,,,,,,,,,,,,,,,,,,,,,'.FFF
FFF...'.......PPPPPPPP.............''''...........',',,,,,,,,,,,,,,,,,,,,,,''FFF
FFF..''.......PPPPPPPP..............'.............,'',,,,,,,,,,,,,,,,,,,,,,.'FFF
FFF...'.......PPPPPPPP............................,,,,,,,,HHHHHHHH,,,,,,,,,''FFF
FFF...........PPPPPPPP.....BBBBB..................,,,,,,,,HHHHHHHH,,,,,,,,,..FFF
FFF...........PPPPPPPP.....BBBBB...NNNNN..........,,,,,,,,HHHHHHHH,,,,,,,,,..FFF
FFF...........PPPPPPPP.....BBBBB...NNNNN..........,,$$,,,,HHHHHHHH,,,,,,,,,..FFF
FFF...........PPPggPPP.....BBBBB...NNNNN..........,,$$,,,,HHHHHHHH,SS,,,,,,..FFF
FFF..............==........BBdBB...NNdNN..........,,,,,,,,HHHddHHH,SS,,,,,,..FFF
FFF..............==..........==......==...........,,,,,,,,,,,==,,,,==,,,,,,..FFF
FFF...=========================================================================X
FFF...=========================================================================X
FFF....''.............................''..........,,,,,,,,,,,,,,,,,,,,,,,,,..FFF
FFF...''''...........................''||.........,,,,CCCCCCCCCCCC,,,,,,,,,..FFF
FFF....'...............................||.........,,,,CCCCCCCCCCCC,,,,',,,,..FFF
FFF....................................||.........,,,,CCCCCCCCCCCC,,,',',,,..FFF
FFF....................................||.........,,,,CCCCCCCCCCCC,,,,,',,,..FFF
FFF....................................||.........,,,,CCCCCCCCCCCC,,,,,,,,,..FFF
FFF....................................||.........,,,,CCCCCCCCCCCC,,,,,,,,,..FFF
FFF....................................||.........,,,,CCCCCCCCCCCC,,,,,,,,,..FFF
FFF....................................||.........,,,,CCCCCCCCCCCC,,,,,,,,,..FFF
FFF....................................||.........,,,,,,,,,,,,,,,,,,,,,,,,,..FFF
FFF....................................||....................................FFF
FFF....................................||....................................FFF
FFF....................................||....................................FFF
FFF....................................||....................................FFF
FFF....................................||....................................FFF
FFF....................................||....................................FFF
FFF....................................||....................................FFF
FFF'...................................||..................................'.FFF
FFF''..................................||..................................'.FFF
FFF'...................................||................................''..FFF
FFF.'..................................||....................................FFF
FFF'...................................||....................................FFF
FFF...................'................||....................................FFF
FFF...................''...............||.......................'............FFF
FFF............~~~~....................||......................''............FFF
FFF...........~~~~~~...................||....................................FFF
FFF..........~~~~~~~~...............'..||....................................FFF
FFF.'........~~~~~~~~................'.||....................................FFF
FFF.''........~~~~~~................'''||............~~~~....................FFF
FFF............~~~~....................||.........~~~~~~~~~~.................FFF
FFF....................................||.......~~~~~~~~~~~~~~...............FFF
FFF....................................||......~~~~~~~~~~~~~~~~..............FFF
FFF............'.......................||......~~~~~~~~~~~~~~~~..............FFF
FFF...........''.......................||......~~~~~~~~~~~~~~~~..............FFF
FFF...........'........................||......~~~~~~~~~~~~~~~~..............FFF
FFF..........''........................||.......~~~~~~~~~~~~~~...............FFF
FFF....................................||.........~~~~~~~~~~.................FFF
FFF....................................||............~~~~...................'FFF
FFF........................'...........==....................'...........'..'FFF
FFF.........................'..........==...................'''...........'''FFF
FFF.......................'''..........==A................................'..FFF
FFF........................'...........==....................................FFF
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFXXFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF""".split("\n")

# ---------------------------------------------------------------- placement table (plan)
BUILDINGS = [
    {"id": "house", "rect": [58, 9, 8, 6], "door": [61, 14, 2, 1], "spur": [61, 15, 2, 1]},
    {"id": "shipping_bin", "rect": [67, 13, 2, 2], "door": [67, 15, 2, 1], "spur": []},
    {"id": "barn", "rect": [27, 10, 5, 5], "door": [29, 14, 1, 1], "spur": [29, 15, 2, 1]},
    {"id": "nursery", "rect": [35, 11, 5, 4], "door": [37, 14, 1, 1], "spur": [37, 15, 2, 1]},
    {"id": "shop_counter", "rect": [52, 12, 2, 2], "door": [52, 14, 2, 1], "spur": [],
     "note": "placeholder until a seed source replaces it"},
]
PASTURE = {"rect": [14, 7, 8, 7], "gate": [17, 13, 2, 1], "spur": [17, 14, 2, 2], "pre_fenced": True}
HOME_CLEARING = [50, 5, 25, 23]
STARTER_PATCH = [54, 19, 12, 8]
LANE = [39, 19, 2, 37]
PORTAL = [41, 58, 1, 1]
EXITS = [
    {"id": "east", "rect": [79, 16, 1, 2], "to": "village"},
    {"id": "south", "rect": [39, 63, 2, 1], "to": "assessment"},
    {"id": "north", "rect": [39, 0, 2, 1], "to": "north_trail", "closed": True},
]
ROADS = [[6, 16, 74, 2], [39, 56, 2, 8], [39, 0, 2, 4],
         [61, 15, 2, 1], [67, 15, 2, 1], [29, 15, 2, 1], [37, 15, 2, 1], [17, 14, 2, 2]]
PONDS = [{"id": "main", "center": [55, 51], "size": [16, 9]}, {"id": "small", "center": [17, 45], "size": [7, 6]}]
DEBRIS_FREE = ["home_clearing", "starter_patch", "buildings+2", "roads", "grass_patches", "lane", "pasture"]

DIRT_GLYPHS = set(".,C|HBNS$Pgd=xXA")
ROAD_GLYPHS = set("=xXA")


def _h(x, y, s):
    v = math.sin(x * 12.9898 + y * 78.233 + s * 37.719) * 43758.5453
    return v - math.floor(v)


def _noise(t, s, scale=7.0):
    i = math.floor(t / scale)
    f = t / scale - i
    a, b = _h(i, 0, s), _h(i + 1, 0, s)
    f = f * f * (3 - 2 * f)
    return a + (b - a) * f


def _rect_cells(r):
    x0, y0, w, h = r
    return {(x, y) for y in range(y0, y0 + h) for x in range(x0, x0 + w)}


def protected():
    """cells the forest edge and meadow band may never take."""
    p = set()
    for b in BUILDINGS:
        for k in ("rect", "door", "spur"):
            if b.get(k):
                p |= _rect_cells(b[k])
    p |= _rect_cells(PASTURE["rect"]) | _rect_cells(PASTURE["spur"])
    p |= _rect_cells(HOME_CLEARING) | _rect_cells(STARTER_PATCH) | _rect_cells(LANE)
    for r in ROADS:
        p |= _rect_cells(r)
    return p


def roads():
    s = set()
    for r in ROADS:
        s |= _rect_cells(r)
    for y, row in enumerate(PLAN):
        for x, ch in enumerate(row):
            if ch in ROAD_GLYPHS:
                s.add((x, y))
    return {(x, y) for x, y in s if 0 <= x < W and 0 <= y < H}


def forest_depth(edge, t):
    """plan minimum 3, organic up to 6."""
    return 3 + round(_noise(t, {"n": 1, "e": 2, "w": 3, "s": 4}[edge]) * 2.0)


def _cleanup(g, keep):
    """no 1-cell features: a cell squeezed between two different cells on opposite
    sides takes their glyph (meadow <-> dirt only; forest, pond, protected kept)."""
    for _ in range(4):
        changed = False
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                c = g[y][x]
                if c not in ".=" or (x, y) in keep:
                    continue
                for (ax, ay), (bx, by) in (((x - 1, y), (x + 1, y)), ((x, y - 1), (x, y + 1))):
                    a, b = g[ay][ax], g[by][bx]
                    if a == b and a != c and a in ".=":
                        g[y][x] = a
                        changed = True
                        break
        if not changed:
            break


def build():
    assert len(PLAN) == H and all(len(r) == W for r in PLAN), "plan map must be 80x64"
    keep = protected()
    rd = roads()
    g = [["=" for _ in range(W)] for _ in range(H)]
    for y, row in enumerate(PLAN):
        for x, ch in enumerate(row):
            if ch == "F":
                g[y][x] = "F"
            elif ch == "~":
                g[y][x] = "~"
            elif ch == "P":
                g[y][x] = "."
    patch_keep = set(rd) | _rect_cells(STARTER_PATCH) | _rect_cells(LANE)
    for b in BUILDINGS:
        for k in ("rect", "door", "spur"):
            if b.get(k):
                patch_keep |= _rect_cells([b[k][0] - 1, b[k][1] - 1, b[k][2] + 2, b[k][3] + 2])
    # grass patches: the plan's one-cell-wide clumps are thickened to 2x2 per cell so
    # they read as patches (1-wide meadow draws as a strip and the cleanup would drop it)
    for y, row in enumerate(PLAN):
        for x, ch in enumerate(row):
            if ch == "'":
                for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                    xx, yy = x + dx, y + dy
                    if xx < W and yy < H and (xx, yy) not in patch_keep and g[yy][xx] == "=":
                        g[yy][xx] = "."
    # organic forest edge
    for y in range(H):
        for x in range(W):
            if (x, y) in keep or g[y][x] == "~":
                continue
            if (y < forest_depth("n", x) or y >= H - forest_depth("s", x)
                    or x < forest_depth("w", y) or x >= W - forest_depth("e", y)):
                g[y][x] = "F"
    # exits: no forest within 2 cells of a road (grassland rule), roads run off the map
    for (x, y) in rd:
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                xx, yy = x + dx, y + dy
                if 0 <= xx < W and 0 <= yy < H and g[yy][xx] == "F" and (xx, yy) not in rd:
                    g[yy][xx] = "."
    # meadow band inside the forest (2 cells) and a grass ring round ponds (1 cell)
    def near(x, y, glyph, r):
        return any(0 <= x + dx < W and 0 <= y + dy < H and g[y + dy][x + dx] == glyph
                   for dy in range(-r, r + 1) for dx in range(-r, r + 1))
    band = [(x, y) for y in range(H) for x in range(W)
            if g[y][x] == "=" and (x, y) not in rd and (near(x, y, "F", 2) or near(x, y, "~", 1))]
    for x, y in band:
        if (x, y) not in keep or near(x, y, "F", 1):
            g[y][x] = "."
    for (x, y) in rd:
        g[y][x] = "="
    _cleanup(g, (keep - _rect_cells(HOME_CLEARING)) | rd)
    # the road and anything protected never end up as forest or meadow next to forest
    rows = ["".join(r) for r in g]
    return rows


def ground_rows():
    return build()


def tillable(rows=None):
    """every dirt cell except roads, buildings (+doors/spurs), the pasture and fence ring."""
    rows = rows or build()
    rd = roads()
    blocked = set(rd) | _rect_cells(PASTURE["rect"]) | _rect_cells(PASTURE["spur"])
    for b in BUILDINGS:
        for k in ("rect", "door"):
            if b.get(k):
                blocked |= _rect_cells(b[k])
    blocked |= _rect_cells(PORTAL)
    out = []
    for y in range(H):
        out.append("".join("1" if rows[y][x] == "=" and (x, y) not in blocked else "0" for x in range(W)))
    return out


def pond_cells(rows=None):
    rows = rows or build()
    return [(x, y) for y in range(H) for x in range(W) if rows[y][x] == "~"]


def water_rects():
    """pond collision, px: one rect per pond row run, inset 4 px from the sand shore."""
    rows = build()
    out = []
    for y in range(H):
        x = 0
        while x < W:
            if rows[y][x] == "~":
                x0 = x
                while x < W and rows[y][x] == "~":
                    x += 1
                out.append([x0 * 16 + 4, y * 16 + 2, (x - x0) * 16 - 8, 14])
            else:
                x += 1
    return out


def layout_json():
    rows = build()
    till = tillable(rows)
    return {
        "version": 2,
        "size": [W, H],
        "buildings": BUILDINGS,
        "pasture": PASTURE,
        "home_clearing": HOME_CLEARING,
        "starter_patch": STARTER_PATCH,
        "lane": LANE,
        "portal": PORTAL,
        "exits": EXITS,
        "roads": ROADS,
        "ponds": PONDS,
        "debris_free": DEBRIS_FREE,
        "tillable": till,
        "tillable_count": sum(r.count("1") for r in till),
        "grass_patch_count": sum(1 for y, r in enumerate(PLAN) for x, c in enumerate(r) if c == "'"),
        "note": "tiles; tools/art/farm_layout.py + docs/FARM_REBUILD.md (open farm 80x64, no zones)",
    }


if __name__ == "__main__":
    for i, r in enumerate(build()):
        print(f"{i:2d} {r}")
    j = layout_json()
    print("tillable", j["tillable_count"], "grass patches (plan)", j["grass_patch_count"])
