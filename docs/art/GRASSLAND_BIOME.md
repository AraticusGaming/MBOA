# Grassland biome (v2): modular templates for custom maps

Same look as the forest biome: cozy 16-bit, palette-only colors (`tools/art/palette.py`), binary alpha, 16px tiles.
All four seasons share **one layout**. To change season, swap the atlas texture
(`grassland_biome_{spring,summer,fall,winter}.png`), and the same for the sprite sheets.
Rebuild with `python3 tools/art/build_grassland_v2.py`. Preview with `python3 tools/art/preview_grassland_v2.py [--sweep N]`.

## Files
| File | What |
|---|---|
| `assets/tilesets/grassland_biome_{season}.png` | 192x2208, 12 cols x 138 rows (layout below) |
| `assets/tilesets/grassland_biome.json` | `[col,row]` for every set/variant/mask, macro + slope patterns, full tiles, dirt period, prefabs |
| `assets/sprites/grassland_trees_{season}.png` | apple tree (winter: bare, snowy tree of the same species) |
| `assets/sprites/grassland_props_{season}.png` | boulder, stones, shrub, 4 calm wildflower clumps (daisy / gold / blue / pink, one flower family each), tall grass tufts |
| `assets/sprites/grassland_sprites.json` | sprite rects, foot anchors, shadow names (shadows are the forest `forest_shadows.png` multiply masks) |

## Tile layout (rows)
| Rows | Content |
|---|---|
| 0-27 | **meadow** over dirt: variants A-D, 7 rows each (83 tiles: 47 blob + 36 diagonal) |
| 28-55 | **blend**: meadow over forest grass, the forest edge. Same 83 x 4 |
| 56-83 | **tall** grass over meadow. Same |
| 84-111 | **pond** (sand shore + water) over meadow. Same |
| 112 | full tiles: meadow_a-d, tall_a-b, water_a-b, sand (mask 255) |
| 113-116 | macro corners, one row per set: radius 20-24 wavy outer corners over 2x2 blocks |
| 117-124 | 2:1 slope patterns, 2 rows per set: 3-cell straight diagonals in 8 orientations |
| 125-126 | packed-earth road: a 4x4 period. Place `dirt.tiles[y%4][x%4]`, the same rule as the forest |
| 127-137 | prefabs: pond_round 4x3, pond_bean 5x4, pond_long 6x4, tall_patch_s 3x2, tall_patch_l 5x3 |

Mask bits: N=1 NE=2 E=4 SE=8 S=16 SW=32 W=64 NW=128.

* **47 blob tiles:** the standard reduced masks. A corner bit counts only when both its sides are set.
* **36 diagonal tiles (new in v2):** these keep a corner bit that the 47 set would drop. They come in two kinds:
  * outer-corner tiles whose diagonal neighbor is terrain
  * one-side "caps" whose diagonal neighbors are terrain

  With these tiles a 1:1 staircase of cells draws as a smooth 45° curve instead of 16px scallops.
  The json key is the full 8-bit mask. Use `blob_plus.lookup_mask(mask8)` to get `(key, is_extra)`.
* **Tall and pond:** a lone diagonal step keeps the round 47 corner, so small patches stay blobby. Only true staircases go diagonal.

## How to build a map
Compose in ASCII, then paint with these rules (`tools/art/grassland_map.py` is the reference composer: `render(season, rows, prefabs, objects)`):

```
F forest   . meadow   = road (dirt)   T tall grass   ~ pond
```
1. **Ground:** fill every cell with the dirt period tiles, then lay meadow (`.`, `T`, `~`) as the meadow blob over dirt.
2. **Forest:** forest cells, plus a 1-cell ring around them, get forest full grass (the forest sheet).
   On the ring, the **blend** set draws meadow over forest grass, so the forest/meadow edge is a soft curve.
   Keep forest **at least 2 cells from road** (the ring must not touch dirt). The composer asserts this.
3. **Tall grass and ponds:** paint them on meadow, **at least 1 cell from road**. Paint tall before pond.
4. **Pattern pass** (stamped after autotiling, like forest macro corners):
   * **Slopes:** on long 2:1 diagonal runs (two matching patterns within ±(2,1)), stamp the 3-cell slope pattern. It is a straight line, not steps.
   * **Macro corners:** stamp on convex 2x2 corner blocks that a slope doesn't touch, as whole blocks only.

   For both, see `macro_plan` / `slope_plan`.
5. **Prefabs:** drop `pond_*` / `tall_patch_*` anywhere on open meadow for hand-shaped organic ponds and patches.
   Each is a TileMap pattern. A null cell in `prefabs[name].tiles` means leave it as is.
6. **Objects:** place trees and props by their foot anchor, and draw the multiply shadow under them.
7. **Shapes to avoid** (the edge checker flags them; the art can't hide them at 16px):
   * 1-cell spikes or necks (a cell with terrain on one side plus both diagonals turns into a pinched point)
   * checkerboard road teeth
   * short ragged 3:1 runs

   Round blobs of ≥2x2 and the prefabs always read well.

`tools/art/edge_check.py` (`check(alpha) -> {"square", "stairs"}`) finds 90° corners and staircase edges (multi-scale PCA + residual test).
`grassland_map.check(layers, season)` runs it per layer. The preview scene scores 0 square and 0 stairs for meadow, blend, pond shore and pond water in all seasons.
Tall scores 3 stairs, a small bump on one patch.

## Godot: forest + grassland terrain sets
One TileSet, 16px, with two atlas sources (`forest_biome_*.png`, `grassland_biome_*.png`). Swap the textures per season.

Terrain set 0, mode **Match Corners and Sides**. Terrains, bottom to top layer:

| TileMap layer | Terrain | Tiles (peering bits = mask) | Notes |
|---|---|---|---|
| Ground | (none) | dirt period, forest + grassland (same field) | place by `x%4, y%4` |
| Forest | `forest_grass` | forest grass blob A-D + full a-d | forest doc |
| Forest shade | `shade` | forest shade blob | on forest grass only |
| Meadow | `meadow` | meadow A-D (47 + 36), full meadow_a-d | over dirt |
| Blend | `meadow_on_forest` | blend A-D (47 + 36) | only on the forest ring |
| Tall | `tall` | tall A-D (47 + 36), tall_a-b | over meadow |
| Pond | `pond` | pond A-D (47 + 36), water_a-b | over meadow; collision on water |

Put variant A at probability 1.0 and B-D at 0.6 on the **same peering bits**.
Godot's matcher uses all 8 bits, so the 36 diagonal tiles are picked automatically on staircases.
Macro corners, slope patterns and prefabs are **TileMap patterns**, stamped after painting. They are not terrain tiles.

## Seasons
* **spring:** sunnier meadow than the forest, blossom sprinkles, pink-blossom apple tree.
* **summer:** base.
* **fall:** golden meadow, seed heads, orange canopy, leaves on the pond.
* **winter:** snow meadow, dry tan tall grass, frozen pond (white rim, ice cracks, no water shimmer), bare snowy apple tree.
  Road snow patches reuse the approved forest winter dirt.

## Known gaps
* Free-painted ragged shapes (1-cell spikes, 3:1 steps, single-cell road teeth) can still show small stepped or pinched bits.
  Use round blobs or the prefabs. In a random-map sweep the checker still flags some of these.
* Pond prefabs are only 3 shapes. More can be added in `PREFABS` (polar lobes).
* Winter tall grass is a flat tan patch: readable, but simple.

## The farm (80x48, Ledan's plan in docs/FARM_REBUILD.md)
`tools/art/farm_layout.py` holds the layout as data (zones, buildings, roads, pond and
tall-grass stamps, the start field, the plan's six farm trees); `tools/art/build_farm_map.py`
autotiles it with the rules above and **bakes** `assets/maps/farm_ground.json` (per layer
`[x, y, col, row]`, pond water collision rects, the six fixed trees, and a `layout` block with
the same zone / building / road numbers for Cody's `FarmLayout` / `FarmZone` resources).
`scripts/world/baked_biome_map.gd` (`BakedBiomeMap`, node `Farm/Terrain`) paints it at z -3, draws
tree shadows as multiply masks at z -2, y-sorts trees with the player, gives trunks and pond
water colliders, and swaps all textures with the Clock's season. `python3 tools/art/farm_layout.py`
prints the ASCII.

```
x 0                    40                    80
y 0  ZONE A North Field  | ZONE D Prize Land        (locked: clear / tournament)
y 24 START YARD (open)   | ZONE B East Meadow       (locked: buy)
y 48
```

Scene (`scenes/farm/farm.tscn`), all in tiles unless px:

| What | Where | Node |
|------|-------|------|
| House (8x6, door south, sleep at the door) | (3, 25, 8, 6), door (6-7, 30) | `House` (`FarmFootprint` placeholder, bottom-centre (112, 496) px, walls) + `Bed` at the door (112, 500) px as the sleep mat |
| Barn 5x5 | (15, 25), door (17, 29) | `Barn` (MonsterPen BARN, area 80x80) |
| Nursery 5x4 | (21, 25), door (23, 28) | `Nursery` (area 80x64) |
| Woodland pen | fence (34, 32, 6, 7), gate (36-37, 38) | `Habitat` (MonsterPen STARTING_HABITAT) |
| Pasture | fence (35, 41, 5, 6), gate (35, 43-44) | `Pasture` |
| Start field 12x8 | (20, 34), fence (19, 33, 14, 10), gaps west (19, 37-38) + north (25-26, 33) | `FarmGrid` at (320, 544) px |
| Shipping bin 2x2 | (17, 41) | `ShippingBin` (`FarmFootprint` placeholder) |
| South exit | road (15-16, 47) off the map; Assessment portal beside it | `AssessmentDoor` (216, 740) px |
| Zone gates | A: (12-13, 24), (32-33, 24); B: (40, 39-40); D: (40, 15-16), (60-61, 24) | `Decor.fence_gaps`; `Zones/*` |
| Zones | Start (0,24,40,24), North Field (0,0,40,24), East Meadow (40,24,40,24), Prize Land (40,0,40,24) | `Zones/*` (`FarmZoneMarker`: id, rect, unlock kind, locked look, gates, tillable / pasture rects, overgrowth) |
| Camera | limits (0,0)-(1280,768), follows the player, off while the farm is hidden | `Camera` (`FarmCamera`) |
| Player bounds | Rect2(8, 16, 1264, 744) px | `Player.world_bounds` |

* Ground: meadow over the rotation-safe pebble dirt; a soft forest ring with the blend set on every
  edge (thin on the yard's west / south so the house and exit fit); 2-wide roads link the house,
  barn, nursery, field, bin, exit, both pens and every zone gate (loop through Zone A, roads into B
  and D); two pond stamps (`pond_long` in the yard, `pond_bean` in Prize Land); tall grass as the
  `tall_patch` stamps + 2-row rects (patches never touch, so no concave bumps). Locked zones carry
  clusters of tall grass on their future fields. `grassland_map.check`: 0 square corners on every
  surface; 0 staircases on pond and near 0 on tall grass.
* Fences (Decor, old farm_tiles fence art until Wave 1): start field, pens, and the zone boundaries
  (row 24, column 40) with gaps at the gates. They don't block yet (Cody).
* Deviations from the plan's ASCII: roads 2 wide (user rule); north gates at x 12-13 and 32-33 (the
  plan's x 6-9 is right above the house); start field / pasture one or two rows lower so the
  2-wide yard road and the east gate road fit.
* Not done here (Cody): unlock logic, gate collision / debris obstacles, fence collision, sleeping at
  the house door (the Bed node sits there today), selling at the bin, removing `ShopCounter`
  (left at (216, 664) px because test_boot expects it), grown-tree chopping for the six fixed
  trees, FarmGrid as an overlay with zone tillable rects, save migration v2.

### Random scenery (new farms)
Fixed: dirt, roads, meadow grass, ponds, buildings, fences, the plot. Random per farm: oak / maple /
birch / pine (`woodland_trees_{season}`) plus bushes, shrubs, boulders, stones, stumps, logs, ferns,
mushrooms, tufts and wildflowers. `scripts/world/farm_scatter.gd` (`FarmScatter.generate(spec, seed)`,
pure data, no nodes) makes the layout; `BakedBiomeMap.regenerate(seed)` paints it.

* Look: a few dense groves (each with a dominant species, birch pulled toward the pond) plus single
  trees; density follows distance to the forest ring / map edge (border thick, meadow sparse);
  Poisson-disk-style spacing (trunks 15 px apart at the border, 38 px in the meadow, 44 px for
  singles); every farm gets all four species; forest props only on forest grass, meadow props
  (flower clumps of one family, stones, boulder, shrubs) only on meadow.
* Locked zones (`FarmZoneMarker.overgrowth`: A 0.5, B 0.3, D 0.6) get that density floor, so they
  look overgrown; from 0.45 up forest props (bushes, logs, stumps, ferns) grow on their meadow too.
  Counts scale with the map area (the 80x48 farm gets ~4x the one-screen farm's scenery).
* Exclusions are read from the sibling nodes of the farm scene (`BakedBiomeMap.scatter_spec()`), so a bigger
  farm needs no change: buildings + pens + nursery (`area`, `gate`), bed / counter / door interaction
  shapes (+14 px), `FarmFootprint` placeholders (house, bin), zone gates (+16 px) and future
  tillable / pasture rects (`Zones/*`), the json's fixed trees, `FarmGrid` plot, `Decor` fence
  rects / gaps / path rects, road + plot cells,
  pond + shore, tall grass, the player spawn, and `extra_keep_clear` (export) for new buildings.
  Crowns may not cover any building, door or the plot either.
* Reachability: after placing, a 4 px flood fill (trunks and solid props inflated by the player's feet box) from the
  spawn must reach every goal (gates, doors, bed, counter, fence gaps); blockers next to the
  reachable area are removed until it does. (The map's open middle is mostly excluded already, so
  it rarely has to remove anything.)
* Save: `to_dict()` = `{version, seed, size, trees, props}`; `SaveManager` stores it as `farm_scatter` (no
  SAVE_VERSION bump), `from_dict()` restores the exact layout (a layout saved for another map size
  is ignored). `scatter_seed = 0` (export) means "pick a random seed" on a new farm.
* Tests: `tests/test_scatter.gd`. Previews: `farm_v7_full.png`, `farm_v7_seed_b.png`, `farm_v7_seasons.png`.

## Trees on maps: oak, maple, birch, pine
`assets/sprites/woodland_trees_{season}.png` (192x80): one 48x80 cell per species, in the order
oak, maple, birch, pine. Each is the approved GROWN frame of `tree_{species}.png` (commit `56afd80`;
row = season), grounded with `grounding.py` (contact shadow + meadow tufts). `woodland_sprites.json`
has the rects, the canopy shadow per kind (`forest_shadows.png`: round for oak/maple/birch, pine
for pine) and the trunk collider sizes. Anchor: bottom-center = trunk base.
Used by the farm and by `BiomeLayout.tree_art = "woodland"` (the Woodland Assessment room).
