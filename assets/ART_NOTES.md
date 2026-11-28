# MBOA Art Notes (Milestone 1, 1b polish, creatures, slice 3 Woodland, Woodland trees, creature size classes)

Style: strict 16-bit, cozy, Stardew-like. Clean pixels, no anti-aliasing, no blur,
one pixel scale. Colored (plum-brown / dark green / dark red) outlines, never pure black.

## Palette
- Master palette (52 colors): `tools/art/palette.py` (`PALETTE`, index order = swatch order).
  Indices 0-31 are the original M1 colors and never change; new colors are only appended.
- Swatch: `tools/art/palette.png` (8 columns of 16x16 swatches, left-to-right, top-to-bottom;
  8x6 grid now, last row partly filled).
- Ember extension (added for Cinderkin, use for any fire / glow art):

| idx | name | hex | use |
|----:|------|-----|-----|
| 32 | ember_deep | `#c23b22` | flame edges (deep red-orange) |
| 33 | ember_orange | `#f26b2a` | flame body, membrane centres |
| 34 | ember_amber | `#ffa23a` | flame mid, eyes, lit membrane rims |
| 35 | ember_yellow | `#ffd25a` | flame core, ear-glow flicker |
| 36 | ember_cream | `#fff2c2` | hottest highlight (flame tips/core) |
| 37 | ember_glow | `#e8894e` | soft glow: ear interiors, gliding membranes |

  Flames are outlined with `red_dark` (20); fur with `outline` (0).
- Woodland extension (slice 3, for forest floor and the tree wall):

| idx | name | hex | use |
|----:|------|-----|-----|
| 38 | loam | `#5b4a31` | olive-brown forest floor base (darker, greener than farm dirt) |
| 39 | loam_dark | `#3f3427` | floor specks, contact shadows, canopy shadow dither, path rim |
| 40 | moss | `#85963d` | muted olive moss (patches, mossy floor, log/rock caps) |
| 41 | canopy_deep | `#1a3126` | deepest gaps between canopy clumps in the tree wall |
- Woodland trees extension (seasonal tree sheets):

| idx | name | hex | use |
|----:|------|-----|-----|
| 42 | rust | `#a4532e` | fall oak leaves, orange-brown mid tone |
| 43 | gold_dark | `#b07f24` | fall birch leaves, golden shade |
| 44 | pine | `#2c5847` | pine needles, blue-green mid tone |
| 45 | pine_light | `#4a805c` | pine needles, lit tone |
| 46 | snow | `#eef3f4` | snow, cool white |
| 47 | snow_shade | `#b3c5d6` | snow shadow, pale blue |
- Woodland trees detail extension (tree rework):

| idx | name | hex | use |
|----:|------|-----|-----|
| 48 | bark_grey | `#5f544d` | maple bark mid tone, fine winter maple / birch twigs |
| 49 | bark_grey_light | `#8a7d6f` | maple bark lit side |
| 50 | gold | `#d9a23a` | fall gradients (maple gold, oak amber), catkins, resin |
| 51 | crimson | `#9e2b2e` | fall maple deep red, spring maple flowers |
- Every opaque pixel in shipped PNGs is a palette color; alpha is only 0 or 255.

## Regenerating
- `python3 tools/art/gen_m1b_polish.py` (Pillow) writes the tileset, bed, tool icons, tree
  stages and `assets/ui/*`. It owns `farm_tiles.png` (it reuses the M1 tile functions for
  every tile that did not change, so tiles 0-2 and 6-12 are pixel-identical to M1).
- `python3 tools/art/gen_m1_farm.py` writes the player sheet, crop sheet and palette swatch
  (and the same tileset, via `gen_m1b_polish.build_tileset()`).
- Both take `--preview DIR` for 8x nearest-neighbor previews outside the repo
  (`tools/art/preview_m1b.py` also renders a mock farm scene and a mock HUD).
- Do not hand-edit the PNGs; change the generator. M1b added no palette colors (0-31 only).
- `python3 tools/art/gen_creature_sizes.py` draws every creature overworld sheet at its size
  class (cinderkin Tiny, moss_bun Small, blue_jay Medium, bramble_cub Large; see "Creature size
  classes"). Optional `--preview DIR`; `preview_creature_sizes.py` renders `sizes_lineup.png`
  (all four beside the player on a 16 px grid at 1x/4x/8x) and `sizes_<name>.png` (8x sheets).
- `python3 tools/art/gen_cinderkin.py` writes the Cinderkin portraits (calm + defense), the action
  sheet `cinderkin_actions.png` and the Wet Waxweed icon, and re-writes cinderkin.png (identical
  output; optional `--preview DIR`). The Cinderkin drawing code lives in `tools/art/cinderkin_draw.py`
  (calm + action frames); `gen_creature_sizes.py` calls it for the Tiny sheet.
  **Superseded for the two Cinderkin sheets:** both scripts would overwrite `cinderkin.png` /
  `cinderkin_actions.png` with the old v4 code-drawn art. After running either, re-run
  `python3 tools/art/build_cinderkin_sheet.py` (writes both v1d sheets, feet on y = 31).
- `python3 tools/art/gen_slice3_woodland.py` writes the Woodland tileset, the composed room
  background, the trap sheet and the bait icon (optional `--preview DIR`; `preview_slice3.py`
  renders a tiling test and a mock room with traps, bait, player and Cinderkin).
  `python3 tools/art/palette.py` rewrites the swatch after palette changes.
- `python3 tools/art/gen_slice3_creatures.py` writes the Woodland creature portraits
  (moss_bun, blue_jay, bramble_cub) and re-writes their sheets from `gen_creature_sizes.py`. It takes an optional `--preview DIR`, and
  `preview_slice3_creatures.py` renders the 8x previews and a line-up next to the Cinderkin.
- `python3 tools/art/gen_slice3_buildings.py` writes the pasture tileset, the Woodland habitat
  plot (full, ground and objects layers) and the barn stages. It takes an optional
  `--preview DIR`, and `preview_slice3_buildings.py` renders the 8x previews, a fence ring test
  and a mock farm with the barn, pasture, habitat, player and creatures.
- `python3 tools/art/gen_woodland_trees.py` writes the four seasonal tree sheets
  (`tree_oak/pine/birch/maple.png`). Optional `--preview DIR`; `preview_woodland_trees.py`
  renders 4x/8x sheets, a species x season line-up, a winter oak vs maple comparison
  (`trees_winter_compare.png`, 1x and 4x) and a mock Woodland scene with the player.

## Godot import
Use nearest filtering (already set in `project.godot`), no mipmaps, integer scaling.
Frame/tile indices below are 0-based, row-major (index = row * columns + col).

## assets/tilesets/farm_tiles.png (128x112, 16x16 tiles, 8 columns x 7 rows)
Indices 0-12 mean the same as in M1 (atlas coords unchanged). M1b redrew 3-5 in place and
appended everything else. Index = row * 8 + col; atlas coords = (idx % 8, idx / 8).

| idx | atlas (col,row) | tile | notes |
|----:|-----------------|------|-------|
| 0 | (0,0) | grass_a | seamless |
| 1 | (1,0) | grass_b | seamless variant |
| 2 | (2,0) | grass_flowers | seamless variant, use sparingly |
| 3 | (3,0) | dirt | seamless, untilled ground (M1b redraw, same role) |
| 4 | (4,0) | tilled_soil | seamless; dry: warm brown, horizontal furrows with sunlit ridge tops (M1b redraw) |
| 5 | (5,0) | watered_soil | seamless; same furrow layout as 4 but much darker/wetter, cool glints on ridges, blue-dark puddles in grooves (M1b redraw). Swap 4 <-> 5 when watered |
| 6 | (6,0) | path_stone | seamless cobbles |
| 7 | (7,0) | path_packed | seamless packed dirt (also the interior texture of the path autotile set) |
| 8 | (0,1) | fence_post | transparent bg, overlay layer (M1 piece; prefer the autotile set below) |
| 9 | (1,1) | fence_rail_h | transparent, tiles horizontally |
| 10 | (2,1) | fence_rail_v | transparent, tiles vertically |
| 11 | (3,1) | fence_post_rail_h | post with rails both sides (horizontal run) |
| 12 | (4,1) | fence_post_rail_v | post on a vertical run |
| 13 | (5,1) | grass_tufts | seamless grass variant: tall 3-blade tufts |
| 14 | (6,1) | grass_stones | seamless grass variant: two small stones + pebbles |
| 15 | (7,1) | grass_clover | seamless grass variant: clover patches, one blossom |
| 16 | (0,2) | grass_flowers_yellow | seamless grass variant: small yellow flowers, use sparingly |
| 17 | (1,2) | dirt_pebbles | seamless dirt variant (more pebbles, one stone) |
| 18 | (2,2) | dirt_stones_twig | seamless dirt variant (stone + twig) |
| 19-23 | (3..7,2) | empty | reserved |
| 24-39 | rows 3-4 | fence autotile | `24 + mask`, transparent overlay (see bitmask) |
| 40-55 | rows 5-6 | path autotile | `40 + mask`, transparent overlay on grass (see bitmask) |

Ground layer suggestion: grass 0/1 as the bulk, 13/14/15 at roughly 5-10% each, 2 and 16 at
1-3%; dirt 3 with 17/18 at about 15% each. All ground tiles (0-7, 13-18) are fully opaque.

### Autotile bitmask (fence 24-39, path 40-55)
4-bit, one bit per orthogonal neighbor of the same kind (fence next to fence, path next to path):
`N = 1, E = 2, S = 4, W = 8`; `mask = N|E|S|W` of the connected sides; `tile = base + mask`.

| mask | sides | fence tile | path tile | shape |
|----:|-------|-----:|-----:|-------|
| 0 | none | 24 | 40 | lone post / single path pad |
| 1 | N | 25 | 41 | end cap (open to N) |
| 2 | E | 26 | 42 | end cap (open to E) |
| 3 | N E | 27 | 43 | corner (L: N+E) |
| 4 | S | 28 | 44 | end cap (open to S) |
| 5 | N S | 29 | 45 | vertical straight |
| 6 | E S | 30 | 46 | corner (E+S) |
| 7 | N E S | 31 | 47 | T-junction (no W) |
| 8 | W | 32 | 48 | end cap (open to W) |
| 9 | N W | 33 | 49 | corner (N+W) |
| 10 | E W | 34 | 50 | horizontal straight |
| 11 | N E W | 35 | 51 | T-junction (no S) |
| 12 | S W | 36 | 52 | corner (S+W) |
| 13 | N S W | 37 | 53 | T-junction (no E) |
| 14 | E S W | 38 | 54 | T-junction (no N) |
| 15 | all | 39 | 55 | cross |

- Fence: every tile has a post; connected sides get rails (horizontal rails E/W, a thin
  vertical rail N/S). Draw on a layer above the ground; draw rows top-to-bottom.
- Path: packed-dirt path with a sunlit top lip, shaded lip and a dark-grass rim, transparent
  outside, so it sits on any grass tile. Corners of a tile are filled only when both adjacent
  sides connect, so 2-wide paths/plazas fill solid (inner corners of an L stay square).
- Godot: either place by script (`base + mask`), or set up a TileSet terrain later; the
  order above is the plain 4-bit order, not Godot's terrain peering layout.

Tiles 0-7 and 13-18 are fully opaque ground tiles; 8-12 and 24-55 belong on a layer above the ground.

## assets/sprites/player_base.png (128x128, 16x32 frames, 8 columns x 4 rows)
- Rows (direction): 0 = down, 1 = left, 2 = right, 3 = up.
- Columns: 0-3 = idle frames 1-4 (subtle breathing bob), 4-7 = walk frames 1-4.
- Frame index = row * 8 + col. Example: walk left = 12, 13, 14, 15; idle up = 24..27.
- Suggested speeds: idle 4-5 fps, walk 8 fps, both looping.
- Feet sit on the bottom pixel row (y = 31); origin/pivot at bottom-center (8, 32),
  so the character's feet align to a 16x16 tile when offset by (0, -16).
- Placeholder only; male/female variants will come later with the same layout.

## assets/sprites/crops_starter.png (planned, 64x80, 16x16 frames, 4 columns x 5 rows)
ART is drawing this on `art/starter-crops`. One row per starter crop, four stage columns
(0 seed, 1 sprout, 2 growing, 3 ripe). Transparent background; same bottom-center draw as
`crop_basic.png`. Until the file is on main, CropData falls back to tinted `crop_basic.png`.
Do not merge the art branch into `feature/starter-crops`; dropping the png in at this path
is enough. Suggested row order (set as `CropData.sheet_row`):

| row | crop |
|----:|------|
| 0 | Wet Waxweed |
| 1 | Carrot |
| 2 | Strawberry |
| 3 | Potato |
| 4 | Cabbage |

## assets/sprites/crop_basic.png (64x16, 16x16 frames, 4 columns x 1 row)
| frame | stage |
|------:|-------|
| 0 | seed (just planted) |
| 1 | growth stage 1 (sprout) |
| 2 | growth stage 2 (leafy) |
| 3 | harvest-ready (turnip-style root) |
Transparent background; draw on a layer above tilled/watered soil (tiles 4/5).

## assets/sprites/crops_starter.png (64x80, 16x16 frames, 4 columns x 5 rows)
Starter crops, pipeline art (generator -> `tools/art/pixelize.py` ramp `crops` -> tiny fix lists),
built by `python3 tools/art/build_starter_crops.py`. Same 4-frame layout as crop_basic.png; every
frame is anchored bottom-centre with the last content row on y=15 (crop_basic convention: the
frame carries its own small soil lip), transparent background, binary alpha, palette colours only.
Source generations: `/workspace/reference/gen/crops_<name>.jpg` (2x2 grid per crop: TL seed, TR
sprout, BL growing, BR ripe) and `crop_icons_*.jpg`. Frame index = row * 4 + column.
| row | crop | frames 0..3 (seed, sprout, growing, ripe) | harvest item icon |
|----:|------|--------------------------------------------|-------------------|
| 0 | Waxweed | curly green moss sprouting: one curl, 3 curls, shaggy tuft, full moist ringlet mound | `item_waxweed.png` (moist green), `item_waxweed_dried.png` (dark red) |
| 1 | Carrot | seed mound, 2-leaf sprout, frond tuft + orange crown, big orange carrot + fronds | `item_carrot.png` |
| 2 | Strawberry | seed mound, 2-leaf sprout, leafy plant with white flower, ripe red berries | `item_strawberry.png` |
| 3 | Potato | seed-potato mound, 2-leaf sprout, bushy leaves, two golden potatoes | `item_potato.png` |
| 4 | Cabbage | seed mound, 2-leaf sprout, open rosette with centre bud, round pale head in ruffled leaves | `item_cabbage.png` |
Waxweed frames all read green and moist (the dried state is item-only, `item_waxweed_dried.png`,
the same bundle re-toned through a green -> dark-red palette remap). Suggested `stage_frames`
per crop: `[row*4, row*4+1, row*4+2, row*4+3]`, `sheet frame_size` 16x16, `sprite_tint` white
(no tint needed). Fix lists (cell coordinates 0-15 inside the frame): `tools/art/fixes/crop_*.json`
(`{"<stage>": {"x,y": "palette_name"}}`).

## assets/sprites/cinderkin.png (256x128, 32x32 frames, 8 columns x 4 rows) - Tiny class
Cinderkin (Critter + Fire), **v1d pipeline sheet** (user-approved 2026-11-28; replaces the v4
code-drawn sheet). Built by `python3 tools/art/build_cinderkin_sheet.py` from the approved A2
sprite (`cinderkin_overworld.png`) plus pipeline generations of the other poses; details, fix
lists and frame recipes in `docs/art/cinderkin_sheet_v1.md`. Grey kit, cream muzzle/chest, huge
amber eyes, big orange veined ears, small orange glider membranes, grey tail with a light tip.
**No fire on this sheet** (fire is only a defense, see `docs/creatures/cinderkin.md`). Idle-down
height 18 px.
- Same layout as `player_base.png`, unchanged from v4. Rows (direction): 0 = down, 1 = left,
  2 = right (pixel mirror of left), 3 = up.
- Columns: 0-3 = idle (0 look, 1 inhale, 2 ear flick, 3 blink + tail sway; the up row has a
  tail sway instead of the blink), 4-7 = walk (contact, passing, contact, passing: side view is a
  diagonal-pair trot with legs reaching 1-2 px fore/aft; front/back views alternate the stepping
  paw with a 1 px body sway; passing frames bob the body 1 px up).
- Frame index = row * 8 + col: idle down 0-3, walk down 4-7, idle left 8-11, walk left
  12-15, idle right 16-19, walk right 20-23, idle up 24-27, walk up 28-31.
- Suggested speeds: idle 6 fps, walk 8 fps, both looping.
- Feet sit on the bottom pixel row (y = 31). Origin/pivot at bottom-center (16, 32), i.e.
  AnimatedSprite2D offset (0, -16) with the node at the creature's feet. `cinderkin_frames.tres`
  is unchanged (same 32x32 frames and indices). Note: the single-sprite file
  `cinderkin_overworld.png` (A2) keeps the pipeline's 1 px foot margin (feet on y = 30); the
  sheets are the same art dropped 1 px. If A2 is ever used as a Sprite2D, use offset (0, -15).

## assets/sprites/cinderkin_actions.png (256x128, 32x32 frames, 8 columns x 4 rows)
Cinderkin action/state frames, **v1d pipeline sheet** (same builder). Same cell size, pivot
(16, 32) and offset (0, -16) as cinderkin.png; feet on y = 31 except mid-hop/glide frames
(glide frames 22-23 lowest pixel y = 30, startled hop frames 29-30 at y = 29/30). Palette:
cinderkin ramp + ember_yellow/ember_cream for flames and oil, fur_grey_light for smoke,
green_forest/green/green_grass for the Waxweed. **Only one facing is drawn per action; the other
horizontal facing is runtime `flip_h`.** Layout and indices unchanged from v4. Not wired into
`cinderkin_frames.tres` yet (Cody: add animations from this table).

| Row | Cols | Index | Animation | Facing | Frames | fps | Loop |
|-----|------|-------|-----------|--------|--------|-----|------|
| 0 | 0-7 | 0-7 | `defense`: 0 alarmed (ears up), 1 spines out (cold), 2 oil spray, 3 spark, 4 ignite, 5 flare, 6-7 burn loop | down / 3/4-left from frame 1 | 8 | 10 | play 0-7 once, then loop 6-7 (`defense_loop` = 6-7) |
| 1 | 0-3 | 8-11 | `burn` (spines aflame, flame flicker) | 3/4 left (right = flip_h) | 4 | 10 | yes |
| 1 | 4-7 | 12-15 | `calm_down`: flames die, smoke, smoke, settle (calm blink) | 3/4 left, last frame down | 4 | 8 | no |
| 2 | 0-3 | 16-19 | `climb` (tree trunk, from behind, diagonal paw pairs) | up | 4 | 8 | yes |
| 2 | 4-7 | 20-23 | `glide` (membranes spread, beat + float) | down (left/right reuse it, flip_h free) | 4 | 8 | yes |
| 3 | 0-3 | 24-27 | `eat` Wet Waxweed (happy closed eyes, chew bob) | down | 4 | 6 | yes |
| 3 | 4-7 | 28-31 | `startled` (ears up, hop 2 px, 1 px, land) | down | 4 | 10 | no |

## assets/portraits/cinderkin_portrait.png and cinderkin_portrait_defense.png (64x64 each)
Bust/face view, transparent background; frame it with the dialogue/UI box like the NPC portraits.
- `cinderkin_portrait.png` (default, calm): big glossy amber eyes, large veined ears with
  pinkish-orange insides, cream face and chest, dorsal stripe on the crown, folded tan membranes
  at the shoulders, faint waxy spine glints in the fur, holding a sprig of Wet Waxweed. No fire.
- `cinderkin_portrait_defense.png`: spines bristling out around the head with burning tips, ears
  pinned back, fierce brows, narrowed pupils, hissing mouth, oil droplets and embers.

## Items
- `assets/sprites/item_waxweed.png` / `item_wet_waxweed.png` (16x16, identical art): Wet Waxweed
  (moist green curly moss with dew), Cinderkin's favorite food. `item_wet_waxweed.png` is kept
  because `resources/items/wet_waxweed.tres` references it. `item_waxweed_dried.png`: the dried,
  dark-red, extremely flammable version.
- `item_carrot.png`, `item_strawberry.png`, `item_potato.png`, `item_cabbage.png` (16x16): the
  starter-crop harvests.
- All item icons are transparent; item icons use `item_<snake_name>.png`
  in `assets/sprites/` until there are enough items for an atlas.

## Godot integration status (Cody)
- farm_tiles.png -> `resources/farm_tileset.tres` (atlas source 0, tiles 0-18 and 24-55; empty 19-23
  skipped; `TILE_COUNT = 56` in `tools/godot/build_art_resources.gd`).
- Ground (`GroundLayer`): grass 0/1 bulk, 13/14/15 ~8% each, 2 and 16 ~2% (seeded).
- Plots (`resources/farm_tile_mapping.tres`): 3 dirt with 17/18 on ~30% of empty cells (stable per
  cell), 4 tilled, 5 watered.
- Fences and paths: `FarmDecor` (`scripts/farm/farm_decor.gd`, node `Farm/Decor`) places the
  autotiles by script, `base + mask` with N=1 E=2 S=4 W=8 (`FarmTileMapping.mask_for`). Layout
  (fence rectangles + gates, path rectangles) is data in `scenes/farm/farm.tscn`.
- player_base.png -> `resources/player_frames.tres`: `idle_<dir>` (cols 0-3, 4 fps) and
  `walk_<dir>` (cols 4-7, 8 fps), AnimatedSprite2D offset (0, -16), origin = feet.
- cinderkin.png -> `resources/monsters/cinderkin_frames.tres` (same names, idle 6 fps, walk 8 fps,
  32x32), set as `SpeciesData.sprite_frames`; the portrait is `SpeciesData.portrait`.
- crop_basic.png -> `resources/crops/placeholder_crop.tres` (`stage_frames` [0,1,2,3]); starter crops use it as a tinted fallback until `crops_starter.png` lands (`CropData.sheet_row` 0-4).
- tree_stages.png -> `TreeData.sprite_sheet` (32x48 frames, bottom-center on the cell).
- bed.png -> Sprite2D in `scenes/world/bed.tscn`, collision 16x32.
- Tool icons -> `ToolData.icon`; item_wet_waxweed.png -> `ItemData.icon` (other items still use a
  colored square).
- HUD: `hud_panel` (info panel), `bar_frame` + fills (health/stamina), `toolbar_frame` +
  `toolbar_slot(_selected)` (hotbar). `hud_icons.png` is not used yet.
- Regenerate the .tres files with `tools/godot/build_art_resources.gd` if a layout changes.

## assets/sprites/bed.png (16x32, single frame)
- Cozy single bed seen top-down: wooden headboard (rows 0-4), pillow (rows 6-12), turned-down
  sheet (13-15), red patchwork quilt (16-26), footboard (27-31). Fully fills 16x32.
- Size decision: 16x32 (one tile wide, two tall), matching the player frame.
- Anchor: top-left at a tile corner, covering 1x2 cells; or bottom-center (8, 32) if placed
  like the player. Current `scenes/world/bed.tscn` collision is 20x28; 16x32 is suggested.

## Tool icons (assets/sprites/item_*.png, 16x16 each, transparent, outlined)
| file | tool |
|------|------|
| item_pulaski.png | Pulaski: red head with axe blade (top-left) and adze/hoe blade (bottom-right), wood handle |
| item_sickle.png | sickle: crescent steel blade, short wood handle |
| item_pickaxe.png | pickaxe |
| item_watering_can.png | blue watering can with spout and rose |
Drawn with a 1px plum outline and at least a 0-1px transparent margin; center in a 16x16 slot.

## Map trees: assets/sprites/woodland_trees_{season}.png (192x80)
Grounded GROWN frames of the four Woodland tree sheets below (48x80 cells: oak, maple, birch, pine),
built by `tools/art/build_farm_map.py`; rects/shadows/trunks in `woodland_sprites.json`. Used for
scenic trees on the farm (`assets/maps/farm_ground.json`) and in biome rooms
(`BiomeLayout.tree_art = "woodland"`). See docs/art/GRASSLAND_BIOME.md.

## Woodland trees: assets/sprites/tree_{oak,pine,birch,maple}.png (240x320 each)
One sheet per species. Uniform 48x80 cells (3 tiles wide, 5 tall), 5 columns x 4 rows.
Frame index = row * 5 + col; cell top-left = (col * 48, row * 80).

| col | stage (`TreeData.Stage`) | drawn size, bottom-centered | notes |
|----:|-------|------|-------|
| 0 | SEED | 16x16 | species seed on a dirt mound: acorn, pine cone, birch catkin, maple samara |
| 1 | SEEDLING | 16x16 | sprout with species leaves; deciduous winter = bare stem |
| 2 | SAPLING | 24x40 | thin trunk + a real little crown of species foliage (oak round clumps, maple pointed clusters, birch drooping clusters on a white leaning stem, pine mini tiers); winter = bare twigs with buds and snow |
| 3 | GROWN | 48x80 | full tree using the whole cell (canopy ~44-48 wide, top at y 0-13) |
| 4 | STUMP | 24x24 max | ringed cut face with pith and crack, splintered rim, ridged bark, flared roots |

| row | season (`GameClock.Season`) | oak | pine | birch | maple |
|----:|------|-----|------|-------|-------|
| 0 | SPRING | fresh green, gold catkins, pale blossoms | evergreen, light new-growth tips | pale green, gold catkins | pale green, crimson flower clusters |
| 1 | SUMMER | deep green, acorns | evergreen, cones | green, weeping clusters | bright green, samaras |
| 2 | FALL | rust / orange / amber clumps + one lingering green, acorns, leaves on the ground | bronzed lit side | golden yellow + gold_dark, leaves on the ground | gradient: gold top, orange, red/crimson below, leaves on the ground |
| 3 | WINTER | heavy, crooked, WIDE low limbs, broad dome of twigs, snow on top of the limbs | snow-laden tiers | slender white trunk, arching white branches, curtains of weeping twigs | narrow upright vase/oval of thin ascending grey twigs, smaller crown |

Silhouettes: oak broad and round with a thick trunk, pine conical tiers, birch slender,
leaning and airy (white trunk), maple taller oval of pointed clusters on a straight grey trunk.

Construction (deterministic, `tools/art/gen_woodland_trees.py`):
- Canopies are many overlapping leaf masses drawn lower-first (upper masses in front), lit from
  the top-left with a 4-5 tone ramp, cast shadow under each mass, rim highlight, leaf-crescent
  texture inside each mass, small rim clumps that scallop the silhouette, gaps that show the
  limbs behind, and scattered edge leaves. Oak masses are rounded; maple masses are pointed
  leaf clusters (three hanging points and side points) in a rounded-triangular oval; birch
  clusters are teardrops hanging under arching branches; pine is drooping needle tiers with a
  lit upper rim, dark under-fringe and hanging cones.
- Trunks: bark shaded lit-left with wavy ridges and knots; oak thick and gnarled with root
  flare, maple straighter grey bark, birch white with varied black lenticels, chevron scars and
  a rough dark base, pine red-brown.
- Winter oak vs maple is checked side by side at 1x and 4x
  (`gen_woodland_trees.py --preview DIR` writes `trees_winter_compare.png`).

- Anchor = bottom-center (24, 80) of the cell. The trunk base / feet sit on y = 79, and the
  bottom row only uses x 16-31, so the base is exactly one tile. Put the anchor on the
  bottom-center of the tree's cell: frame top-left = cell bottom-center + (-24, -80).
- Sprite2D: `region_rect` = the cell, `centered = true`, `offset = (0, -40)`, position = cell
  bottom-center (same for every stage, so changing stage/season only changes the region).
- Collision suggestion: only the trunk tile (one 16x16 cell, or a ~10x6 rect at the base) is
  solid; seed and seedling no collision. The canopy is not solid.
- Draw trees in a y-sorted layer with the player (origin at the trunk base) so the player walks
  behind the canopy and in front of the trunk when below it. Optionally fade the canopy when
  the player is behind it.
- Outlines are colored: plum `outline` (0) on bark/branches, dark green on canopies,
  `stone_dark` (16) on birch bark, `canopy_deep` (41) on pine.

## assets/sprites/tree_stages.png (160x48, 32x48 frames, 5 columns x 1 row)
Legacy M1b placeholder tree, kept unchanged; use the Woodland tree sheets above for new work.
| frame | stage | visible pixels (x0,y0)-(x1,y1) in frame | footprint |
|------:|-------|--------------------------|-----------|
| 0 | seed (planted, dirt mound) | (11,43)-(21,48) | 1 cell |
| 1 | seedling | (9,37)-(21,48) | 1 cell |
| 2 | sapling | (8,17)-(24,48) | 1 cell wide, ~2 tall |
| 3 | grown | (1,0)-(31,48) | trunk on 1 cell; canopy ~2 cells wide, 3 tall |
| 4 | stump (after felling, for the 4 stump hits) | (9,40)-(23,48) | 1 cell |
- All frames share one size so a single region size works. Anchor = bottom-center (16, 48):
  put that point on the bottom-center of the tree's cell (frame top-left = cell bottom-center
  + (-16, -48)). Trunk/base sits in the bottom 16 rows, centered on x = 15-16.
- Sprite2D: `centered = true`, `offset = (0, -24)`, position = cell bottom-center.
- Draw trees y-sorted with the player so the canopy covers things behind it.

## UI (assets/ui/, wood-and-parchment, palette colors only)
Use NinePatchRect (or StyleBoxTexture) with nearest filtering. Edge strips are uniform along
their length, so `axis_stretch` STRETCH and TILE both work. Scale UI only by integers.

| file | size | 9-slice margins (L,T,R,B) | use |
|------|------|---------------------------|-----|
| hud_panel.png | 18x18 | 6,6,6,6 | panel for clock / date / gold; parchment center (`sand`); content padding 7px from the outer edge |
| toolbar_frame.png | 18x18 | 6,6,6,6 | hotbar background; dark recessed wood center (`brown`) |
| toolbar_slot.png | 20x20 | not sliced | slot: 2px frame, 16x16 item area at (2,2) |
| toolbar_slot_selected.png | 20x20 | not sliced | selected slot: red + yellow frame, same item area (2,2) |
| bar_frame.png | 32x10 | 3,3,3,3 | health/stamina bar frame; inner trough is 4px tall, starts at (3,3) |
| bar_fill_stamina.png | 4x4 | stretch/tile horizontally | stamina fill (green) for the trough |
| bar_fill_health.png | 4x4 | stretch/tile horizontally | health fill (red) |
| hud_icons.png | 32x8 (8x8 frames) | - | 0 health heart, 1 stamina bolt, 2 gold coin, 3 bond heart (pink) |

Hotbar layout used in the mock: width = 12 + 20*n + (n-1) (6px frame each side, 1px gaps),
height 32; slot i at (6 + 21*i, 6); item icon at slot + (2, 2).
For a TextureProgressBar: `texture_under`/`texture_over` = bar_frame (nine_patch_stretch,
margins 3), `texture_progress` = a fill, `texture_progress_offset` = (3, 3), and size the
fill to the 4px trough. The wood ring is: outline, bevel light/dark, mid wood, inner bevel,
dark inner edge; brass nail heads sit at (3,3) in each corner of the 18x18 frames.

## assets/tilesets/woodland_tiles.png (128x144, 16x16 tiles, 8 columns x 9 rows)
Woodland Assessment room. Index = row * 8 + col; atlas coords = (idx % 8, idx / 8).
Opaque ground tiles: 0-7, 26, 27, 34, 35, 38. Everything else is a transparent overlay.

| idx | name | notes |
|----:|------|-------|
| 0 | floor_a | forest floor (loam), seamless; bulk ground |
| 1 | floor_b | seamless variant (a moss speck, a pebble) |
| 2 | leaf_litter_a | seamless, 3 fallen leaves |
| 3 | leaf_litter_b | seamless, 4 fallen leaves |
| 4 | floor_twigs | seamless, forked twig + leaf + pebble |
| 5 | floor_pebbles | seamless, pebbles |
| 6 | floor_mossy | seamless, floor partly grown over with moss (moss stays off the edge pixels) |
| 7 | floor_sprouts | seamless, 4 small green sprouts |
| 8 | moss_patch_small | overlay, flat moss blob |
| 9 | moss_patch_large | overlay, larger moss blob |
| 10 | rock_small | overlay, outlined rock with contact shadow |
| 11 | rock_pair | overlay, two small rocks |
| 12 | rock_mossy | overlay, rock with a moss cap |
| 13 | mushrooms_red | overlay, two red-capped toadstools |
| 14 | mushrooms_brown | overlay, cluster of three brown mushrooms |
| 15 | fern | overlay, low fern |
| 16 | bush | overlay, round bush (fills the tile, bottom row = ground shadow) |
| 17 | bush_berries | overlay, bush with red berries |
| 18 | fern_tall | overlay, tall fern |
| 19 | stump | overlay, mossy cut stump |
| 20 | log_left | overlay, fallen log: cut end (rings) + bark; continues E |
| 21 | log_mid | overlay, bark, tiles horizontally (repeat for longer logs) |
| 22 | log_right | overlay, rounded broken end; log runs 20, 21..., 22 |
| 23 | log_short | overlay, a whole 1-tile log with a sprout |
| 24, 25 / 32, 33 | boulder_tl, boulder_tr / boulder_bl, boulder_br | overlay, 2x2 mossy boulder (32x32): TL at (x,y), TR (x+1,y), BL (x,y+1), BR (x+1,y+1) |
| 26, 27, 34, 35 | canopy_fill_00, _10, _01, _11 | opaque canopy, one 32x32 seamless block (see tree wall) |
| 28, 29 | canopy_bottom_a, _b | overlay, lower fringe of the far (top) tree wall + canopy shadow; a has a trunk top |
| 30, 31 | trunk_base_a, _b | overlay, the row under 28/29: a = trunk with roots, b = undergrowth fern; shadow fades out |
| 36, 37 | canopy_top_a, _b | overlay, sunlit upper rim of the near (bottom) tree wall |
| 38 | path_fill | opaque, packed forest-dirt path, seamless (interior texture of the path set) |
| 39 | leaf_pile | overlay, heap of autumn leaves |
| 40, 41 | canopy_left_0, _1 | overlay, left tree wall (foliage on the left, edge on the right) |
| 42, 43 | canopy_right_0, _1 | overlay, right tree wall |
| 44, 45 | canopy_corner_tl, _tr | overlay, where the top wall's fringe meets the left / right wall |
| 46, 47 | canopy_corner_bl, _br | overlay, where the bottom wall's rim meets the left / right wall |
| 48-63 | path autotile | `48 + mask`, overlay on the floor (see bitmask) |
| 64 | flowers | overlay, white wood anemones + bluebells |
| 65 | twig_pinecone | overlay, fallen branch and a pinecone |
| 66-71 | empty | reserved |

### Tree wall (canopy tiles 26-47)
All canopy tiles are cut from ONE seamless 32x32 canopy block, so each one has a block position
`(bx, by)`; **put a canopy tile only on a cell where `(x % 2, y % 2) == (bx, by)`** (any 2x2-aligned
grid works). Then fill, fringe, rim, side and corner tiles all join with no seams.

| tiles | (bx, by) | | tiles | (bx, by) |
|-------|----------|-|-------|----------|
| 26 fill_00 | (0,0) | | 36 top_a | (0,1) |
| 27 fill_10 | (1,0) | | 37 top_b | (1,1) |
| 34 fill_01 | (0,1) | | 40 left_0 / 41 left_1 | (1,0) / (1,1) |
| 35 fill_11 | (1,1) | | 42 right_0 / 43 right_1 | (0,0) / (0,1) |
| 28 bottom_a | (0,0) | | 44 corner_tl / 45 corner_tr | (1,0) / (0,0) |
| 29 bottom_b | (1,0) | | 46 corner_bl / 47 corner_br | (1,1) / (0,1) |

- Far (top) wall: canopy fill rows, then a row of 28/29 (a at even x, b at odd x) on top of the
  floor, then a row of 30/31 under it (30 under 28, 31 under 29). Trunks repeat every 32 px with
  ferns between.
- Near (bottom) wall: a row of 36/37 (even/odd x) on the floor, canopy fill below it.
- Side walls: a column of 40/41 (left; must be on an odd x) or 42/43 (right; even x), with fill
  beyond. Corners 44-47 go where those runs meet. All wall overlays draw above the floor.
- The canopy is drawn top-down, not y-sorted: put the near (bottom) wall on a layer above
  actors if creatures should walk "under" it; the background PNG below is flat.

### Path autotile (48-63)
Same 4-bit order as the farm sets: `N = 1, E = 2, S = 4, W = 8`, `tile = 48 + mask` of the
orthogonal path neighbors (mask 0 = lone pad, 5 = vertical, 10 = horizontal, 15 = cross; full
table under farm_tiles). Packed dirt (38 inside), brown lips, a `loam_dark` rim outside and a
couple of drifted leaves; transparent outside the path so it sits on any floor tile. Corners
fill only when both adjacent sides connect.

Ground mix used in the room: 0 ~40%, 1 ~24%, 2 ~12%, 3 ~6%, 4/5/6/7 ~4-5% each, then overlays
(moss patches, rocks, ferns, mushrooms, flowers) at roughly one per 25 cells.

## assets/backgrounds/woodland_room.png (640x360, opaque)
Ready-made background for `scenes/world/assessment_room.tscn`, composed only from
woodland_tiles (grid 40x23 at 16 px, bottom row cut to 8 px; nothing hand-placed off-grid).
The GDD gives no room size, so it matches the room's existing draw area: the 640x360 viewport
with `room_rect` = (24, 56, 592, 280) from `resources/assessment/woodland.tres`.
- Draw at (0, 0) (Sprite2D `centered = false` or a TextureRect) under everything else.
- Tree wall: canopy rows 0-1, fringe row 2, trunks row 3 (y 48-64, so trunk feet sit at the
  room_rect top y = 56); left wall columns 0-1 (x 0-32), right wall columns 38-39 (x 608-640); near wall from row 21 (y 336).
- Path from the exit (48, 320) along y ~320 to the spawn (320, 300), with a spur north-east
  to (392, 232); it continues under the near canopy at x 48-64 as the way out.
- Props (logs, boulder at (544, 128) 32x32, bushes, ferns, stump) are decoration only, kept
  near the walls; there is no collision. The middle of the room stays open for wandering.
- Regenerate rather than edit; `room_layers()` in the generator holds the layout.

## assets/sprites/trap_basic.png (64x16, 16x16 frames, 4 columns x 1 row)
Basic Woodland trap: a slatted wooden crate with a prop stick, same wood colors and plum outline
as the fence/bed. **16x16**: it stays readable at 16 (crate, slats, stick, bait all read) and
matches an item/tile; 32x32 would make it as big as a creature.

| frame | state | look |
|------:|-------|------|
| 0 | idle | crate resting closed, prop stick lying in front (inventory / not yet set) |
| 1 | set | crate propped up on the stick, bait (red berry lump) visible underneath |
| 2 | shaking | snapped shut, amber eyes peering through the slats, jiggle marks; also shake the node 1 px left/right while `shake_seconds` runs |
| 3 | knocked_over | crate tipped toward the viewer, empty and dark inside, stick and dust scattered (bait gone) |

- Anchor: ground contact at pixel (8, 13) in every frame. Sprite2D `centered = true`,
  `offset = (0, -5)`, node at the trap position. Footprint about 14x11 px (one tile).
- Visible bounds: idle (1,2)-(15,16), set (1,0)-(15,15), shaking (0,2)-(16,14), knocked (0,2)-(16,16).

## assets/sprites/item_bait.png (16x16)
Bait: a tied cloth pouch with berries peeking out and a little sparkle. The GDD names no
specific bait item (crops or crops turned into biome bait), so this is the generic basic bait
icon. Visible (2,0)-(14,15); centered in the 16x16 slot like the other item icons.

## Woodland creatures (slice 3): moss_bun, blue_jay, bramble_cub
Three more Woodland creatures in the **Cinderkin layout**. The docs name only Crow and Blue Jay
as Woodland birds, so the bird is the existing `blue_jay` species. The Critter and the Beast
are ART proposals (`docs/creatures/moss_bun.md`, `docs/creatures/bramble_cub.md`); Ledan may
rename them. No palette colors were added (indices 0-41 only).

| species | family | sheet (size class) | portrait (64x64) | look / color identity |
|---------|--------|-----------------|------------------|-----------------------|
| moss_bun | Critter | assets/sprites/moss_bun.png (Small, 256x128) | assets/portraits/moss_bun_portrait.png | small lop-eared rabbit: fawn `tan`/`sand` fur, cream belly, moss cap with a sprout, moss ear tips (green on fawn) |
| blue_jay | Bird | assets/sprites/blue_jay.png (Medium, 256x128) | assets/portraits/blue_jay_portrait.png | round crested songbird: `blue` family, white face and belly, black necklace, barred wings/tail (blue on white) |
| bramble_cub | Beast | assets/sprites/bramble_cub.png (Large, 512x256) | assets/portraits/bramble_cub_portrait.png | chunky bear cub on all fours: `brown_mid` fur, tan muzzle, cream chest crescent, bramble crown with red berries (brown + red/green) |

- 8 columns x 4 rows of 32x32 frames (moss_bun, blue_jay) or **64x64 frames (bramble_cub,
  Large)**. Rows: 0 = down, 1 = left, 2 = right (pixel mirror of
  left), 3 = up. Columns 0-3 = idle, 4-7 = walk/move. Frame index = row * 8 + col (idle down
  0-3, walk down 4-7, idle left 8-11, walk left 12-15, idle right 16-19, walk right 20-23,
  idle up 24-27, walk up 28-31), the same as cinderkin.png.
- Speeds: idle 6 fps, walk 8 fps, both looping.
- Pivot bottom-center (16, 32) for 32x32 cells, (32, 64) for bramble_cub's 64x64 cells:
  AnimatedSprite2D `centered = true`, `offset = (0, -16)` / `(0, -32)`, with the node at the
  creature's feet. Grounded frames stand on the last row (y = 31 / y = 63).
- Idle: 1 px breathing dip on frames 3-4 (bob 0,0,1,1), plus a blink (bun/cub frame 4, jay
  frame 3), the bun's nose twitch, the jay's crest sway and tail flick, and the cub's ear flick.
- Walk:
  - **moss_bun hops**: crouch, then a push-off (feet stretched, 2 px up), airborne
    (tucked, 3 px up), and landing (1 px up). The feet leave y = 31 on cols 5-7 by design.
  - **blue_jay hop-flutters**: crouch, then wings out (2 px up), wings raised (3 px up), and
    wings out on landing (1 px up). Legs tuck in the air. There is no flight row; it was skipped
    to keep the 256x128 layout (a row 4 could be appended later without moving indices).
  - **bramble_cub lumbers**: alternating strides (front paw lifts 3 px in down/up; legs scissor
    4 px in the side view) with a 1 px body dip on the passing frames. Feet stay on y = 63.
- Size feel: see "Creature size classes". The bun is about 16 px (one tile), the jay about
  24-26 px with its crest (farmer height is 27), the cub about 48x50 px (3 tiles wide). All
  share the bottom-centre pivot, so they line up on the same ground line.
- Portraits: bust/face, transparent background, same palette and lighting as
  cinderkin_portrait.png.

## assets/tilesets/pasture_tiles.png (128x48, 16x16 tiles, 8 columns x 3 rows)
Livestock fence for the pasture. It uses the same autotile rule as the farm fence: tile = 0 + mask,
with N=1, E=2, S=4, W=8 (a neighbour counts if it is a fence **or a gate** cell). It looks
different from the brown farm fence (farm_tiles 24-39) on purpose:
- The rails are white-washed (white_warm/stone_pale) with a cool `stone_dark` outline.
- Two wide plank rails sit higher (rows 2-11, the farm fence uses 4-12).
- The posts are taller, run rows 0-14, and have pointed caps.

| Index | Tile | Notes |
|---|---|---|
| 0-15 | pasture fence, mask 0-15 | Same layout as the farm fence table above. Post centred at x 5-10. Rails reach x=0 / x=15 for W / E, and the vertical rail (x 6-9) reaches y=0 / y=15 for N / S. |
| 16 | gate_h_closed | Gate in a horizontal (E-W) run. It joins rails at both edges, and has stiles, a diagonal brace and a latch on the right. |
| 17 | gate_h_open | The same gate swung open toward the viewer on its west hinge. The panel is at x 0-4 and the rest of the cell is passable. |
| 18 | gate_v_closed | Gate in a vertical (N-S) run, seen edge-on as a plank column with cross boards. |
| 19 | gate_v_open | The N-S gate swung east on its north hinge. The panel lies along the top of the cell and the passage below is clear. |
| 20 | water_trough | Wooden trough with water, props layer. |
| 21 | hay_bale | Props layer. |
| 22 | feed_trough | Trough with carrots, tomatoes and greens, props layer. |
| 23 | (empty) | Reserved. |

- Gates are natural wood (tan/brown_light/brown_mid, brown_dark outline) so they stand out from
  the white fence. Each gate is 1 tile wide, and you open or close it by swapping 16<->17 or 18<->19.
- Everything except the props is transparent. Put it on an overlay layer above grass, like the farm fence.

## assets/sprites/habitat_woodland*.png (64x64 each, 4x4 tiles)
The GDD only says that a habitat holds 12 monsters and is built with Rowan. It gives no size,
so this is the 4x4-tile (64x64) default.
- **Footprint/anchor:** top-left on a tile corner, covering 4x4 cells. Bottom-centre = (32, 64)
  if you prefer a bottom-centre pivot.
- **Gate opening:** bottom side, x 24-39 (straddles cells 1 and 2 of the bottom row), with gate
  posts at x 18-23 and 40-45. It has no swinging gate. The interaction point is (32, 64).
- **Fence:** a mossy split-rail ring. The back rail is at y 3-6 and the side rails are at
  x 1-4 / 59-62. The front rail is at y 56-59. The fence is collision except at the gate opening.
- **Contents:**
  - leaf-litter and moss ground (woodland_tiles 0-9)
  - a round oak (back-left) and a small pine (back-right)
  - a stone-rimmed pond (water spot, x 34-57 y 26-41)
  - a mossy rock, mushrooms, ferns and a short log
  - a bowl of berries by the gate (feeding spot)

| File | Contents | Use |
|---|---|---|
| `habitat_woodland.png` | Full composite (ground + objects) | Quick placement. |
| `habitat_woodland_ground.png` | Opaque ground: floor, moss, pond | **More useful in-game.** Draw it below actors. |
| `habitat_woodland_objects.png` | Transparent: fence, trees, rocks, log, props | Draw above the ground. Y-sort it (or split at y 40) so monsters can walk behind the trees. |

- Size note: Cody's placeholder habitat (feature/slice4-nursery farm.tscn) is bigger, with an area
  of 144x48 inside a 176x80 pen. For plots larger than 4x4, use woodland_tiles ground with the
  pasture or farm fence autotiles, or tile/stretch this plot's ground. Never scale the sprite.

## assets/sprites/barn_stages.png (400x80, 80x80 frames, 5 columns x 1 row)
**Five frames, not four.** The GDD says the barn "starts with 20 stalls and can be upgraded
four times, for a maximum of 100 monsters". barn.tres also says capacity 20, step 20, max 4.
That makes 5 visual states, so **frame index = PlayerState.barn_upgrades (0-4)**. The GDD gives
no upgrade names, footprint or costs (costs are still open), so the names below are only
descriptive.

| Frame | barn_upgrades | Stalls | Look | Drawn x | Top y |
|---|---|---|---|---|---|
| 0 | 0 | 20 | Old shed-barn: faded red, patched planks, plank door with Z brace, wood shingles | 16-63 | 28 |
| 1 | 1 | 40 | Repainted red, white corner boards and fascia, white-X double doors, lantern | 12-67 | 20 |
| 2 | 2 | 60 | + hay loft door in the gable, + lean-to wing on the left (window) | 1-67 | 20 |
| 3 | 3 | 80 | Bigger body, slate roof, stone foundation, two windows, hay hoist, bigger loft | 0-71 | 12 |
| 4 | 4 | 100 | + silo on the right, rooster weathervane, flower boxes, fresh paint highlights | 0-79 | 7 |

- **Anchor:** bottom-centre (40, 80). Every frame stands on y = 79, so stages swap in place.
- **Door:**
  - It is always centred on x = 40 with its sill on y = 79.
  - Frame 0 door rect: (34, 66, 12x14). Frames 1-4: (32, 62, 16x18).
  - The entrance cell is tile column 2 of the bottom tile row (pixels 32-47 x 64-79). The
    player enters from the cell below it.
- **Suggested collision:**
  - Use the bottom 2 tile rows (y 48-79) across the walls of each frame:
    - frame 0: cells 1-3
    - frame 1: cells 1-3
    - frame 2: cells 0-3
    - frames 3-4: cells 0-4
  - Leave the door cell as the trigger.
  - The roof above y 48 is drawn over the ground behind it (draw the barn y-sorted, or above actors there).
- Cody's placeholder barn (feature/slice4-nursery) is a 64x72 area at (280,24) with the gate
  at (32,84). The 80x80 frame fits it with its bottom-centre at (32, 72) + 8 px of overhang
  on each side.

## Creature size classes
Every creature has a size class (user ruling). The class sets how big the creature is drawn and
which cell size its sheet uses. Every sheet keeps the Cinderkin layout (rows down/left/right/up,
right = pixel mirror of left; cols 0-3 idle, 4-7 walk; frame index = row * 8 + col) and a
bottom-centre pivot with the feet on the cell's last row. Nothing is resampled: each class is
redrawn at its size, and all classes share the same 1x pixel scale as tiles and the player.

| class | drawn size (head + body) | tiles | cell | sheet | pivot (anchor) | Sprite2D / AnimatedSprite2D offset | examples |
|-------|--------------------------|-------|------|-------|----------------|-----------------------------------|----------|
| Tiny | ~8-12 px (ears/crest/tail may extend) | half a tile | 32x32 | 256x128 | (16, 32) | (0, -16) | cinderkin |
| Small | ~16 px | one tile | 32x32 | 256x128 | (16, 32) | (0, -16) | moss_bun |
| Medium | ~24-32 px (farmer height; birds sit at the low end) | 1.5-2 tiles | 32x32 | 256x128 | (16, 32) | (0, -16) | blue_jay |
| Large | ~48 px+ | 2-3 tiles | 64x64 | 512x256 | (32, 64) | (0, -32) | bramble_cub |

- Measured idle-down heights (visible pixels, extras included): cinderkin 18 (v1d), moss_bun 16,
  blue_jay 26, bramble_cub 50. The player frame is 16x32 with a 27 px tall farmer.
- Godot: `centered = true`, node at the creature's feet; 32-cell offset (0, -16), 64-cell
  offset (0, -32). For SpriteFrames, build Large sheets with a 64x64 frame size
  (`build_art_resources.gd` currently builds only cinderkin_frames.tres at 32x32).
- Collision/footprint: Tiny and Small fit one tile; Medium about one tile at the feet; Large
  about 2x1.5 tiles at the feet (the cub's paws span x 13-51 of its 64 cell).
- **Recommendation for Cody:** add a `size_class` field to `SpeciesData`
  (`enum SizeClass { TINY, SMALL, MEDIUM, LARGE }`), and derive the frame size (32 or 64), the
  sprite offset ((0, -16) or (0, -32)) and the default collision/footprint from it, so new
  species only need the sheet and the class. Current values: cinderkin TINY, moss_bun SMALL,
  blue_jay MEDIUM, bramble_cub LARGE.
- Tests: `tests/test_art.gd` `CREATURE_SIZES` checks each sheet's cell size and idle-down
  height range and that the classes stay ordered.

## Coming later
- New creatures pick a size class first (above), then follow the Cinderkin sheet layout
  (direction rows, 4 idle + 4 walk columns), transparent PNG sheets in `assets/sprites/`.
- NPC portraits 64x64 in `assets/portraits/`. Still to come: inventory panel and clock face art
  (the HUD panel above holds the clock text for now).
