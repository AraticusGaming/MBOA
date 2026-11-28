# Monster Breeders of Ahymn (MBOA)

A cozy 2D farming and creature-taming game for PC and mobile, built in Godot 4.
Stardew-style farming, clock, and seasons combined with Dragon Warrior Monsters-style
taming and breeding, plus optional tournaments.

## Pillars
1. Farming is integral.
2. Time is the resource.
3. Every creature is tamed in its own unique way.
4. Tournaments are optional.

## Art spec
16-bit pixel art, cozy Stardew-like style. 16x16 tiles, 16x32 characters, 64x64 portraits.

## Structure
- `scenes/`: Godot scenes (`world/`, `farm/`, `ui/`, `creatures/`)
- `scripts/`: GDScript (`core/`, `farm/`, `creatures/`, `ui/`)
- `assets/`: sprites, tilesets, portraits, audio, fonts
- `resources/`: custom `.tres` data (items, crops, creature definitions)
- `docs/`: roadmap and design notes. The GDD is the source of truth for design.

## Getting started
Open `project.godot` with Godot 4.3 or newer (developed and tested on 4.7.2 stable)
and press Play; the main scene is `scenes/main/main.tscn`.

## Status
Milestone 1 (core loop skeleton):
- [x] Continuous clock autoload `Clock` (`scripts/core/game_clock.gd`): time of day, days,
      seasons/years, phases, darkness, pause reasons, save/load
- [x] Midnight makes the player tired (slower movement); 2:00 AM forces a pass-out
- [x] Player movement and a basic farm scene (12x8 grid of 16x16 plots)
- [x] Farm plots: till, plant, water, grow (watered days), harvest (signal only)
- [x] Sleeping (bed) and pass-out with day rollover and fade-to-black
- [x] Placeholder tileset and player sprite (ART) integrated: farm tiles, animated player,
      crop stage sprites (bed, HUD, fences and paths followed in Slice 3)

Milestone 1.5 (align with the GDD):
- [x] Clock per ruling (`docs/DECISIONS.md`): wake 6:00 AM, 30 days per season, 60 real
      seconds per in-game hour (`resources/clock_config.tres`)
- [x] Pass-out: lose 10% of carried Coins (ruling, no cap) plus a fixed bond drop for the
      party (still open: 0, inactive until monsters exist); wake up in bed
- [x] Stat letter bands for 1-20 stats (ruling: D 1-4, C 5-9, B 10-14, A 15-17, S 18-20):
      `StatLetterBands` + `resources/stats/stat_letters_1_20.tres`, GDD overall-rank helper
- [x] Removed the per-season "climate" hook (GDD climate = egg/pregnancy environment, M7)
- [x] Health and stamina bars (100%); tool uses cost stamina; at 0 stamina no tools and
      slower movement; refill by sleeping, `eat()` (per-food refill) and `soak_in_hot_spring(delta)` (steady rate)
- [x] GDD tools as data (`resources/tools/`): Pulaski, sickle, pickaxe, watering can (1 tile),
      plus the seed bag; trees with four stages and GDD hit counts (`resources/trees/`)
- [x] Crop data: four growth stages, per-stage days and a season tag (`resources/crops/`)
- [x] Starter crop set of five (Wet Waxweed, Carrot, Strawberry, Potato, Cabbage);
      Strawberry regrows; harvested Wet Waxweed dries in inventory; pumpkin/tomato/turnip parked
- [x] `SaveManager`: versioned saves of clock, player and farm (incl. trees), autosave
      each morning, tested across days and seasons
- [ ] Display options (Ledan to confirm; 640x360 with integer scaling unchanged)

Milestone 2 = vertical slice Slices 1-2 (`docs/ROADMAP.md`):
- [x] Coins, items and a 5-slot item hotbar (`ItemData`, `resources/items/`), inventory,
      a seed shop counter on the farm (buy seeds, instant-sell crops; `resources/shop/`)
- [x] Eating refills stamina by each food's `stamina_refill`; hot spring refills per second
- [x] Monster data (`Monster`, `SpeciesData`, `MonsterFactory`; `resources/monsters/`): GDD
      fields, rank-consistent stat rolls, bond thresholds, party of 2, saved
- [x] Cinderkin test creature (Critter, Woodland, favorite Wet Waxweed, blue-flame S variant)
      and Wet Waxweed, which can only be planted next to a tree (`requires_adjacent_tree`)
- [x] Woodland Assessment room: 5 traps, wandering creatures with visible ranks, rank odds
      D79/C20/B1, catch or knocked-over traps, keep/release; the chosen monster sets the farm
      biome and pre-builds its habitat (`resources/assessment/woodland.tres`, `resources/habitats/`)
- [ ] Skipped by design: the opening, character creation and the Association; a placeholder
      portal on the farm (bottom left) starts the Assessment instead

Slice 3 = pasture, habitat, barn, bonding (`docs/ROADMAP.md`):
- [x] Homes as data: pasture 6 and barn 20 stalls (+20 per upgrade, 4 upgrades, 100 max) in
      `resources/buildings/` (`PenData`); biome habitats 12 (`HabitatData`)
- [x] Wild monsters go to their biome's habitat if it has room, else the pasture; the M2
      starting habitat is the habitat pen on the farm
- [x] Bond bar: barn at 25%, star at 100%; party of 2, taken only from the barn
- [x] Feeding: favorite food (and Angie's treat) > preferred food type > other; a streak bonus
      for feeding the favorite day after day; a daily cap (`resources/monsters/care_config.tres`)
- [x] Day rollover: barn monsters need food and water (bond drop if missed), party members gain
      passive bond; the pass-out bond drop hits the party when set (still 0)
- [x] Farm pens (fenced habitat and pasture, placeholder barn) with wandering monsters and a
      care window (feed, move, water troughs, party, portrait); all saved
- [x] ART integrated: 56-tile atlas, dirt variants, fence/path autotiles, bed, tool icons,
      tree stages, Cinderkin sheet and portrait, HUD/hotbar frames

Slice 4 = Nursery and the first baby (`docs/ROADMAP.md`):
- [x] One breeding system for every species (`Breeding`): shared rules and defaults in
      `resources/monsters/breeding_config.tres`, per-species overrides in a `BreedingProfile`
      (`SpeciesData.breeding`: egg or pregnancy, days, babies per breeding, gender odds, bond)
- [x] Pairing: opposite genders, both starred, no parent x child (siblings OK), Nursery slots
- [x] Species: recipes (most specific wins) > same family (Pedigree's base species) > family
      grid cell > empty-cell fallback; GDD modifier recipes Critter + Fire = Cinderkin and
      Aquatic + Earth = Rockback (`resources/monsters/recipes/`); modifiers don't pass on
- [x] Stats: Pedigree base stats + per-stat bonus from the second parent's letters (battle only)
- [x] Nursery building on the farm and `NurseryUI`; eggs/pregnancies tick at day end and hatch
      into the barn (or pasture); babies wait if there's no room; all saved
- [ ] Family grid content (49 cells, user), egg/baby/nursery art (ART), climate and recovery

User rulings in `docs/DECISIONS.md` override the GDD. All numbers that neither fixes (phase
boundaries, crop and tree stage days, stamina costs, slowdowns, penalties...) are
**placeholders**. Tune them in the `.tres` files in `resources/` or the exported vars in the
scenes, not in code. GDD-fixed values (four crop stages, tree hits 3 / 6 + 4, bars at 100%,
1-tile basic tools) are used as written.

## Controls
| Action | Keys |
| --- | --- |
| Move | WASD / arrow keys |
| Use tool on faced cell / harvest / sleep at bed / open shop, portal, pen or barn / eat selected food / set a trap | E or Space |
| Select Pulaski / Sickle / Pickaxe / Watering can | 1 / 2 / 3 / 4 (or the HUD buttons) |
| Select item slot 1-5 (seeds, food...) | 5 / 6 / 7 / 8 / 9 |
| Act on an adjacent cell / set a trap nearby (mouse / touch) | Left click / tap |
| Close the shop, care or Nursery window | Esc |
| Debug: clock speed x1 / x10 / x60 | F1 / F2 / F3 |
| Debug: sleep now | F4 |
| Debug: save / load (`user://save_slot_0.json`) | F5 / F9 |

## Core systems
- `Clock` autoload (`scripts/core/game_clock.gd`, tunables in `resources/clock_config.tres`).
  The game day runs from `wake_hour` (06:00) to 02:00 next morning; times after midnight
  are still the same game day. Signals: `minute_changed`, `hour_changed`, `phase_changed`,
  `day_started(day)`, `season_changed(season, year)`, `midnight_reached`, `pass_out_reached`,
  `sleep_started(pass_out)`, `day_ended(day, pass_out)`, `paused_changed`.
  Menus pause it with `Clock.pause(&"menu")` / `Clock.resume(&"menu")`.
- `PlayerState` autoload (`scripts/core/player_state.gd`): coins, health, stamina
  (`resources/energy_config.tres`) and the party; on `day_ended` it refills stamina and,
  after a pass-out, applies the penalty (`resources/pass_out_config.tres`). Exposes
  `spend_stamina`, `refill_stamina`, `eat`, `soak_in_hot_spring`, `damage`, `heal`.
- `SaveManager` autoload (`scripts/core/save_manager.gd`): `{version, clock, player_state,
  farm}` JSON in `user://` (trees are saved on their farm plot). `save_game()` /
  `load_game()`; autosaves at the start of each day; `migrate()` handles old versions.
- Farm: `scripts/farm/farm_grid.gd` (rules + rendering), `farm_plot.gd` / `farm_tree.gd`
  (data). Data resources: crops `CropData` (`resources/crops/`), tools `ToolData`
  (`resources/tools/`), trees `TreeData` (`resources/trees/`). The farm's starting trees
  are `FarmGrid.starting_trees` in `scenes/farm/farm.tscn`.
- The bed (`scripts/farm/bed.gd`) moves the player to its wake spot on every `day_started`.
- Creatures (`scripts/creatures/`): `StatLetterBands` maps a stat value to its letter
  (`resources/stats/`); `SpeciesData`/`SpeciesCatalog` (`resources/monsters/species/`),
  `MonsterFactory` rolls a `Monster` for a rank; `MonsterConfig` holds bond thresholds and
  party size. `AssessmentSession` is the scene-free Assessment logic (spawns, traps, odds),
  driven by `AssessmentRoom` (`scenes/world/assessment_room.tscn`) and entered through
  `AssessmentDoor` on the farm. `PlayerState.complete_assessment()` stores the first monster,
  `farm_biome` and the pre-built habitat (`HabitatData`, `resources/habitats/`).
- Care (Slice 3): `PlayerState` homes (`get_capacity`, `get_residents`, `add_wild_monster`,
  `move_monster`, `add_to_party`), `feed_monster`, `water_barn`, `apply_daily_care` (on
  `day_ended`) and `give_angie_gift`; numbers in `CareConfig` (`care_config.tres`) and `PenData`
  (`resources/buildings/`). On the farm, `MonsterPen` nodes (`Farm/Habitat`, `Pasture`, `Barn`)
  show residents and open `CareUI` (`scenes/ui/care_ui.tscn`).
- Breeding (Slice 4): `Breeding` (static, scene-free: `get_pair_block`, `resolve_species`,
  `create_offspring`, `breed`), `BreedingConfig`, `BreedingProfile`, `BreedingRecipe`,
  `FamilyGrid`, `Incubation` (an egg or pregnancy). `PlayerState` adds the farm side
  (`get_breed_block`, `preview_breeding`, `breed`, `tick_nursery` on `day_ended`); the farm's
  `Nursery` opens `NurseryUI` (`scenes/ui/nursery_ui.tscn`).
- Items and shop: `ItemData`/`ItemCatalog` (`resources/items/`), `Inventory`, `Shop` + `ShopData`
  (`resources/shop/`), `ShopCounter` on the farm opens `ShopUI`; prices in `economy_config.tres`.
- UI: `scenes/ui/hud.tscn`; night tint is `DayNightTint` (CanvasModulate) in the main scene.

## Tests
Headless tests live in `tests/` (each extends `SceneTree`):
```
tests/run_all.sh /path/to/godot          # imports, then runs every tests/test_*.gd
godot --headless --path . --script res://tests/test_clock.gd   # single suite
```
Suites: `test_clock`, `test_farm` (plots, tools, trees), `test_sleep` (pass-out, bed),
`test_energy` (health/stamina), `test_save` (SaveManager), `test_stats` (stat letters), `test_items`
(coins, inventory, shop, eating), `test_monsters` (species, rolls, roster), `test_assessment` (rank odds,
traps, first monster, farm door), `test_bond` (capacities, moves, thresholds, feeding, party, daily
tick, pass-out drop, save), `test_pens` (farm pens, care window), `test_art` (atlas, autotile masks,
asset loading), `test_boot` (loads the main scene).

## Art integration
See `assets/ART_NOTES.md` for sheet layouts. Godot-side resources:
- `resources/farm_tileset.tres` (from `assets/tilesets/farm_tiles.png`) and
  `resources/player_frames.tres` (from `assets/sprites/player_base.png`) are generated by
  `godot --headless --path . --script res://tools/godot/build_art_resources.gd`; rerun it
  if a sheet layout changes. Commit the `.png.import` files (Godot import settings).
- `resources/farm_tile_mapping.tres`: plot state -> soil tile (empty = dirt with 17/18
  variants, tilled, watered) and the fence/path autotile bases. `FarmGrid` renders soil on a
  child TileMapLayer and draws crops on top; `Farm/Decor` (`FarmDecor`) places fences and paths
  by bitmask (N=1 E=2 S=4 W=8).
- Crops: each `CropData` (`resources/crops/*.tres`) names its `sprite_sheet`, `frame_size`
  and `stage_frames` (one sheet frame per growth stage, 4 stages; `stage_days` sets how many
  watered days each stage lasts). Starter crops also set `sheet_row` for ART's
  `assets/sprites/crops_starter.png` (5 rows x 4 columns, 16x16); until that file lands they
  fall back to tinted `crop_basic.png`. Strawberry sets `regrow_days`.
- Trees: `TreeData.sprite_sheet` (`tree_stages.png`, 32x48 per stage).
- Bed, tool and item icons, the HUD/hotbar frames, and the Cinderkin `SpriteFrames`
  (`resources/monsters/cinderkin_frames.tres`) and portrait: see `assets/ART_NOTES.md`.
- Preview renders: `tools/godot/render_slice3_preview.gd` (needs Xvfb).
- Player: `AnimatedSprite2D` with `idle_`/`walk_` + `down/left/right/up`, offset (0, -16) so
  the feet sit on the node origin.
- Preview render (needs a display, e.g. Xvfb):
  `xvfb-run -a godot --path . --rendering-driver opengl3 --script res://tools/godot/render_preview.gd -- out.png 10`
  Starter-crop stage preview: `tools/godot/render_starter_crops_preview.gd`.

`run_all.sh` fails on a non-zero exit or any `SCRIPT ERROR` in the output.
