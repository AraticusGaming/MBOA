# MBOA Design Decisions (rulings from the user)

These rulings supplement `docs/GDD.md`. The user should fold them into the GDD text; until then this file wins
where it differs from the GDD. Dated entries, newest last.

## 2026-11-01
- **Tournaments are not fully optional.** The player must compete in tournaments to move the story forward. (The GDD says each seasonal tournament is optional; read that as: seasons that are not story gates can be skipped.) Which tournaments are story gates is not yet decided.
- **Habitats.** The player can build the base version of every biome habitat given the required materials. Winning tournaments unlocks habitat upgrades and may unlock new areas to explore.
- **Starting biome.** The farm starts with the first monster's biome habitat already built.
- **Pass-out penalty.** The player loses 10% of what they carry at the time. (Money confirmed by the GDD; whether carried items are included is to be confirmed.) The fixed bonding drop for monsters with the player is still undecided.
- **Clock.** Wake at 6:00 AM, 30 days per season, 60 real seconds per in-game hour.
- **Family grid.** The diagonal cells (same family) produce the same monster, since both parents are the same family: the Pedigree parent's species.
- **Stat letters for a 1-20 stat.** D 1-4, C 5-9, B 10-14, A 15-17, S 18-20. (Bands for stats with a different range, such as 1-25, are not defined yet.)
- **GDD source.** The PDF (`docs/GDD.pdf`) is the original and includes the villager table, which the markdown version dropped. The family crossing grid is empty in both.
- **Skipping a tournament.** Nothing bad happens. The player gets more time to prepare and can try at the next tournament. (Story tournaments gate progress, but skipping one only delays it.)
- **Pass-out, items.** Money only, not items. Possible additional ~1-3% reputation hit (not yet implemented; reputation arrives in a later milestone).
- **Angie.** Receptionist (Arena Admin) who runs the Assessment.
- **Tools.** Sickle clears grass and weeds; pickaxe breaks rocks. (confirmed)
- **Crops.** Out-of-season crops die at season change. (confirmed)
- **Stamina.** About 2 per tool use; at 0 movement is slowed to 50%, not stacking with tired. (confirmed)
- **Refills.** Eating refills depending on the food eaten (food values to come); the hot spring refills at a steady rate.
- **Player health.** The player may not need HP at all; stamina is the main bar. Health bar is on hold pending a decision.
- **Pass-out.** 10% of money plus a 1-3% reputation hit.

## 2026-11-27
- **Breeding takes time.** Not instant: an egg hatches or a baby is born 2-4 days after breeding, depending on the creature (set per species). Wired as `BreedingConfig.min_days` / `max_days`; per species in `BreedingProfile.incubation_days`.
- **Eggs and live birth.** Species are split between laying eggs and giving birth. Which species do which is still to be set per species; until then a placeholder split by family (birds, reptiles, insects, arachnids, aquatic lay eggs; beasts and critters give birth) in `BreedingConfig.reproduction_by_family`.
- **Permanent death.** Monsters can die for good. How (old age, battle, neglect) is not decided; not implemented yet.
- **Ideas taken from Knights of Ages** (direction, details to design):
  - **Traits:** random and care-earned traits that change stats and can pass to offspring; this is how care raises offspring quality (GDD "Quality").
  - **Neglect leaves a mark:** poor care can give a lasting negative trait that offspring can inherit.
  - **Lineage:** a purity count that grows each generation a line stays one species, giving a small stat-growth bonus.
  - **Aging:** monsters grow old and become elders.
  - **Breeding festival:** a yearly seasonal event where visiting breeders offer rare monsters to pair with.

## 2026-11-27 (creature art)
Full spec in `docs/CREATURE_SPEC.md`.
- **Extra overworld animations:** yes (sleep, eat, happy, hurt).
- **Battle art:** a separate, much more detailed animated sprite; small creatures must still look small next to bigger ones.
- **Ages:** babies get a smaller sprite; elders look worn and old.
- **Ranks** influence a monster's colouring.
- **Male and female** look different enough to tell apart easily.
- **Eggs:** species-specific eggs are welcome if they stay cheap to make.
- **Colours:** up to 16 per creature, shades of its own primary colours, with black and white always included (e.g. Rockback: greens, gold, greys and browns).
- **No pure black or white** in creature palettes: ART's coloured-outline rule stands; each species uses its own darkest and lightest shade.

## 2026-11-27 (Cinderkin design, locked)
- **Fire is defense only.** A calm Cinderkin shows no flame and no visible spines. Flames (and the spines) appear only when it is threatened, attacked or spooked. (ART's v4 states already follow this.)
- **Membranes are bird-wing shaped, made of skin** (not the round sugar-glider flap): a long straight leading edge from wrist to a pointed tip, a scalloped trailing edge like the tips of flight feathers, and thin ribs running through the skin from the arm toward the edge.
- **They fold like a bird's wings.** When not gliding the membranes tuck neatly against the sides, ribs folded, tip pointing back along the body; they don't hang as loose flank skin. Spread only to glide (and in the defense display if it helps the pose).
- Concept direction: the user's preferred look is the big-eyed, fluffy-chested design (big amber eyes, cream chest ruff, orange-lined ears), with fire only in defense.

## 2026-11-28 (open farm)
Supersedes the earlier farm-rebuild zone plan (expansion zones, gold purchase and tournament unlock are dropped). Full plan in `docs/FARM_REBUILD.md`.
- **No locked zones.** The whole farm is open from day one. It starts covered in debris (rocks, stumps, logs, weeds, bushes, trees) that the player clears with tools. No zone unlock system, no gold purchase, no `unlock_tournament_id`.
- **Fences are placeable.** The player places their own fences (and gates). Only the pasture comes pre-fenced. The crop field is not pre-fenced.
- **House:** a log cabin (exterior only; sleep at the door). **Barn:** rough-cut timber. The nursery follows the same style. All match the new 16-bit grassland look and the earlier oak / pine / birch / maple trees.
- **Layout follows Stardew Valley's Standard Farm:** house toward the top with the shipping bin beside it, a small cleared patch near the house, one big open debris-covered field filling most of the map, ponds toward the lower side, forest border, exits on the edges. Adapted to 80×64 tiles.
- **No Woodland pen on the farm for now.** Habitats stay on hold. That north-west corner is open field. The existing pen scene and code stay in the repo; remove or hide the node from `farm.tscn`, do not delete it from the project.
- **All dirt is plantable.** The field is mostly baked dirt, with only a few scattered decorative grass patches (not tillable; hoeing grass into dirt is not required). A heavy mixture of clearable plants and shrubs (weeds, tall grass tufts, bushes, shrubs) sits on the dirt, plus rocks, stumps and logs.
- **Unchanged:** shipping bin only, no farm shop (the placeholder shop counter stays only until a seed source replaces it); earlier trees only.
