# Cinderkin

Test creature for the creature-loop slice. Concept image: `assets/reference/cinderkin_concept.jpg`.
Sources: GDD ("Monster ideas so far", "Breeding modifiers"), Founders Document (lore entry, Waxweed entry).

## From the GDD
- A chipmunk (Critter family) combined with the Fire modifier.
- Because Fire is a breeding modifier, Cinderkin is a modifier-result monster: it stays in the Critter family.
- Breeding a Cinderkin with another monster gives the plain base species, not a Cinderkin; with a different-family monster and no recipe it follows the family grid using the Critter family (example in the GDD: Cinderkin x Reptile gives the Critter and Reptile cell).

## From the Founders Document (lore)
- "A small flying creature resembling a sugar-glider and hedgehog hybrid."
- Feeds on **wet Waxweed**, converting the oil into **flammable spines** as a defense mechanism.
- Considered a pest and killed on sight by people.
- Exceptionally old specimens reportedly produce **blue flame** and are virtually mythical.
- Waxweed: a thick moss growing on trees and forest floors. Harmless when wet; once dried it makes an extremely flammable oil. Must be transported wet.

## Compendium entry
> Cinderkin — A small flying creature resembling a sugar-glider–hedgehog hybrid. Feeds on wet Waxweed, converting the oil into flammable spines as a defense mechanism. Considered a pest and killed on sight. Exceptionally old specimens reportedly produce blue flame and are virtually mythical.

## Lore and behavior (user ruling)
- **Fire is only a defense.** A calm Cinderkin shows no fire at all.
- Forages **Wet Waxweed** at the base of trees, then climbs the trees and glides from tree to tree.
- Its fur hides **tiny spikes of calcified Waxweed oil**. In danger it extends the spines and ejects oil, which ignites from the heat; the spines burn until it calms down.

## Look (v4, current art)
Soft warm grey-brown sugar-glider/hedgehog: round body, cream face and belly, huge amber eyes with highlights, rosy cheeks and whisker dots, big pointed ears with pinkish-orange insides, dark dorsal stripe, gliding membrane folded along the flanks (darker edge), fluffy tail. The spines stay hidden in the fur, seen only as a few waxy pale-green / amber glints along the back. Cute and soft when calm; spiky and ablaze only in defense.

## States (art)
| State | Art | Notes |
|-------|-----|-------|
| Calm (idle = foraging, walk) | `assets/sprites/cinderkin.png` | sniff, nose twitch, ear flick, head bob to the ground; no fire |
| Defense | `cinderkin_actions.png` row 0, row 1 | puff, spines extend, oil spray, spark, ignite, flare, burn loop; calm-down with smoke |
| Climb | `cinderkin_actions.png` row 2 cols 0-3 | up a trunk |
| Glide | `cinderkin_actions.png` row 2 cols 4-7 | membranes spread |
| Eat | `cinderkin_actions.png` row 3 cols 0-3 | Wet Waxweed |
| Startled | `cinderkin_actions.png` row 3 cols 4-7 | precedes defense |
| Portraits | `assets/portraits/cinderkin_portrait.png` (calm), `cinderkin_portrait_defense.png` | |
Frame tables, fps and anchors: `assets/ART_NOTES.md`.

## Future art (not drawn yet)
- **Ancient blue-flame Cinderkin** (S rank, virtually mythical): same body with blue flame in defense. Needs blue-flame palette colours, to be added then.
- Evolution stages from the user's early rendition (baby without membranes; evolved darker form) are on hold pending the v4 direction.

## Proposed test data (placeholders unless marked from lore)
| Field | Value | Source |
|-------|-------|--------|
| Species | Cinderkin | GDD |
| Family | Critter | GDD |
| Modifier | Fire | GDD |
| Biome | Woodland (Waxweed grows on forest trees and floors) | inferred from lore |
| Favorite food | Wet Waxweed | lore |
| Gender | random | GDD |
| Rank | D to S; rare old blue-flame variant could be a very high rank | idea from lore |
| Stats | HP/STR/DEF/INT/SPD ranges are placeholders | open |
| Taming | Food (Waxweed) as the first test method | proposal |
| Overworld size | Tiny size class: ~12x10 px head + body in 32x32 cells (ears and tail extend), 4 idle + 4 walk frames, plus the action sheet | user ruling (size classes), ART |

## Rulings (user, 2026-11-01)
- Wet Waxweed is farmable, but the patch must be placed **near trees**.
- The blue-flame old Cinderkin is **S rank**.
- Cinderkin **glides in game**, usually from tree to tree.
- It **can be caught in the wild** (not only bred).
