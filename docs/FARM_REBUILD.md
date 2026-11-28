# Farm rebuild

Plan for a redesigned, bigger farm on the grassland biome look, with a pond and
expansion zones that unlock later. User rulings (2026-11-28): redesign both the
layout and the graphics; grassland look with a pond; bigger farm, areas that
unlock later. Follow-up rulings (same day): house is exterior only, sleep at
the door; habitat layout is on hold (keep only the existing starting Woodland
pen); Prize Land's tournament id stays unset; shipping bin only, no farm shop.
This document is the brief for ART (`art/farm-rebuild`) and Cody
(`feature/farm-rebuild`). Numbers that are still open live in config `.tres`
files, never in scripts.

The current farm (`scenes/farm/farm.tscn`) is one 40×23-tile screen (640×368 px)
on the Milestone 1 `farm_tiles.png` atlas. There is no house (only an outdoor
bed), no `Camera2D` (the player is clamped with `world_bounds`), and fences do
not block movement. Crop soil is a 12×8 `FarmGrid` at (224, 144). The Woodland
habitat, pasture, barn, nursery and a placeholder `ShopCounter` are already
placed; the Assessment is a temporary farm portal (the GDD Assessment happens
at the Association before the farm exists). The rebuild removes the farm shop;
the starting Woodland pen stays, relocated into the new yard.

## 1. Size and layout

**Map size: 80×48 tiles (1280×768 px).** Two viewports wide, a little over two
tall (viewport is 640×360, 16 px tiles). At the placeholder walk speed (80 px/s)
a full crossing is about 16s, short enough to stay cozy. The starting yard is
the southwest 40×24 block: one screen, compact and readable. The other three
quadrants are locked until the player unlocks them.

```
                 x 0                    40                    80
            y  0 +-----------------------+-----------------------+
                 | ZONE A  North Field   | ZONE D  Prize Land    |
                 | tool-cleared          | tournament-locked     |
                 | extra crops, orchard  | fields, pasture,      |
                 |                       | scenery (habitat TBD) |
           y 24  +-----------------------+-----------------------+
                 | START YARD  (open)    | ZONE B  East Meadow   |
                 | house, pond, crops,   | bought with gold      |
                 | barn, nursery,        | extra pasture and     |
                 | woodland pen, pasture,| fields (habitat TBD)  |
                 | shipping, south exit  |                       |
           y 48  +-----------------------+-----------------------+
```

West of the start yard is the map edge (tree line). South of it is the road
to the village / world map, not another field.

### Starting yard (tiles x 0–39, y 24–47)

One character is one tile. The camera should be able to frame this block as a
single readable scene (house and pond as landmarks, field in the middle,
creature homes on the east).

```
             1         2         3
   0123456789012345678901234567890123456789
24 FFFFFF====FFFFFFFFFFFFFFFFFFFFFF====FFFF
25 F..HHHHHHHH....BBBBB.NNNNN.............F
26 F..HHHHHHHH....BBBBB.NNNNN.............F
27 F..HHHHHHHH....BBBBB.NNNNN....TT.......F
28 F..HHHHHHHH....BBBBB.NNNNN.............F
29 F..HHHHHHHH....BB=BB.NN=NN.............F
30 F.....HH=======================........F
31 F..........=======.FCCCCCCCCCCCCF......F
32 F..........=======.FCCCCCCCCCCCCF.WWWWWW
33 F...~~~~~~~~=======FCCCCCCCCCCCCF.WWWWWW
34 F...~~~~~~~~=======FCCCCCCCCCCCCF.WWWWWW
35 F...~~~~~~~~=======C=CCCCCCCCCCCF.WWWWWW
36 F...~~~~~~~~=======FCCCCCCCCCCCCF.WWWWWW
37 F....~~~~~~.=======FCCCCCCCCCCCCF.WWWWWW
38 F.........T.=======FCCCCCCCCCCCCF.WW=WWW
39 F.........T.=======FCCCCCCCCCCCCF......G
40 F...........=======................PPPPG
41 F...........=======.S..............PPPPP
42 F...........=======................PPPPP
43 F...TT......=======................PPPPP
44 F...........=======................PPPPP
45 F...........=======................PP=PP
46 F...........=======....................F
47 FFFFFFFFFFFF====X=======FFFFFFFFFFFFFFFF
```

| Glyph | Meaning |
|-------|---------|
| `.` | meadow |
| `=` | path / packed-earth road |
| `~` | pond (sand shore + water, grassland prefab) |
| `C` | starting crop field (12×8 tillable, fenced) |
| `H` | house (8×6, door south; exterior only this pass, sleep at the door) |
| `B` | barn (5×5 / 80×80, door south) |
| `N` | nursery (5×4, door south) |
| `W` | existing starting Woodland habitat/pen (current code, relocated; habitat layout is on hold) |
| `P` | pasture |
| `S` | shipping bin (crop selling; no shop on the farm) |
| `T` | farm tree — oak, pine, birch or maple from the earlier species sheets (see Trees below). Two sit on the field's west side so Wet Waxweed can be planted |
| `F` | fence |
| `G` | gate (north to Zone A, east to Zone B) |
| `X` | exit to the village / world map (Assessment portal stays beside it for now) |

The `W` cells are only the existing starting Woodland habitat/pen, moved into
the start yard, still using the current `MonsterPen` / habitat code. Do not
design new habitat plots or a forest-pocket layout in this pass; habitat
layout is on hold (see below).

### Trees

Farming is as important as breeding, so trees on the farm are a first-class
farm verb, not just scenery. The farm uses **our earlier trees**, not the
newer forest / grassland biome tree sheets (`forest_trees_*.png`,
`grassland_trees_*.png`, including the grassland apple tree).

- **Placed and scenic trees** (yard, tree line, Zone A orchard, around the
  existing Woodland pen, and any biome room that should match the farm):
  `assets/sprites/tree_oak.png`, `tree_pine.png`, `tree_birch.png`,
  `tree_maple.png` (commits `2a06f56` / `56afd80`). Each sheet is 240×320,
  48×80 cells, five stage columns (seed, seedling, sapling, grown, stump) by
  four season rows, anchor bottom-center (24, 80). See `assets/ART_NOTES.md`.
- **Planted and chopped FarmGrid trees** keep
  `assets/sprites/tree_stages.png` (commit `ebe6557`, 160×48, 32×48 frames,
  five stages). That is the sheet already wired on `placeholder_tree.tres`.

The start-yard `T` cells are a mix of grown oak, pine, birch and maple (two
west of the field for Waxweed, two near the nursery, two in the southwest
meadow). Map-edge tree lines and the North Field orchard use the same four
species. Grown trees are choppable; the player can also plant new ones, which
grow and chop through `tree_stages.png`.

### Expansion zones

| Zone | Tiles | Unlock | After it opens |
|------|-------|--------|----------------|
| **Start** | (0,24)–(40,48) | Open on day 1 | House, pond, 12×8 field, barn, nursery, existing Woodland pen, pasture, shipping bin, south exit |
| **A North Field** | (0,0)–(40,24) | Tools: clear the overgrown gate, then debris tile by tile (sickle / pickaxe / Pulaski, existing obstacle and tree rules) | Extra crop rects and a small orchard |
| **B East Meadow** | (40,24)–(80,48) | Bought with gold (amount in the zone `.tres`) | Extra pasture, fields, and scenery. Habitat use TBD |
| **D Prize Land** | (40,0)–(80,24) | Win a story-gating tournament (`unlock_tournament_id` in the zone `.tres`, left unset) | Extra fields, pasture, and scenery. Habitat use TBD |

### Habitats on hold

The user may change how habitats work, so this rebuild does **not** add
Meadowlands, Marsh, or Lake-and-Coast plots, and does not reserve habitat
building sites in Zones B or D. Those zones are generic expansion land
(pasture, fields, scenery) until habitats are redesigned.

Keep the **existing starting Woodland habitat/pen** as it currently works in
code (`MonsterPen` starting-habitat kind, capacity and care rules unchanged).
Only its position moves, into the start yard at `W`. Do not add other habitat
pens, and do not spend ART or Cody time on a new habitat layout this pass.

Earlier rulings in `docs/DECISIONS.md` (farm starts with the first monster's
habitat built; base habitats are buildable with materials; tournament wins
can give upgrades and new areas) still stand as design, but they are out of
scope here.

## 2. Unlock data and locked look

A `FarmLayout` resource (`resources/farm/farm_layout.tres`) holds map size,
the grassland `BiomeLayout` rows, tillable rects per zone, and a list of
`FarmZone` resources (`resources/farm/zones/*.tres`). A `FarmZone` has:

- `id`, `display_name`, `rect` (tiles)
- `starts_unlocked` (only `start` is true)
- `unlock_kind`: `clear` / `buy` / `tournament`
- `unlock_cost` (gold; 0 if not bought)
- `unlock_materials` (item id → amount; 0/empty if not used)
- `unlock_tournament_id` (empty until tournaments are designed)
- `locked_look`: `overgrowth` / `fence` / `gate`
- `tillable_rects` (added to the farm grid when the zone is open and the cells are clear)

No prices, hits, or tournament names are hard-coded.

**How locked areas look:**

- **Zone A** is visible and almost walkable, in the Stardew sense. The north
  gates are blocked by debris (brambles, logs, rocks, tall grass). Once those
  cells are cleared, the player can enter and clear the rest. Uncleared cells
  are not tillable. Use grassland tall-grass blobs plus debris props.
- **Zone B** is visible over a closed fence and gate: a wild meadow the
  player cannot walk into. Buying the zone opens the gate; the meadow can
  still have light debris to clear.
- **Zone D** is visible over a sturdier locked gate (a banner or ribbon is
  enough to mark it as a prize). The land behind can look a little wilder.
  Winning the tournament opens the gate. Which tournament that is stays
  unset in the zone data until story-gate tournaments are decided.

Unlocked zone ids are saved. A debug key can unlock every zone.

## 3. ART task list (`art/farm-rebuild`)

Reuse the grassland sheets as the farm's ground: meadow, tall grass, pond,
packed-earth road, and calm props, four seasons, same layout swap as the
forest room. Trees are the earlier species sheets, not the biome apple /
round / pine sprites (see Trees above, and the tree item below). Palette, 16 px tiles, binary alpha, nearest, bottom-center
anchors, and the blob mask (`N=1 NE=2 E=4 SE=8 S=16 SW=32 W=64 NW=128`) stay
as in `docs/art/GRASSLAND_BIOME.md`, `docs/art/STYLE_PROMPT.md`,
`docs/CREATURE_SPEC.md`, and `assets/ART_NOTES.md`. Do not hand-edit PNGs.

Farm-specific art that does **not** exist yet, in suggested order:

**Wave 1 (blocks the new look):**

1. **Tilled soil** — 47-tile blob autotile over meadow (same idea as the pond
   set). Rectangular fields can stay straight; the blob is so edges sit on
   meadow instead of hard-cutting it. 16×16 tiles.
2. **Watered soil** — the same layout, darker / wetter (today's 4↔5 swap).
   Optional light season tints (winter frost); seams and rects must not change.
3. **Farm paths** — 16-tile 4-bit autotile (`N=1 E=2 S=4 W=8`, same as today's
   path 40–55) that sits on meadow with a grass rim. Use the existing grassland
   packed-earth road for the south exit road only.
4. **Farm fences and gates** — 16-tile 4-bit autotile plus open/closed H and V
   gates, 16×16, four seasons (snow caps in winter). This also replaces
   `pasture_tiles.png` if the pasture keeps a distinct rail (white-washed vs
   brown); if so, one extra fence set, same mask and gate frames.
5. **House** — 128×96 (8×6 tiles), four seasons (snow on the roof, spring
   boxes). Door on the south. Anchor bottom-center (64, 96). Collision on the
   walls; the door cell is the sleep trigger (the current 16×32 bed can be
   the mat). Exterior only; no interior this pass.
6. **Shipping bin** — 32×32, bottom-center anchor, four seasons if the lid or
   snow cap changes.
7. **Locked-area debris** — bramble / log piles (16×16 and 32×16), a broken
   or overgrown gate, a closed buy-gate, a sturdier prize-gate. Tall grass
   already exists in the grassland set.

**Wave 2 (buildings and pond dressing):**

8. **Barn redone** at the new grassland detail, still **five** 80×80 frames
   (base + four upgrades, `barn_upgrades` 0–4), four seasons, same
   bottom-center (40, 80) and south door as `assets/ART_NOTES.md`.
9. **Nursery** — 80×64 (5×4 tiles), four seasons, door south, anchor (40, 64).
   No art exists today (placeholder rect).
10. **Pond-side props** — reeds, lily pads, a small dock (32×16 or 48×16), a
    bench or sitting stump. Bottom-center anchors; contact shadows as in the
    grassland / forest props.
11. **Exit signpost** (16×32) at `X`. The Assessment portal can keep using
    the still-missing exit-stone art from the biome roadmap.
12. **Keep the earlier trees.** Do not redesign `tree_oak.png`,
    `tree_pine.png`, `tree_birch.png`, `tree_maple.png`, or
    `tree_stages.png`. Palette or shading touch-ups only, so the trunks and
    contact shadows sit cleanly on the new grassland meadow (and forest-pocket
    ground). Then either pack those species into the grassland / forest biome
    sprite sheets (same rects, seasons, and anchors as `ART_NOTES.md`), or
    leave the files where they are and have Cody point `BiomeMap` at them.
    The newer `forest_trees_*.png` and `grassland_trees_*.png` sheets stay
    out of the farm.

**Reuse, do not redo unless it no longer fits:** grassland ground and calm
props, multiply tree shadows, the earlier tree sheets above, and the
existing Woodland habitat sprites as they already are (starting pen only).
No new habitat plots, farm shop, or Marsh / Lake-and-Coast ground this pass.

Crops, tools, the player, and creatures are unchanged by this brief.

## 4. Cody task list (`feature/farm-rebuild`)

1. **Paint the farm with BiomeMap layers.** Extend `BiomeLayout` / `BiomeMap`
   (or a thin `FarmMap` on top) for grassland characters: `.` meadow, `=`
   road, `T` tall grass, and `~` pond. Layers bottom to top: packed-earth
   ground period, meadow, tall grass, pond, forest/blend, then y-sorted props
   and trees. `art = "grassland"`. The current painter only understands
   forest `g` / `.` / `s`. **Trees:** do not place `forest_trees_*` or
   `grassland_trees_*` (apple / tree_round / biome pine) on the farm. Place
   the earlier oak, pine, birch and maple sheets (`tree_oak.png` and
   siblings, grown frame, season row from the clock). Either load those
   sheets directly from `BiomeMap` / `FarmMap`, or use them from the biome
   sprite sheets if ART packs them in (ART task 12). Keep the existing
   multiply shadows under the trunks if the foot anchors match; otherwise
   use the contact shadow already in the species cells.
2. **Farm grid as an overlay**, not a single 12×8 node in the middle of the
   screen. Soil is a TileMapLayer using the new tilled/watered blob, drawn on
   meadow. Tillable cells come from the layout's field rects in unlocked,
   cleared zones. Tool, crop, tree and obstacle rules stay. Starting
   scenic trees in the new yard are oak / pine / birch / maple (including
   the two by the field for Waxweed). Planted and chopped FarmGrid trees
   keep `tree_stages.png` via `TreeData` (`placeholder_tree.tres`).
3. **Camera.** Add a `Camera2D` that follows the player. Limits are the full
   map (0,0)–(1280,768) so locked land can peek at the edges. Pixel-snapped,
   no (or very little) drag. Replace `Player.world_bounds` (today
   `Rect2(8, 32, 624, 320)`) with the new map, plus a small margin.
4. **Collision and y-sort.** Enable y-sort on the farm (buildings, trees,
   player, wandering monsters). Collision on pond water, building walls,
   fences (they do not block today), tree trunks, and locked-zone gates.
   Keep interact spots on doors and gates.
5. **Unlock system** from the `FarmZone` resources above. Clear-kind zones
   open when the gate debris is gone; buy-kind spend gold and open the gate;
   tournament-kind listens for a later tournament signal (stub the hook;
   `unlock_tournament_id` stays empty until that ruling). Save
   `unlocked_zones`. Do not add habitat-plot unlock or build flows; habitat
   layout is on hold.
6. **Move entities** to the start-yard positions: house/bed wake point (sleep
   at the south door; no house interior), barn, nursery, the existing
   Woodland habitat/pen at `W` (current code, just relocated), pasture,
   shipping bin, and the south exit / Assessment door.

   **No farm shop.** Remove or hide `ShopCounter` from the farm. The shipping
   bin takes over crop selling (today's shop instant-sell can move onto the
   bin). Seed buying moves to the village later. Until then, do not leave a
   shop building on the farm; keep a debug key or a hidden stub that still
   opens `ShopUI` so seeds can be bought in tests and playtests. Flag that
   stub in `PLACEHOLDERS.md`.
7. **Save migration.** Bump `SaveManager.SAVE_VERSION` to 2. Keep clock and
   `PlayerState` (inventory, gold, monsters, built habitats, bonds). Do **not**
   try to remap the old 12×8 plots onto the new field: drop crop / tree /
   obstacle cells, apply the new starting layout, and leave only `start`
   unlocked. Mention this in `PLACEHOLDERS.md`.
8. **Tests.** Update `test_farm` (grid / field rects, no hard-coded 12×8
   assumption where the layout is now data), `test_save` (v1 → v2 migration:
   monsters and inventory survive, plots reset), new unlock tests, a
   grassland farm layout size check (80×48), and art tests for the new
   sheets when they land. Keep `tests/run_all.sh /home/box/bin/godot` green.

Until Wave 1 art lands, the farm can already run on grassland meadow, pond,
the earlier oak / pine / birch / maple trees, `tree_stages.png` for planted
trees, and placeholder rects for the new buildings, with the camera and
zones in place.

## 5. Branches and order

| Branch | Owner | What |
|--------|-------|------|
| `docs/farm-rebuild` | Ledan | This plan and the roadmap note. Do not merge until the user is happy with the layout. |
| `art/farm-rebuild` | ART | Farm-specific tiles and buildings, grassland style. |
| `feature/farm-rebuild` | Cody | Map, camera, grid overlay, unlocks, migration, tests. |

Order:

1. Layout rulings are in (2026-11-28). Branch `feature/farm-rebuild` from
   `origin/main`. Neither ART nor Cody pushes to `main`.
2. Cody scaffolding and ART Wave 1 in parallel. Cody can paint meadow, pond
   and roads and add the camera before tilled soil or the house exist.
3. ART Wave 2 (barn, nursery, pond props) while Cody wires Wave 1 art and
   the unlock / save work.
4. Ledan reviews each branch, runs the tests, and merges. ART can go first
   if the sheets are unused; otherwise merge them together when both are
   ready. Do not push to `main` from the feature branches.

## Settled rulings (2026-11-28)

1. **House:** exterior only this pass; sleep at the south door. No interior.
2. **Habitats:** on hold. The user may change how habitats work. Keep only
   the existing starting Woodland pen, relocated in the start yard. Zones B
   and D are generic expansion land (pasture, fields, scenery); habitat use
   TBD.
3. **Prize Land tournament:** still undecided. Leave `unlock_tournament_id`
   unset.
4. **Shop:** shipping bin only. No farm shop. `ShopCounter` comes off the
   farm; seed buying moves to the village later, with a debug or stub in the
   meantime.

No further layout questions block this pass.
