# MBOA Open Questions

The GDD's own list is at the end of `docs/GDD.md` and is the master list. This file adds priorities and
the inconsistencies and gaps found when reviewing the GDD. Undecided numbers go in config resources.

## Resolved (see `docs/DECISIONS.md`)
Pass-out money penalty (10%), clock numbers, habitat gating, starting biome, family grid diagonal, stat letter bands, villager table.

## Priority now (blocks or shapes Milestones 1.5 to 3)
1. Pass-out: size of the fixed bonding drop, and whether the ~1-3% reputation hit is in (and the exact value).
2. Which tournaments are story gates, and how many seasons the player can delay each one.
3. Crop growth days per stage, season assignments, and tool upgrades.
4. Stamina cost per tool use and what "health" means outside battle.
5. Traps: cost, tier and bait effect on catch chance; which monsters are passive and trappable (Milestone 2 Assessment needs at least a simple rule).
6. Do seasons change anything beyond crops and favorite foods?
7. Stat letter bands for stats with other ranges (such as 1-25), and the stat ranges per stat.

## Breeding (Slice 4, wired as data with placeholders)
8. Which species lay eggs and which give birth, and how many days (2-4) each takes (`BreedingProfile` per species; family split is the placeholder).
9. Does a breeding modifier work when the two parents are different families? (Now: yes, by the Pedigree's family.)
10. Is breeding Cinderkin x Cinderkin giving a plain Chipmunk what you want? (GDD: modifiers don't pass on.) Do Chipmunk and Frog exist as wild, catchable species?
11. How does care raise offspring quality (GDD: a baby can out-rank its parents)? Babies copy the Pedigree's base stats for now.
12. Does breeding cost anything (bond, the star, Coins), and how many babies per breeding?
13. Permanent death: what can kill a monster (old age, battle, neglect), is there any warning first, and what happens to its parentage records?
14. Traits: the trait list, how care earns them, inheritance odds, and which negative traits neglect causes.
15. Lineage: how many generations, how big the bonus, and does a cross-species breeding reset it?
16. Aging: how long monsters live, what changes as elders, and does age tie into permanent death?

## Remaining notes
- **Tired at midnight.** The GDD gives the state but not its effect (slower movement? less stamina?).
- **Climate** in the GDD means the egg or pregnancy environment, not weather (Milestone 7).
- **Angie** is Arena Admin / Receptionist in the villager table but runs the Assessment in the opening.
- The family crossing grid is empty (49 cells to fill; the 7 diagonal cells are the Pedigree species).
- A map including the biomes "will be supplied separately", which Milestone 6 needs.

## Later (listed in the GDD, not blocking)
Portal costs, egg versus pregnant per species, hatching and pregnancy time, recovery timers and wild-again monsters, appraiser and appraisal skill (Devon is the Monster Evaluator), egg evaluation, skill inheritance and skill slots, modifier list (elements and plants), barn upgrade costs, wild recruit odds, Vet cost and bond loss, recipes and villager friendship levels, trap costs, reputation thresholds and scoring, date outcomes and cooldown, other trainers' role, mobile pricing and controls, canon status of Ahymn, prices and release rewards, care effect on offspring quality, single or combined taming methods.
