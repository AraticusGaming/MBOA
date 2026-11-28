# Farm rebuild

Plan for a redesigned, bigger farm on the grassland biome look, modelled on
Stardew Valley's Standard Farm: **one fully open farm, covered in debris the
player clears with tools, with player-placed fences.** There are no locked
zones and no unlock system. This document is the brief for ART
(`art/farm-rebuild`) and Cody (`feature/farm-rebuild`). Numbers that are still
open live in config `.tres` files, never in scripts.

## Rulings that shape this plan

Earlier rulings (2026-11-28, still standing): redesign both layout and
graphics; grassland biome look with a pond; bigger farm; house is exterior only
(sleep at the door); habitats are on hold; shipping bin only, no farm shop;
earlier oak / pine / birch / maple trees on the farm.

**Open-farm rulings (2026-11-28, these replace the old zone plan):**

1. **No locked zones.** The whole farm is open from day one. Zone A / B / D,
   `FarmZone` resources, `unlock_tournament_id`, gold purchase and the
   `unlocked_zones` save key are dropped.
2. **Debris instead of locks.** The farm is covered in debris (rocks, stumps,
   logs, weeds, bushes, plus choppable trees) that the player clears with tools.
3. **Placeable fences.** A fence is an item the player places. **Only the
   pasture comes pre-fenced.** The crop field is not pre-fenced.
4. **Buildings.** House = log cabin (exterior only, sleep at the door). Barn =
   rough-cut timber. The nursery follows suit. Everything matches the new
   16-bit grassland look and the earlier trees.
5. **Layout follows Stardew's Standard Farm** (section 1).
6. **No Woodland pen on the farm for now.** That north-west corner is open
   field. The existing pen scene and code stay in the repo; Cody removes or
   hides the node from `farm.tscn`.
7. **All dirt is plantable.** The field is mostly baked dirt, with only a few
   scattered decorative grass patches (not tillable; hoeing grass into dirt is
   not required). A heavy mixture of clearable plants and shrubs sits on the
   dirt.

The current `main` farm (`scenes/farm/farm.tscn`) is one 40x23-tile screen on
the Milestone 1 `farm_tiles.png` atlas, with a 12x8 `FarmGrid` at (224, 144),
no house (only an outdoor bed), no `Camera2D`, and fences that do not block
movement.

## 1. Size and layout

### Reference: Stardew Valley's Standard Farm

Research (Stardew Valley Wiki "Farm Maps", the Standard Farm page, and the
`Maps/Farm` data): the Standard Farm is **80x65 tiles** (16 px tiles, origin top
left). Key features:

| Feature | Stardew Standard Farm |
|---------|-----------------------|
| Farmhouse | North-east, door at about (64, 15) |
| Shipping bin | Directly right of the house |
| Abandoned greenhouse | West of the house (door about (28, 16)) |
| Cave | Near the north edge (about (34, 5)); Grandpa's shrine in the north-west corner |
| Field | One big open field. 3,427 tillable tiles; largest contiguous rectangle 63x31 |
| Pond | A single pond in the south |
| Exits | East to the Bus Stop (x 80, y 15-18), south to Cindersap Forest (x 40, y 65), north to the Backwoods (x 40, y -1) |
| Debris | Trees, weeds, grass, twigs and rocks scattered over the field; they respawn. Large stumps, logs and boulders need upgraded tools and never respawn. The area around the house starts mostly clear |
| Fences | None on the map. Player-made, placed one tile at a time |

### Our adaptation: 80x64 tiles (1280x1024 px)

**Map size changes from 80x48 to 80x64.** Reasons:

- Stardew's feel comes from the house-strip at the top, one very big field in
  the middle, and ponds at the bottom. At 48 rows the field is only about 30
  rows once the forest ring and house strip are taken out; at 64 rows it is
  about 40.
- 80x64 gives about **3,580 tillable dirt cells** (3,050 open field, 74 lane,
  361 home clearing, 96 starter patch), close to Stardew's 3,427, plus about
  87 decorative grass-patch cells that are not tillable. The former Woodland
  pen corner is now field. At 80x48 there would be only about 2,500.
- Width stays 80 (two viewports at 640 px). The map is generated from data
  (`tools/art/farm_layout.py`), so the change is a re-bake, not a redraw.
- Walking: crossing at the placeholder 80 px/s is about 16 s east-west and
  about 13 s north-south, still cozy.

Everything below is data. ART's `farm_layout.py` and Cody's layout resource
must read the same numbers.

**Legend** (one character = one tile, `x 0-79`, `y 0-63`):

| Glyph | Meaning |
|-------|---------|
| `F` | forest border (minimum 3 tiles thick; ART shapes the inner edge organically, up to about 6 deep, with the grassland blend ring) |
| `.` | open dirt field: **debris-covered, tillable** (all dirt is plantable) |
| `,` | home clearing: dirt, **debris-free**, tillable (around the house) |
| `'` | decorative grass patch: baked meadow, **not tillable** (the player does not hoe these into dirt) |
| `=` | packed-earth road (2 wide), not tillable |
| `~` | pond (sand shore plus water), water blocks movement and refills the watering can |
| `C` | starter patch: 12x8 cleared dirt, tillable, **not fenced, not pre-tilled** |
| `H` | house (8x6, log cabin, door `d` on the south) |
| `B` | barn (5x5, rough-cut timber, door `d` on the south) |
| `N` | nursery (5x4, door `d` on the south) |
| `S` | shipping bin (2x2) |
| `$` | temporary shop counter (placeholder, see Shop below) |
| `P` | pasture, **pre-fenced** (fence ring on its edge cells, gate `g` on the bottom edge) |
| `g` | gate cell |
| `d` | door cell |
| `\|` | debris-free walking lane (not drawn as a road; see Debris) |
| `X` | exit to the village / world map (east) and the Assessment portal / south trail (south) |
| `x` | north trail stub (future area; for now a dead-end clearing with a closed, signposted gate) |
| `A` | Assessment portal / signpost (temporary, beside the south exit) |

```
    0         1         2         3         4         5         6         7         
    01234567890123456789012345678901234567890123456789012345678901234567890123456789
 0  FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFxxFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
 1  FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
 2  FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
 3  FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
 4  FFF..........................................................................FFF
 5  FFF..................'................'...........,,,,,,,,,,,,,,,,,,,,,,,,,.'FFF
 6  FFF.................''...............'............,,,,,,,,,,,,,,,,,,,,,,,,,'.FFF
 7  FFF...'.......PPPPPPPP.............''''...........',',,,,,,,,,,,,,,,,,,,,,,''FFF
 8  FFF..''.......PPPPPPPP..............'.............,'',,,,,,,,,,,,,,,,,,,,,,.'FFF
 9  FFF...'.......PPPPPPPP............................,,,,,,,,HHHHHHHH,,,,,,,,,''FFF
10  FFF...........PPPPPPPP.....BBBBB..................,,,,,,,,HHHHHHHH,,,,,,,,,..FFF
11  FFF...........PPPPPPPP.....BBBBB...NNNNN..........,,,,,,,,HHHHHHHH,,,,,,,,,..FFF
12  FFF...........PPPPPPPP.....BBBBB...NNNNN..........,,$$,,,,HHHHHHHH,,,,,,,,,..FFF
13  FFF...........PPPggPPP.....BBBBB...NNNNN..........,,$$,,,,HHHHHHHH,SS,,,,,,..FFF
14  FFF..............==........BBdBB...NNdNN..........,,,,,,,,HHHddHHH,SS,,,,,,..FFF
15  FFF..............==..........==......==...........,,,,,,,,,,,==,,,,==,,,,,,..FFF
16  FFF...=========================================================================X
17  FFF...=========================================================================X
18  FFF....''.............................''..........,,,,,,,,,,,,,,,,,,,,,,,,,..FFF
19  FFF...''''...........................''||.........,,,,CCCCCCCCCCCC,,,,,,,,,..FFF
20  FFF....'...............................||.........,,,,CCCCCCCCCCCC,,,,',,,,..FFF
21  FFF....................................||.........,,,,CCCCCCCCCCCC,,,',',,,..FFF
22  FFF....................................||.........,,,,CCCCCCCCCCCC,,,,,',,,..FFF
23  FFF....................................||.........,,,,CCCCCCCCCCCC,,,,,,,,,..FFF
24  FFF....................................||.........,,,,CCCCCCCCCCCC,,,,,,,,,..FFF
25  FFF....................................||.........,,,,CCCCCCCCCCCC,,,,,,,,,..FFF
26  FFF....................................||.........,,,,CCCCCCCCCCCC,,,,,,,,,..FFF
27  FFF....................................||.........,,,,,,,,,,,,,,,,,,,,,,,,,..FFF
28  FFF....................................||....................................FFF
29  FFF....................................||....................................FFF
30  FFF....................................||....................................FFF
31  FFF....................................||....................................FFF
32  FFF....................................||....................................FFF
33  FFF....................................||....................................FFF
34  FFF....................................||....................................FFF
35  FFF'...................................||..................................'.FFF
36  FFF''..................................||..................................'.FFF
37  FFF'...................................||................................''..FFF
38  FFF.'..................................||....................................FFF
39  FFF'...................................||....................................FFF
40  FFF...................'................||....................................FFF
41  FFF...................''...............||.......................'............FFF
42  FFF............~~~~....................||......................''............FFF
43  FFF...........~~~~~~...................||....................................FFF
44  FFF..........~~~~~~~~...............'..||....................................FFF
45  FFF.'........~~~~~~~~................'.||....................................FFF
46  FFF.''........~~~~~~................'''||............~~~~....................FFF
47  FFF............~~~~....................||.........~~~~~~~~~~.................FFF
48  FFF....................................||.......~~~~~~~~~~~~~~...............FFF
49  FFF....................................||......~~~~~~~~~~~~~~~~..............FFF
50  FFF............'.......................||......~~~~~~~~~~~~~~~~..............FFF
51  FFF...........''.......................||......~~~~~~~~~~~~~~~~..............FFF
52  FFF...........'........................||......~~~~~~~~~~~~~~~~..............FFF
53  FFF..........''........................||.......~~~~~~~~~~~~~~...............FFF
54  FFF....................................||.........~~~~~~~~~~.................FFF
55  FFF....................................||............~~~~...................'FFF
56  FFF........................'...........==....................'...........'..'FFF
57  FFF.........................'..........==...................'''...........'''FFF
58  FFF.......................'''..........==A................................'..FFF
59  FFF........................'...........==....................................FFF
60  FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
61  FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
62  FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF==FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
63  FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFXXFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
```

### Placement table (tiles: x, y, w, h)

| Element | Rect | Door / gate | Notes |
|---------|------|-------------|-------|
| Forest border | rows 0-3, rows 60-63, cols 0-2, cols 77-79 | exits cut through | Trees from the earlier species sheets only |
| House | (58, 9, 8, 6) | door (61-62, 14), spur (61-62, 15) | Door cells are the sleep trigger |
| Shipping bin | (67, 13, 2, 2) | interact on the south, (67-68, 15) | Right of the house, as in Stardew |
| Home clearing | (50, 5, 25, 23) | n/a | Dirt, no debris; a couple of decorative grass patches; trees only on its outer edge for framing |
| Starter patch | (54, 19, 12, 8) | n/a | Pre-cleared dirt so the player can plant immediately; the existing 12x8 size |
| Temporary shop counter | (52, 12, 2, 2) | south | Placeholder; remove when a seed source replaces it |
| Barn | (27, 10, 5, 5) | door (29, 14), spur (29-30, 15) | The "greenhouse slot" of Stardew's map |
| Nursery | (35, 11, 5, 4) | door (37, 14), spur (37-38, 15) | |
| Pasture (pre-fenced) | (14, 7, 8, 7) | gate (17-18, 13), spur (17-18, 14-15) | Fence ring on the outer cells |
| Main road | (6, 16, 74, 2) | to the east exit (79, 16-17) | Every remaining spur meets it |
| Grass patches | scattered clumps, about 87 cells | n/a | Decorative meadow on top of the dirt field; not tillable |
| South exit road | (39, 56, 2, 8) | exit (39-40, 63) | Assessment portal at (41, 58) |
| North trail stub | (39, 0, 2, 4) | closed gate at (39-40, 0) | Future; no gameplay now |
| Main pond | ellipse about 16x9 centred (55, 51) | n/a | Lower middle-right; ART composes it from the pond blob (not only the 6x4 stamps) |
| Small pond | ellipse about 7x6 centred (17, 45) | n/a | Lower left |
| Debris-free lane | (39, 19, 2, 37) | n/a | Guarantees a walkable north-south route from the road to the south exit |

Compared with Stardew's top-strip arrangement: house top-right with the bin
beside it and a cleared patch near it, a big open dirt field filling the
middle (with only a few grass patches), ponds at the bottom, buildings along
the top, forest around the edge, and exits on the east, south and north
edges. The north-west corner is open field; there is no shrine and no
Woodland pen on this farm.

### Debris

Debris is what the player clears. It is **gameplay data**, not scenery: it
lives in `FarmGrid` cells (one object per cell, saved in the farm state), is
removed by tools, drops items, and some of it regrows. This is the main change
from ART's baked scatter (which paints non-interactive sprites).

| Debris | Tool | Hits | Drops | Regrows | Notes |
|--------|------|------|-------|---------|-------|
| Weeds | Sickle | 1 | nothing (optional `fiber`) | Yes, daily | Does not block walking; several art variants |
| Tall grass tuft | Sickle | 1 | nothing (optional `fiber`) | Yes, daily | Does not block walking; a debris object on dirt, not a baked grass patch |
| Small rock | Pickaxe | 2 | `stone` x1 | Yes, rarely | Blocks walking |
| Large rock | Pickaxe | 4 | `stone` x3 | No | Blocks walking; still one cell |
| Stump | Pulaski | 4 | `wood` | No | Blocks walking |
| Log | Pulaski | 6 | `wood` | No | Blocks walking |
| Bush | Pulaski | 2 | `wood` | No | Blocks walking |
| Shrub | Pulaski | 2 | `wood` | No | Blocks walking; smaller than a bush |
| Grown tree | Pulaski | the existing tree rules (6 to fall, 4 for the stump) | `wood` | planted ones regrow | Choppable field trees use the earlier species sheets (stump column) |

All numbers are starting values in `ObstacleData` `.tres` files and a
`resources/farm/debris_config.tres` (densities, regrowth rates, season
multipliers). v1 keeps every debris object to **one cell** (sprites may rise
above it, up to 16 wide x 24 tall). Multi-cell boulders and upgraded-tool
gates (Stardew's steel tools) are out of scope.

**Starting density** (on the roughly 3,580 tillable dirt cells, tuned in
config): a heavy mix of plants and shrubs over the dirt. Weeds about 18%,
tall grass tufts about 6%, bushes about 4%, shrubs about 3%, small rocks
about 3%, large rocks about 0.5%, stumps about 1%, logs about 0.5%,
choppable trees about 1.5% (about 31% of dirt cells have something on them).
Denser near the forest border, sparse near the house. Debris is generated
**on dirt only**, never on baked grass patches. The **home clearing, starter
patch, building clear rings (2 tiles), roads, grass patches and the lane get
no blocking debris.** Debris generation is seeded, saved, and must keep every
door, exit, pond shore and the lane reachable (flood fill with rocks, stumps,
logs, bushes, shrubs and trees as blockers). **Regrowth:** each morning a few
weeds or tufts (and rarely a small rock) appear on empty, untilled,
debris-eligible dirt cells, never on tilled, planted, fenced, road, building
or grass-patch cells, and not in winter (config).

### Fences and gates (placeable)

- A fence is a placeable item (`fence` and `gate`). The player places one per
  cell on an empty, untilled, debris-free cell and removes it with the
  Pulaski, which returns the item. There is no crafting menu yet: placing
  spends `wood` directly (cost in config) or draws from a starter stack; flag
  the choice in `PLACEHOLDERS.md`.
- Fences autotile (4-bit `N=1 E=2 S=4 W=8`), block the player and wandering
  monsters, and gates toggle open and closed with collision.
- **The pasture starts pre-fenced:** its ring is just placed fences (with its
  gate), which the player may edit later. The crop field is open.

### Trees

Farming matters as much as breeding, so trees are a first-class farm verb.
The farm uses **our earlier trees only**, not `forest_trees_*` /
`grassland_trees_*`.

- **Scenic border trees and trees in the home clearing edge:**
  `assets/sprites/tree_oak.png`, `tree_pine.png`, `tree_birch.png`,
  `tree_maple.png` (240x320, 48x80 cells, five stage columns, four season
  rows). ART's `woodland_trees_{season}.png` (grown frames of exactly those
  sheets) is the baked, grounded version for the painter.
- **Choppable field trees** (about 1.5% of the field, grown oak / pine / birch
  / maple) are `FarmGrid` trees drawn from the species sheets (grown frame,
  stump column after chopping).
- **Planted and chopped trees** keep `assets/sprites/tree_stages.png`.

### Buildings (art direction)

- **House: a log cabin.** Round or hewn logs with corner notches, a shingle or
  shake roof, a stone chimney, a plank door, small shuttered windows; warm
  honey-brown logs against the grassland green. 128x96 (8x6), four seasons
  (snow on the roof, window boxes in spring). Exterior only.
- **Barn: rough-cut timber.** Unplaned planks with visible saw marks and a few
  knots, board-and-batten walls, a hay door, a weathered shingle roof; greyer
  and rougher than the cabin. Five 80x80 frames (base plus four upgrades),
  four seasons.
- **Nursery:** the same rough-cut timber family as the barn but smaller and
  tidier (lighter planks, a lantern, a nest-box detail), 80x64.
- **Shipping bin:** a lidded, rough plank box, 32x32.
- All use the project palette, a 1 px coloured outline (no pure black),
  binary alpha, 16 px grid, and bottom-centre anchors.

### Shop

No farm shop. **Keep the placeholder `ShopCounter` (`$`) on the farm for now**
so seeds can still be bought, until a seed source (village shop, debug stub)
replaces it. Flag it in `PLACEHOLDERS.md`. The shipping bin handles crop
selling. Habitats stay on hold; the Woodland pen is not placed on this farm.

## 2. Data

A `FarmLayout` resource (`resources/farm/farm_layout.tres`) holds: map size
(80x64), the ground glyph rows, the tillable mask (every dirt cell: `.`, `,`,
`C`, `|`; not grass patches, forest, pond, road, buildings or fence), building
footprints and doors, the pasture fence ring, exits, the lane, and the debris
config reference. There is **no zone list and no unlock data**, and no
Woodland pen footprint. ART's
`tools/art/farm_layout.py` is the source of the baked map; the scene and the
layout resource must agree with it (a test checks the numbers match).

## 3. ART task list (`art/farm-rebuild`)

Build on the existing branch (see "What ART has already built" below). Keep
the grassland ground, forest ring, blend, tall grass and pond tiles, the dirt
period, `woodland_trees_*` and the scatter art. Palette, 16 px tiles, binary
alpha, nearest, bottom-centre anchors, and the blob mask
(`N=1 NE=2 E=4 SE=8 S=16 SW=32 W=64 NW=128`) stay as in
`docs/art/GRASSLAND_BIOME.md`, `docs/art/STYLE_PROMPT.md`,
`docs/CREATURE_SPEC.md` and `assets/ART_NOTES.md`. Do not hand-edit PNGs.

**Wave 1:**

1. **Re-bake the map for the open farm (80x64)** from `tools/art/farm_layout.py`:
   new size, the layout in section 1. The field is **baked as dirt** (the
   `farm_dirt_*` period is what you see on untilled cells). Scatter only a
   few decorative **grass patches** (`'` in the plan map; baked meadow, not
   tillable). Two-wide roads only where the table says, the main pond and the
   small pond, the forest ring with the gaps for the three exits. No Woodland
   pen: that corner is field. Remove `ZONES`, zone gates, locked-zone roads
   and the field fence from the layout script. Tilled and watered soil
   overlay the dirt; they do not sit on meadow.
2. **House (log cabin)**, **barn (rough-cut timber, 5 frames)**, **nursery**,
   **shipping bin** as described above, four seasons each, with footprints:
   house 128x96 anchor (64, 96); barn 80x80 anchor (40, 80); nursery 80x64
   anchor (40, 64); bin 32x32 anchor (16, 32). Door rows exactly as in the
   placement table. Put each into a sheet with a JSON of rects, anchors and
   wall / collision boxes (like `woodland_sprites.json`).
3. **Placeable fence and gate set:** 16-tile 4-bit autotile plus open and
   closed H and V gates, four seasons (snow caps in winter), one set (a
   rough-timber rail that matches the barn). A second tint for the pasture is
   optional.
4. **Debris set** in the grassland palette, four seasons, each 16 wide and up
   to 24 tall, bottom-centre anchored, one-cell footprint. The field is a
   heavy mix of plants and shrubs, so this set needs more plant variants:
   **weeds (at least 3 variants), tall grass tufts (at least 2), bushes,
   shrubs (at least 2, smaller than a bush), small rock, large rock, stump,
   log**. Reuse and recolour the existing grassland / forest props where they
   fit (`stones`, `boulder`, `shrub`, `stump`, `log`, `bush`, `rock_small`,
   `rock_large`, meadow flowers only as light dressing if at all) rather than
   redrawing, and add what is missing. Add a "hit" or "cleared" feedback
   frame only if it is cheap.
5. **Tilled and watered soil** (47-tile blob **over dirt**) and the dirt
   **farm path** autotile, only if you want the tilled field to look better
   than a hoe mark on the existing `farm_dirt_*` period; the current dirt can
   stay as the untilled fallback.

**Wave 2:** pond-side props (reeds, lily pads, a small dock, a sitting stump),
exit signposts (east village, south Assessment), the closed north-trail gate.

Do not redesign `tree_oak.png`, `tree_pine.png`, `tree_birch.png`,
`tree_maple.png` or `tree_stages.png` (touch-ups only). Do not use
`forest_trees_*` or `grassland_trees_*` on the farm. ART does **not** write
gameplay code: Cody owns `scenes/farm/farm.tscn` and every script under
`scripts/` except the pure-data tools listed below.

**What ART owns after this brief:** `tools/art/*`, `assets/**`, the baked
`assets/maps/farm_ground.json`, `woodland_*`, art tests. **Cody owns:**
everything in `scripts/` and `scenes/`, resources, and gameplay tests.
`scripts/world/farm_scatter.gd` (ART wrote it) changes hands to Cody for the
changes below.

## 4. Cody task list (`feature/farm-rebuild`)

Start from `origin/main`. Take ART's `art/farm-rebuild` once Ledan has merged
it (it is a clean fast-forward of main today); do not re-implement what it
already does.

1. **Remove the zone system.** Delete `FarmZoneMarker`, the `Zones` nodes in
   `farm.tscn`, the zone handling in `BakedBiomeMap._collect_zone`, and every
   `overgrowth` / `unlock_*` / `locked_look` field. No unlock code, no gold
   purchase, no tournament hook, no `unlocked_zones` save key.
2. **Farm-wide `FarmGrid`.** Replace the 12x8 grid with one grid covering the
   80x64 map (origin (0, 0)). A tillable mask from the layout says which
   cells can be tilled: **every dirt cell**. Grass patches, forest, pond,
   road, buildings and fence are not tillable. Hoeing a grass patch into
   dirt is not required.
   Keep tool, crop, tree and obstacle rules. Do not draw the whole grid every
   frame: soil stays on the `TileMapLayer`, and obstacles, crops and trees
   draw only inside the camera rect (or as sprites), since there are 5,120
   cells.
3. **Debris objects and clearing.** Add obstacle kinds from the table
   (`weed`, `tall_grass`, `small_rock`, `large_rock`, `stump`, `log`,
   `bush`, `shrub`) as `ObstacleData` `.tres`: tool, hits, drop item and
   amount, art frame. The sickle clears weeds and tall grass tufts; the
   Pulaski clears stump / log / bush / shrub. Items: keep `stone` and `wood`;
   add `fiber` only if wanted. Blocking debris blocks walking (collision on
   the cell); weeds and tufts do not. Show the ART sprites (not the
   placeholder rect), with a hit flash and a clear sound hook.
4. **Debris generation, regrowth and persistence.** A seeded generator
   (`FarmDebris`) fills the eligible cells from `debris_config.tres`
   densities, with the exclusions in section 1 (home clearing, starter patch,
   building clear rings, roads, grass patches, lane). Debris is placed on
   dirt only. Then verify reachability of every door, exit, pond shore and
   the lane (reuse the flood fill in `FarmScatter`). Run it once when a new
   farm is created; the result lives in `FarmPlot` (so it is saved). Daily
   regrowth per the config. Cleared obstacles never come back from a reload.
5. **Placeable fences and gates.** `fence` and `gate` items, a place and
   remove action (place on an empty untilled cell, remove with the Pulaski,
   item refunded), 4-bit autotiling, collision (a `TileMapLayer` physics layer
   rather than one node per fence), gates that toggle open and closed, saved
   in `FarmPlot`. Fences block the player and monsters. A cell with a fence
   cannot be tilled or planted. Placement cost is data (`wood` per fence, or a
   starter stack); flag it in `PLACEHOLDERS.md`.
6. **Pre-fenced pasture.** The pasture's ring is placed as normal fences on a
   new farm (including its gate) and can be removed later. Do **not** fence the
   crop field.
7. **Layout, camera, scenery.** Load the 80x64 layout from the layout
   resource (no magic numbers in `farm.tscn`): move the house footprint and
   bed wake point to the door, the barn, nursery, pasture, bin,
   `ShopCounter` (kept for now), and the Assessment portal to the positions
   in section 1. **Remove or hide the Habitat / Woodland pen node from
   `farm.tscn`.** Do not delete `scenes/world/monster_pen.tscn` or the habitat
   scripts and resources; habitats are on hold and will come back later.
   `FarmCamera` limits and `Player.world_bounds` come from the map size, not
   constants. Keep `BakedBiomeMap` for the ground, forest ring and scenic
   border trees, but exclude the open dirt field from `FarmScatter` (no
   unclearable props in the field; the field's trees, rocks, plants and
   shrubs are debris objects now).
8. **Save compatibility.** Bump `SaveManager.SAVE_VERSION` to 2 and write a
   `migrate()` step. A v1 save keeps `clock` and `player_state` (inventory,
   gold, monsters, bonds). Its 12x8 `farm` plots and old `farm_scatter` are
   dropped and the new farm is generated. **`FarmGrid.from_dict` must not
   trust the saved `grid_size`** (today it overwrites the node's size; an old
   12x8 would shrink the new farm). Save plots **sparsely** (only cells with
   something on them); a full 5,120-cell array on every daily autosave is too
   big. Give the scatter payload a layout version (and map size) so a changed
   layout drops the saved trees instead of putting them inside a new
   building. Mention the reset in `PLACEHOLDERS.md`.
9. **Tests.** Update `test_farm`, `test_save` (v1 to v2 migration: monsters and
   inventory survive, plots reset, grid size is the farm size), `test_biome`
   (80x64, **keep a dirt-field check**: most field cells are dirt, a few grass
   patches exist; drop only the hard-coded 12x8 plot assertion),
   `test_scatter`; new tests for debris clearing and drops,
   debris reachability, regrowth rules, fence place / remove / gate collision,
   pre-fenced pasture, and that the layout resource and baked map agree. Keep
   `tests/run_all.sh /home/box/bin/godot` green.

## What ART has already built on `art/farm-rebuild` (08834fc)

All of this stays and is built on; none of it needs to be redone.

- Grassland v2 ground baked from an ASCII layout (`tools/art/farm_layout.py`,
  `build_farm_map.py` -> `assets/maps/farm_ground.json`), forest ring with the
  blend set, tall grass, pond stamps, seasonal swap, and a seamless dirt
  period (`farm_dirt_*`).
- `woodland_trees_{season}.png` (grown frames of our oak / maple / birch /
  pine), with `woodland_sprites.json` for rects, shadows and trunks;
  `BiomeLayout.tree_art = "woodland"`.
- `BakedBiomeMap` (painter), `FarmScatter` (seeded Poisson-style tree and prop
  scatter with reachability), `FarmCamera`, `FarmFootprint` (a placeholder
  building block with walls and a door), `FarmTileMapping`
  `draw_empty` / `FarmDecor.draw_paths` switches, and a `farm_scatter` key in
  the save.

**Changes this plan makes to that work:** remove `FarmZoneMarker` and zones;
re-bake at 80x64 with the new layout, a **dirt field** and a few grass
patches; drop the Woodland pen from the map; remove the pre-built field fence
and locked-zone roads; keep scatter only outside the field; replace
`FarmFootprint` placeholders with the real building art.

## Wave 1 delivered (branch `art/farm-rebuild-wave1`, 2026-11-28)

ART ran out of Grok usage mid-task; Claude finished Wave 1 with ART's own tools (no
hand-edited PNGs, palette colours only, generators in `tools/art/`).

| Item | Files | Generator |
|------|-------|-----------|
| Open 80x64 map | `assets/maps/farm_ground.json` (layers ground, road, forest, meadow, blend, pond; `layout` = buildings, doors, spurs, pasture + gate, exits, lane, starter patch, home clearing, portal, roads, ponds, `tillable` mask rows, `tillable_count`) | `farm_layout.py`, `build_farm_map.py` |
| Roads | `assets/tilesets/farm_road_{season}.png` (16 edge masks x 5 rut modes) | `build_farm_map.py` |
| Buildings | `assets/sprites/farm_buildings_{season}.png`, `farm_buildings.json` (rects, anchors, wall and door boxes) | `build_farm_buildings.py` |
| Fences | `assets/tilesets/farm_fence_{season}.png` (0-15 mask N=1 E=2 S=4 W=8, 16-19 gates) | `build_farm_props.py` |
| Debris | `assets/sprites/farm_debris_{season}.png`, `farm_debris.json` (16x24 cells, anchor (8, 24), `blocks`) | `build_farm_props.py` |

Notes for Cody: the plan's one-cell grass patches are drawn 2x2 per plan cell (1-wide meadow
draws as a strip); the pasture is meadow; ponds get a 1-cell grass ring; the forest edge is 3-5
deep and never covers a placed element. Tillable count is 2,800-ish (the deeper organic edge and
the blend band take some field). `tools/art/preview_farm_open.py` shows everything composed.

## 5. Branches and order

| Branch | Owner | What |
|--------|-------|------|
| `docs/farm-rebuild` | Ledan | This plan, the roadmap entry and the decision record. Merge when the user is happy with the layout. |
| `art/farm-rebuild` | ART | Farm art and the re-baked map (see section 3). |
| `feature/farm-rebuild` | Cody | Farm-wide grid, debris, fences, layout wiring, save v2, tests. |

Order:

1. Ledan reviews `art/farm-rebuild` as it stands, merges it (or asks ART for
   fixes first), and merges this plan.
2. ART Wave 1 (re-bake, buildings, fences, debris) and Cody's non-art work
   (zone removal, farm-wide grid, debris objects with placeholder drawing,
   fences with placeholder drawing, save v2) run in parallel. Cody does not
   wait for art: placeholder rects and the existing props are enough.
3. Cody wires ART's sheets as they land.
4. Ledan reviews each branch, runs the tests and merges. Nobody pushes to
   `main` but Ledan.

## Settled rulings (2026-11-28)

1. **House:** log cabin, exterior only; sleep at the south door. No interior.
2. **Barn:** rough-cut timber. **Nursery** follows the same style.
3. **No locked zones.** One open farm covered in clearable debris.
4. **Fences:** placeable. Only the pasture is pre-fenced; the crop field is
   not.
5. **Layout:** adapted from Stardew's Standard Farm, 80x64 tiles.
6. **Habitats:** on hold. The Woodland pen is off the farm for now (hidden or
   removed from `farm.tscn`; the scene and code stay in the repo).
7. **All dirt is plantable.** The field is mostly dirt; grass patches are
   decorative and not tillable. Hoeing grass into dirt is not required.
8. **Shop:** shipping bin only; the placeholder `ShopCounter` stays only until
   a seed source replaces it.
9. **Trees:** earlier oak / pine / birch / maple sheets and `tree_stages.png`
   only.
