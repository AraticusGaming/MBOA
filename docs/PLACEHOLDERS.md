# MBOA Placeholders (not GDD)

Everything listed here is **not GDD, placeholder**. These are working values and rules so the game runs; the user
confirms or replaces them. Exact GDD values and `docs/DECISIONS.md` rulings are not listed here. Each item names
where the value lives so it can be changed without code edits where possible.

Rulings from Ledan (Stardew-style), awaiting the user's confirmation, are marked **(Ledan)**. Rules the user has confirmed in
`docs/DECISIONS.md` are marked "confirmed"; only their numbers are placeholders here.

## Energy and movement
| Item | Value | Where |
|------|-------|-------|
| Stamina cost per tool use (confirmed ~2) | 2 | `resources/tools/*.tres` `stamina_cost` |
| Movement at 0 stamina (confirmed) | 50% | `resources/energy_config.tres` `exhausted_speed_multiplier` |
| Tired and exhausted slowdowns don't stack; use the worse (minimum) multiplier (confirmed) | min(0.75, 0.5) | `scripts/farm/player.gd` `get_current_speed()` |
| Tired (midnight) movement | 75% | `scenes/world/player.tscn` / `player.gd` `tired_speed_multiplier` |
| Eating refills by food (rule confirmed); per-food values | Carrot 20, Strawberry 15, Potato 25, Cabbage 20, Placeholder Crop 10; parked Turnip 15, Tomato 25, Pumpkin 40 | `resources/items/*.tres` `stamina_refill` |
| Fallback refill for food without a value | 25 | `resources/energy_config.tres` `eat_stamina_refill` |
| Hot spring refills at a steady rate (rule confirmed); rate | 5 stamina per real second | `energy_config.tres` `hot_spring_stamina_per_second`, `PlayerState.soak_in_hot_spring(delta)` |
| Health outside battle (on hold, off the critical path) | stub (no effect) | `PlayerState.damage()/heal()` |
| Pass-out bond drop | 0 (inactive) | `resources/pass_out_config.tres` `party_bond_drop` |
| Pass-out reputation hit (DECISIONS: ~1-3%) | 0.02, inactive until reputation exists | `pass_out_config.tres` `reputation_penalty` |

## Farm clearing and trees

- **Open farm debris (FARM_REBUILD):** every number in `resources/farm/debris_config.tres` and the eight `resources/obstacles/{weed,tall_grass,small_rock,large_rock,stump,log,bush,shrub}.tres` is a starting value. Field trees start at 3% of eligible dirt (the plan said 1.5%; Tim wanted trees spread over the field). Tim ruling (Stardew setup): debris and trees grow right up to the house; the plan's home clearing and starter patch are no longer kept clear (`clear_home_clearing` / `clear_starter_patch` in the config), only a 1-tile ring round buildings, the door paths, roads and the lane.
- **Chop feedback is code-only:** no drawn chop or fall frames. Hits shake and flash the sprite; a felled tree's grown frame tips over away from the player and fades, leaving the stump (`FarmObjects`).
- **Save reset:** saves from before the open farm (v1) keep the clock, coins, inventory and monsters, but the old 12x8 farm is dropped and a new open farm is generated.
- **Bed:** the house has no interior yet, so the (hidden) bed sits on the cabin's door; sleeping = using the door.
| Item | Value | Where |
|------|-------|-------|
| Sickle clears grass and weeds (rule confirmed; hits are placeholders) | 1 hit each | `resources/obstacles/grass.tres`, `weed.tres` |
| Pickaxe breaks rocks (rule confirmed; hits/drop placeholders) | 2 hits, drops 1 stone | `resources/obstacles/rock.tres` |
| Pulaski can't till a cell with an obstacle; only the obstacle's own tool works | rule | `FarmGrid.use_tool()` / `hit_obstacle()` |
| Starting grass/weed/rock layout | 9 cells | `scenes/farm/farm.tscn` `starting_obstacles` |
| Trees drop wood **(Ledan)** | sapling 1, felled 8, stump 2; dug-out seed/seedling 0 | `resources/trees/placeholder_tree.tres` |
| Tree growth times **(Ledan: data placeholders)** | 7 days per stage (seed, seedling, sapling) | `placeholder_tree.tres` `stage_days` |
| Digging out a seed/seedling | 1 Pulaski hit | `placeholder_tree.tres` `dig_out_hits` |
| Stone item | dropped by rocks | `resources/obstacles/rock.tres` `drop_item_id` |

## Crops

- **Prices (Tim ruling 2026-11-28, tune after playtest):** carrot seeds 20 / sells 35 / 4 days; potato 50 / 80 / 6; cabbage 80 / 150 / 9; strawberry 100 / 60 / 8, regrows every 4; waxweed starter 40, wet waxweed 60, dried 70. Seeds sell back at half price.
- **Shipping bin:** pays the item's sell price overnight (same as the counter). Using it with a tool selected takes the last stack back (Stardew undo). The shop counter still buys too until it is removed.
- **Saving (Tim ruling, Stardew rule):** the game saves only when a new day starts after sleeping (or passing out), plus once when a new game starts. No manual save; quitting mid-day loses that day's progress. Debug F5 still saves.
The starter set is a user ruling: exactly five crops (Waxweed, Carrot, Strawberry, Potato, Cabbage), each with four stages (seed, sprout, growing, ripe). Seasons, days per stage, prices and regrow days below are **not GDD, placeholder** unless a DECISIONS ruling is noted.

| Item | Value | Where |
|------|-------|-------|
| Starter crop list (user ruling) | Wet Waxweed (spring+summer+fall), Carrot (spring+fall), Strawberry (spring, regrows), Potato (spring+summer), Cabbage (summer+fall); Placeholder Crop (all seasons, test/dev); no winter crop (Stardew) | `resources/crops/*.tres` |
| Parked crops (user ruling: out of the shop, starting kit and Angie gift; files kept) | Turnip (spring), Tomato (summer), Pumpkin (fall) | `resources/crops/{turnip,tomato,pumpkin}.tres` and their items/seeds |
| Days per growth stage | Wet Waxweed 2/2/2, Carrot 1/2/1, Strawberry 2/2/2 then regrow 3, Potato 1/2/2, Cabbage 2/2/2; parked Turnip 1/1/2, Tomato 2/2/2, Pumpkin 2/3/3; Placeholder 1/1/1 | `stage_days`, `regrow_days` |
| Strawberry regrow | after harvest the plot stays planted on the growing stage and ripens again in `regrow_days` watered days | `CropData.regrow_days`, `FarmPlot.regrow_cycle` |
| Crop sprites | tinted `crop_basic.png` until ART's `assets/sprites/crops_starter.png` lands (one row per starter crop, 4 columns, 16x16). Row order: 0 Wet Waxweed, 1 Carrot, 2 Strawberry, 3 Potato, 4 Cabbage. `CropData.sheet_row` + fallback when the file is missing. | `sheet_row`, `get_active_sheet()` |
| Wet Waxweed (Cinderkin food; farmable near trees: user ruling) | spring/summer/fall, 2/2/2 days | `resources/crops/wet_waxweed.tres` |
| "Near trees" for Wet Waxweed | a sapling, grown tree or stump within 1 cell (8 neighbours); checked at planting only, felling the tree later doesn't kill it | `CropData.requires_adjacent_tree`, `tree_search_radius`, `min_tree_stage`; `FarmGrid.meets_placement()` |
| Wet Waxweed dries in inventory (green when moist, dries to dark red; dried is extremely flammable) | harvested wet; after 3 day rollovers becomes Dried Waxweed (`flammable` flag only, no fire mechanics) | `ItemData.dries_into`, `days_to_dry`, `flammable`; `Inventory.tick_drying()` |
| Out-of-season crops die at the season change (rule confirmed) | on; the plot goes back to tilled soil (no dead-crop object) | `FarmGrid.kill_out_of_season_crops` |

## Coins, items and inventory
GDD: currency is Coins; the shop sells "seeds and other goods"; every item has a buy and a sell value. The numbers
and the inventory rules below are placeholders.

| Item | Value | Where |
|------|-------|-------|
| Starting Coins (new game) | 500 | `resources/economy_config.tres` `starting_coins` |
| Starting items (new game) | 10 Carrot Seeds | `economy_config.tres` `starting_items` |
| Inventory size | 24 slots | `economy_config.tres` `inventory_slots` |
| Max stack | 99 per slot (all items) | `resources/items/*.tres` `max_stack` |
| Hotbar | tools in keys 1-4, then the first 5 inventory slots in keys 5-9 | `economy_config.tres` `hotbar_item_slots`, `Player.hotbar_item_slots` |
| Items that don't fit (full inventory) | lost (no ground drops yet); harvest is refused when there's no space | `PlayerState.add_item()`, `Player._harvest()` |
| Seeds are inventory items (the old "Seeds" tool is gone); planting uses one seed | rule | `Player.act_on_cell()` |
| Harvested crops are edible (flat stamina refill, see Energy) | all crops | `resources/items/<crop>.tres` `edible` |
| One crop per harvest | 1 | `resources/crops/*.tres` `harvest_amount` |
| Item colors (no item art yet) | colored swatches | `resources/items/*.tres` `color` |

### Prices (Coins)
| Item | Buy | Sell |
|------|-----|------|
| Waxweed Starter (plants Wet Waxweed) | 40 | 20 |
| Carrot Seeds | 30 | 15 |
| Strawberry Seeds | 80 | 40 |
| Potato Seeds | 40 | 20 |
| Cabbage Seeds | 50 | 25 |
| Wet Waxweed | - | 50 (not eaten by the player) |
| Dried Waxweed | - | 55 (flammable flag only) |
| Carrot | - | 45 |
| Strawberry | - | 50 |
| Potato | - | 55 |
| Cabbage | - | 70 |
| Placeholder Crop | - | 10 |
| Turnip Seeds (parked) | 20 | 10 |
| Tomato Seeds (parked) | 50 | 25 |
| Pumpkin Seeds (parked) | 100 | 50 |
| Turnip (parked) | - | 35 |
| Tomato (parked) | - | 60 |
| Pumpkin (parked) | - | 140 |
| Wood | - | 2 |
| Stone | - | 2 |

## Shop
| Item | Value | Where |
|------|-------|-------|
| Seed shop location | a counter with a placeholder shopkeeper on the farm (top right); no town yet | `scenes/world/shop_counter.tscn`, `scenes/farm/farm.tscn` |
| Shopkeeper identity | unnamed placeholder (the GDD/VILLAGERS don't assign the seed shop yet) | `ShopCounter._draw()` |
| Stock | the five starter seeds only (Waxweed Starter, Carrot, Strawberry, Potato, Cabbage); parked pumpkin/tomato/turnip seeds are omitted; only seeds that grow in the current season (Stardew-style) | `resources/shop/seed_shop.tres` `stock`, `seasonal_seeds` |
| Selling | instant sale at the shop window (no shipping bin / overnight payout yet) | `ShopData.buys_from_player`, `Shop.sell_slot()` |
| Time pauses while the shop window is open | Stardew rule | `ShopUI` (`Clock.pause(&"shop")`) |
| Shop hours / closed days | none (always open) | - |

## Monsters (data)
GDD-exact: the seven families, the four starter biomes, the data fields (species, family, gender, rank D-S, HP/STR/DEF/INT/SPD,
per-stat letters, bond 0-100%, favorite food, parentage, skills), rank = average of stat letters rounded down, 25% bond
-> barn, 100% -> star, party of 2, Rockback (Aquatic + Earth, Snouter Roe), Cinderkin (Critter + Fire). Cinderkin details
follow `docs/creatures/cinderkin.md` and its rulings (Woodland, Wet Waxweed, wild-catchable, blue-flame old variant = S).

| Item | Value | Where |
|------|-------|-------|
| Species list | Cinderkin (test creature), Rockback, Robin, Crow, Blue Jay (GDD bird examples), Jumping Spider, Praying Mantis (GDD concepts) | `resources/monsters/species/*.tres`, `species_catalog.tres` |
| Biomes per species (except Cinderkin) | Crow, Blue Jay, Jumping Spider: Woodland; Robin, Praying Mantis: Meadowlands; Rockback: Marsh + Lake and Coast | `SpeciesData.biomes` |
| Favorite foods (except Cinderkin, Rockback) | a farm crop each | `SpeciesData.favorite_food_id` |
| Favorite crop per season | remapped off parked Turnip/Tomato/Pumpkin onto the starter set so Angie's gift never hands parked seeds; none in winter (no winter crops yet) | `SpeciesData.favorite_crops` |
| Stat ranges | all five stats 1-20 (only the 1-20 bands are decided) | `SpeciesData.stat_bands` |
| Snouter Roe item | exists for Rockback; not sold or buyable yet | `resources/items/snouter_roe.tres` |
| Stat roll for a rank | letters = rank +/- 1 (re-rolled until they average to the rank), values uniform in each letter's band | `MonsterConfig.letter_spread`, `MonsterFactory` |
| Gender odds | 50/50 | `MonsterConfig.female_chance` |
| Skills | none defined; stored as ids | `Monster.skills` |
| Blue-flame Cinderkin | any S-rank Cinderkin is the blue-flame variant | `cinderkin.tres` `rank_variants` |
| Party bond drop | applies to `PlayerState.party` monsters when non-zero; stays 0 | `pass_out_config.tres` |

## Assessment room (Slice 2)
GDD-exact: 5 traps from Angie, rank odds D 79% / C 20% / B 1% (no A/S in the Assessment), creatures wander and show
their rank, a lured creature is caught (trap shakes) or knocks the trap over and the bait is gone, keep or release
after a catch, the player may stop after one capture or choose among captures. DECISIONS/ROADMAP: one Woodland room
only; the first captured monster sets the farm's starting biome with that biome's habitat pre-built.

| Item | Value | Where |
|------|-------|-------|
| How the room is reached | a placeholder portal on the farm (bottom left); the opening, the Association and character creation are skipped. **The real Assessment happens at the Association, before the farm exists (GDD opening); the farm portal is a temporary stand-in** | `scenes/world/assessment_door.tscn`, `farm.tscn` |
| Door after the first monster | closed (`repeatable` off) | `AssessmentDoor.repeatable` |
| Creatures in the room | 6, any wild-catchable Woodland species, equal weights | `woodland.tres` `creature_count`, `species_weights` |
| Room size, movement | room rect 592x280 px, wander 24 px/s, re-pick direction every ~1.6 s, 30% idle | `woodland.tres` |
| Lure | a creature within 44 px of a set trap walks to it at 30 px/s | `lure_radius`, `lure_speed` |
| Catch chance | 65% (fail = trap knocked over, creature spooked 4 s) | `catch_chance`, `spooked_seconds` |
| Shake before a catch is confirmed | 1.2 s | `shake_seconds` |
| Failed traps | spent (count against the 5) | `AssessmentSession` |
| Bait | traps come pre-baited; no bait item is used up | `AssessmentSession.place_trap()` |
| All 5 traps used with no capture | Angie hands over 5 more | `refill_when_empty` |
| Trap placement | interact sets a trap 14 px in front of the player; a click within 40 px also works; traps 14 px apart | `place_reach`, `min_trap_spacing` |
| Time | the clock is paused inside the room | `pause_clock` |
| Where the first monster goes | its biome habitat (GDD: wild-caught monsters live in their habitat until bonded), not the party | `first_monster_joins_party` |
| Exit without choosing | allowed (exit stone); the Assessment stays open | `AssessmentRoom.leave()` |

## Habitats (Slice 2 stub)
| Item | Value | Where |
|------|-------|-------|
| Habitat data | one per starter biome, capacity 12 (GDD), no build materials yet | `resources/habitats/*.tres` |
| Habitat on the farm | the starting habitat is the `Farm/Habitat` pen (Slice 3); other biome habitats are state only, not placed | `PlayerState.build_habitat()`, `farm.tscn` |
| Farm biome | `PlayerState.farm_biome`, set once by the first monster | `PlayerState.complete_assessment()` |

## Slice 3: pasture, habitat, barn, bonding
GDD-exact: pasture 6 spots; a habitat holds 12; barn 20 stalls, upgradable four times to 100; a wild-caught monster
lives in its biome's habitat if there is a spot, else the pasture; at 25% bond it can move to the barn; at 100% it
gets the breeding star; up to two barn monsters go out with the player; pasture monsters need no food but feeding
boosts bonding; barn monsters need food and water every day; party monsters gain passive bonding; each monster has
a preferred food type and a favorite food, and feeding the favorite continuously raises bonding; Angie's 20
always-favorite foods and 45 favorite-crop seeds. Everything below is **not GDD, placeholder**.

| Item | Value | Where |
|------|-------|-------|
| Barn stalls per upgrade | +20 (20 -> 100 over 4 upgrades, derived from the GDD totals) | `resources/buildings/barn.tres` `upgrade_step` |
| Barn upgrade costs (GDD open) | free; only callable from code (no upgrade UI) | `barn.tres` `upgrade_costs`, `PlayerState.upgrade_barn()` |
| Pasture/habitat full | a new wild monster is refused (`add_wild_monster` returns false); the Assessment always has room | `PlayerState.add_wild_monster()` |
| Moves between homes | any home with room; barn needs 25%; a habitat only takes its biome's species; moving back out of the barn is allowed and leaves the party | `PlayerState.get_move_block()` |
| Party members | keep their barn stall while out; only barn monsters can join | `PlayerState.add_to_party()` |
| Bond from feeding | favorite 6, preferred type 3, other 1 (points on the 0-100 bar) | `resources/monsters/care_config.tres` |
| "Continuously" feeding the favorite | +1 per consecutive favorite day, max +5 | `favorite_streak_bonus`, `favorite_streak_cap` |
| Bond feeds per day | 2 per monster (more feeding still counts as fed, no bond) | `bond_feeds_per_day` |
| What can be fed | crops and foods (`ItemData.Kind` CROP/FOOD), not seeds or materials | `ItemData.is_feedable()` |
| Food types | plant (crops, Wet Waxweed), fish (Snouter Roe), treat (Angie's); species: Cinderkin, Crow, Blue Jay, Robin plant; Rockback fish; Jumping Spider, Praying Mantis insect (no insect food yet) | `ItemData.food_type`, `SpeciesData.preferred_food_type` |
| Party passive bonding | +2 per day in the party | `party_bond_per_day` |
| Missed barn food or water | -3 bond at day end per barn monster (party members exempt) | `barn_neglect_bond_drop`, `party_skips_barn_care` |
| Barn water | one "Water troughs" action waters every barn monster for the day, free | `PlayerState.water_barn()` |
| Habitat and pasture daily needs | none (GDD only says so for the pasture) | `PenData.needs_daily_care` |
| Daily tick order | at day end: pass-out penalty first, then the care tick | `PlayerState._on_day_ended()` |
| Angie's gift (opening skipped) | given with the first Assessment monster: 20 "Angie's Treat" (always favorite) + 45 seeds of its favorite crop this season (Cinderkin: Waxweed Starter) | `angie_gift_enabled`, `resources/items/angie_treat.tres` |
| Pass-out bond drop | still 0 (GDD open); applied to both party members when set | `pass_out_config.tres` `party_bond_drop` |
| Bred monsters becoming wild when neglected (GDD) | not implemented (no breeding yet) | - |
| Pen layout | habitat (Woodland) and pasture fenced on the right, barn building top middle; fences don't block movement | `scenes/farm/farm.tscn` (`Decor`, `Habitat`, `Pasture`, `Barn`) |
| Pen/barn art | placeholder: barn drawn as shapes, other species as colored boxes; Cinderkin uses the ART sheet | `MonsterPen` |
| Care window | pauses the clock; feed the picked food, move, water, party | `scenes/ui/care_ui.tscn` |
| Wander | 14 px/s, 1-3.5 s pauses | `MonsterPen.wander_speed` |

## Slice 4: breeding and the Nursery
The rules come from the GDD (pairing, Pedigree, family grid, modifiers, stat bonus, parentage). Everything below is
**not GDD, placeholder**. All of it is data: shared defaults in `resources/monsters/breeding_config.tres`, per-species
overrides in a `BreedingProfile` on the species (`SpeciesData.breeding`, none set yet).

| Item | Value | Where |
|------|-------|-------|
| Egg or birth (ruling: species are split) | by family: birds, reptiles, insects, arachnids, aquatic lay eggs; beasts and critters give birth | `breeding_config.tres` `reproduction_by_family`; per species `BreedingProfile.reproduction` |
| Hatch time (ruling: 2-4 days per species) | 3 days | `default_incubation_days`; per species `incubation_days`; range `min_days` / `max_days` |
| Pregnancy length (ruling: 2-4 days per species) | 3 days | `default_gestation_days` |
| Babies per breeding | 1 | `default_offspring_count`; per species `offspring_count` |
| Baby's starting bond (GDD: "start out bonded") | 25% (barn-ready) | `offspring_start_bond`; per species `offspring_start_bond` |
| Baby's gender odds (GDD: random) | 50% | `MonsterConfig.female_chance`; per species `female_chance` |
| Nursery size | 2 eggs/pregnancies at once | `nursery_slots` |
| Where a newborn goes | barn if bonded enough and a stall is free, else pasture; with no room it waits in the Nursery | `PlayerState.get_newborn_home()` |
| Empty family grid cell (GDD: cells empty until filled) | gives the Pedigree's base species | `empty_cell_uses_pedigree` |
| Modifier with no matching recipe | can't breed ("nothing happens") | `Breeding.resolve_species()` |
| Modifier recipes apply to any second parent (GDD describes same-family pairs) | Critter Pedigree + Fire = Cinderkin, Aquatic Pedigree + Earth = Rockback | `resources/monsters/recipes/*.tres` (`partner_family`, `SAME_FAMILY` available) |
| Modifier items (GDD: list OPEN) | none; modifiers only usable in code/tests | `modifier_items` |
| Base species of Cinderkin / Rockback (GDD: chipmunk + Fire, frog + Earth) | new placeholder species Chipmunk and Frog (colored boxes, not wild-catchable) | `resources/monsters/species/chipmunk.tres`, `frog.tres`; `base_species_id` |
| Baby base stats | an exact copy of the Pedigree's (GDD: quality from care is OPEN) | `Breeding.create_offspring()` |
| Recipe knowledge (GDD: found / Tavern / villagers) | every recipe works from the start | `BreedingRecipe.starts_known` (not enforced) |
| Climate and recovery timers (GDD) | not modelled; every day counts | `Incubation.climate_ok` |
| Nursery building and window | placeholder drawing, top of the farm next to the barn | `scenes/world/nursery.tscn`, `scripts/ui/nursery_ui.gd` |

