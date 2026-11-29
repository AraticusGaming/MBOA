# MBOA Roadmap

Source of truth: `docs/GDD.md` (GDD dated Oct 26, 2026). Where this file and the GDD disagree, the GDD wins.
Reviewed against the full GDD by Ledan. Open items are in `docs/OPEN_QUESTIONS.md`; user rulings that supplement the GDD are in `docs/DECISIONS.md`; villager table in `docs/VILLAGERS.md`.

Owners: Cody = systems/GDScript, ART = pixel art, Ledan = integration, structure, GDD consistency.
Order follows the GDD's "Suggested build order" (steps 1-6), with breeding, village, and reputation after it.

## Milestone 1: Clock, farm, sleep, pass-out (build order step 1). Merged to main.
- [x] Continuous clock autoload with midnight tired state and 2:00 AM pass-out (Cody)
- [x] Player, farm grid (till, plant, water, grow, harvest), bed, HUD, day/night tint (Cody)
- [x] Farm tileset, player sheet (4-frame idle and walk), 4-stage crop, wired in (ART, Cody)
- [x] 200 headless tests (`tests/run_all.sh`)

### Milestone 1.5: Align with the GDD (do next, small)
- [x] Clock config per ruling: wake 6:00 AM, 30 days per season, 60 real seconds per game hour. (Cody)
- [x] Pass-out per ruling: lose 10% of carried money (`gold_penalty_fraction = 0.1`, no cap) plus a fixed bonding drop for monsters with the player (value open, inactive until monsters exist); wakes in bed. Drop the invented `wake_hour_delay` and `energy_penalty_fraction`. (Cody)
- [x] Stat letters for 1-20 stats per ruling (D 1-4, C 5-9, B 10-14, A 15-17, S 18-20) as `resources/stats/stat_letters_1_20.tres` with a lookup, for the future monster resource. (Cody)
- [x] Remove or rename the "climate" per-season hook. In the GDD, climate means managing the egg or pregnancy environment (Milestone 7), not weather or seasons. Whether seasons change anything beyond crops is an open question. (Cody)
- [x] Energy: two bars, health and stamina, both 100%. Stamina drops per tool use; at 0 the player is slowed and cannot use tools. Refill by eating, sleeping, or a hot spring. Health outside battle is an open question, so stub it. (Cody)
- [x] Tools per GDD: Pulaski (axe and hoe in one), sickle, pickaxe, watering can; 1 tile at base level. Tree clearing: four stages (seed, seedling, sapling, grown); seeds and seedlings dug out; sapling 3 Pulaski hits; grown tree 10 swings (6 to fell, 4 for the stump). (Cody)
- [x] Crop data: four growth stages, season tag, growth days as data in `resources/` (values open). (Cody)
- [x] Save and load across days and seasons from the start (GDD technical requirement). (Cody)
- [ ] Display: GDD wants 1920x1080 with a 4K option. The current 640x360 viewport scales by exactly 3x and 6x, so it fits. Keep integer scaling; add UI scale and zoom options later. (Ledan to confirm; no display settings were changed in 1.5)
- [x] Art: placed fence and path tiles, bed sprite, Stardew-like HUD frame, more ground variation, more contrast for watered soil. (ART; wired in by Cody in Slice 3)

## Direction: farming loop first (user confirmed 2026-11-28)
Creature and breeding work is on hold. Next work is the farming loop (starter crops, then the planned farm rebuild in `docs/FARM_REBUILD.md` on `docs/farm-rebuild`, which is not started and is independent of the crop set).

## Direction: creature-loop vertical slice (user confirmed 2026-11-01; on hold)
The GDD's suggested order is a suggestion, not a rule. With limited weekly resources, the next work had been proving the unique hook:
Assessment, bond, breed, first baby. Battles, tournaments, village, reputation, world map, and mobile come after the slice.
Test creature: the Cinderkin (`docs/creatures/cinderkin.md`). Slice simplifications: all breeding produces eggs, fixed hatch time, no climate or recovery timers.

## Farming loop: starter crops (Cody, branch feature/starter-crops)
- [x] Starter set of exactly 5 crops (Wet Waxweed, Carrot, Strawberry, Potato, Cabbage), four stages each, shop and starting kit updated; pumpkin/tomato/turnip parked (files kept) (Cody)
- [x] Strawberry regrow; Wet Waxweed dries to Dried Waxweed in inventory (flammable flag only, no fire) (Cody)
- [ ] `assets/sprites/crops_starter.png` (one row per crop, 4 columns, 16x16) (ART, branch art/starter-crops; CropData.sheet_row is ready, fallback in place)

## Slice 1: Food, shop, monster data, Cinderkin (Cody items done in M2, branch feature/m2-food-assessment)
- [x] Coins, shop (seeds), selling crops (Cody)
- [x] Monster data resource per the GDD (species, family, gender, rank, stats HP/STR/DEF/INT/SPD with per-stat letters, bond, favorite food, parentage) (Cody)
- [x] Cinderkin species data (Critter, Woodland, favorite food Wet Waxweed) and the Wet Waxweed crop, which must be planted near trees (Cody)
- [x] Cinderkin sprites, portrait, Waxweed icon (ART, branch art/cinderkin; wired in by Cody in Slice 3)

## Slice 2: Assessment and the first monster (Cody items done in M2; the opening and character creation are skipped, a placeholder farm portal starts the Assessment; habitat is a data/state stub until Slice 3)
- [x] One biome room (Woodland), 5 traps, random creature movement, rank odds D 79 / C 20 / B 1, keep one or use all 5 (Cody)
- [x] First monster sets the farm's starting biome and its habitat is pre-built (Cody)
- [ ] A few more Woodland creatures and room art (ART)

## Slice 3: Pasture, barn, bonding (Cody items done, branch feature/slice3-bond)
- [x] Pasture (6), the starting habitat (12), barn (20 stalls), Bond bar (25% barn, 100% star), feeding, daily food and water, party of 2 (Cody)
- [ ] Pasture, habitat, barn art (ART)

## Slice 4: Nursery and the first baby (Cody items done, branch feature/slice4-breeding)
- [x] One breeding system for all species, shifted per species by data (`Breeding`, `BreedingConfig`, `BreedingProfile` on `SpeciesData.breeding`) (Cody)
- [x] Nursery, opposite-gender pair with stars, Pedigree and modifier, stat inheritance (S+5, A+4, B+2, C+1, D+0), parentage, egg with fixed hatch time, baby with random gender (Cody)
- [x] Recipes (`BreedingRecipe`) and the family grid (`FamilyGrid`, `resources/monsters/family_grid.tres`) as data; GDD modifier recipes Critter + Fire = Cinderkin, Aquatic + Earth = Rockback (Cody)
- [ ] Small family crossing grid (2 families, a few species, diagonal gives Pedigree species) (user for content; the grid is wired and empty)
- [ ] Egg, baby, and nursery art (ART)

## After the slice (order to be revisited)
- [ ] Battles (1 to 2 creatures, turn-based), tournaments (story-gating), world map, portals, taming by food, battle, and trap
- [ ] Opening and character creation, village, villagers (`docs/VILLAGERS.md`), reputation, economy, climate and recovery timers, options, mobile
- [ ] Breeding depth (rulings 2026-11-27, `docs/DECISIONS.md`): traits (care-earned and inherited, negative from neglect), lineage bonus, aging and elders, permanent death, yearly breeding festival

## Biomes in the game (branch feature/forest-biome)
- [x] `BiomeMap` paints any biome built with ART's season-sheet layout (`docs/art/FOREST_BIOME.md`): packed-earth ground period, 47-tile grass blob with A-D edge variants, shade overlay, macro corners, trees and scattered props (y-sorted with the player, solid trunks/rocks), multiply tree shadows (`resources/shaders/multiply_mask.gdshader`), season swap from the clock (Cody)
- [x] Test village (Tim: "see if it will work"): `scenes/world/village.tscn`, a 48×32 forest-biome map (`resources/biomes/village.tres`) with Grok's village set pixelized into `assets/sprites/village_props.png` (`tools/art/build_village_set.py`; 3 thatched houses, well, barrels, crates, fence, logs, lanterns, signpost) placed from `assets/maps/village_objects.json` (`tools/art/build_village_map.py`). Reached by the farm's east road (`AreaPortal` → `WorldArea`); time runs there; sleeping while away wakes you on the farm. No villagers or shops yet
- [x] Woodland training ground (Assessment behind the farm portal) rebuilt as a 64×40 forest clearing (`resources/biomes/woodland_training.tres` from `tools/art/build_woodland_training.py`): tree ring, winding paths, groves, following camera; Cinderkins only; ranks hidden in the wild (seen in the barn); time freezes without locking the player (fix: player couldn't move)
- [x] Woodland Assessment room uses the forest biome (`resources/biomes/woodland_forest.tres`: hand-drawn grass/path map, placed trees, seeded props) (Cody)
- [x] Grassland biome sheets (ART, merged): meadow, tall grass, pond, apple tree and calm props, four seasons (`docs/art/GRASSLAND_BIOME.md`)
- [ ] Creature sprites for moss_bun, blue_jay, bramble_cub in the room (still coloured boxes); exit stone art

## Farm rebuild (planned, see `docs/FARM_REBUILD.md`)
Rebuild the one-screen farm as one fully open Stardew-style farm on the grassland look: 80×64 tiles, house (log cabin) top-right with the shipping bin beside it, a small cleared patch near the house, a big open **dirt** field (all dirt plantable; only a few decorative grass patches, which are not tillable) covered in a heavy mix of clearable plants and shrubs plus rocks, stumps, logs and trees. Two ponds toward the south, a forest border and exits on the east, south and north edges. No locked zones and no unlock system. The player places their own fences; only the pasture comes pre-fenced. Barn is rough-cut timber, nursery matches. Shipping bin only (the placeholder shop counter stays until a seed source replaces it). Habitat layout is on hold; the Woodland pen is off the farm for now (hidden or removed from `farm.tscn`, not deleted from the repo). Use the earlier oak / pine / birch / maple trees and `tree_stages.png` for planted trees, not the newer biome tree sheets.
- [x] Plan (`docs/FARM_REBUILD.md`, rewritten 2026-11-28 for the open farm; updated the same day: no Woodland pen, dirt field, higher plant debris)
- [x] ART Wave 1 (finished by Claude from ART's tools after ART's Grok usage ran out; branch `art/farm-rebuild-wave1`): open 80×64 map re-baked (dirt field, grass patches thickened to 2 cells, pasture on grass, grass ring round both ponds, organic forest edge with the blend band, packed-earth road tiles `farm_road_{season}.png`), `farm_buildings_{season}.png` + `farm_buildings.json` (log cabin, rough-timber barn ×5 upgrades, nursery, shipping bin), `farm_fence_{season}.png` (16-tile rail autotile + H/V gates), `farm_debris_{season}.png` + `farm_debris.json` (3 weeds, 2 tufts, bush, 2 shrubs, small/large rock, stump, log), preview `tools/art/preview_farm_open.py`
- [ ] ART Wave 2: pond-side props, exit signposts, closed north-trail gate; optional tilled/watered soil blob
- [x] Code, part 1 (branch `feature/farm-rebuild`): zones removed, Woodland pen hidden, farm-wide 80×64 `FarmGrid` with the dirt-only tillable mask (`FarmLayout` reads the baked map's layout block), seeded debris (`FarmDebris`, `DebrisConfig`) with reachability repair and daily weed regrowth, 8 debris kinds as `ObstacleData` (sickle / pickaxe / Pulaski, drops, blocking collision), choppable oak / pine / birch / maple field trees from the species sheets, `FarmObjects` sprite view (y-sorted, hit shake + flash, felled trees tip over, cleared debris pops; no drawn animations needed), ART's buildings shown (`BuildingSprite`) at their layout spots, camera / player bounds 80×64, sparse saves + save v2 migration, `tests/test_debris.gd`
- [x] Playable build: title screen (Continue / New Game / Load Game / Quit, background still of the farm), 3 local save slots with date / coins / monsters, Esc pause menu (Resume / Quit to Title / Quit; saving only happens each morning after sleep, Stardew rule), working shipping bin (whole stack in, last stack back out, paid overnight), Stardew-style end-of-day report (shipping lines, total, the day's farm work, pass-out loss), code-only tool swing (icon arc + lean, movement waits), Tim's new crop prices; `tests/test_flow.gd`, `tests/test_title_flow.gd`
- [ ] Code, part 2: placeable fences and gates on ART's `farm_fence_*` sheet (the pasture ring still uses the old Decor fence), roads less straight (ART), chop / clear sounds

## Conventions
- Data in `resources/` as `.tres`; logic in `scripts/`; undecided numbers live in config resources, never hard-coded.
- Pixel-perfect rendering: nearest filtering, integer scaling.
- Feature branches; Ledan reviews, runs `tests/run_all.sh`, and merges to `main`.
