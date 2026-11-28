# MBOA Creature Spec

The rules every creature's art follows, so ART, the code and new species all fit together.
Rulings from the user (2026-11-27) are marked **Ruling**; ART's existing conventions (from
`assets/ART_NOTES.md` on `art/creature-sizes`) are marked **Set**; suggestions still waiting for
a yes are marked **Proposed**. When this file and older notes differ, this file wins.

## 1. Style
- **Set.** Strict 16-bit, cozy, Stardew-like. Clean pixels, no anti-aliasing, no blur, one
  pixel scale inside each view (overworld or battle; see 5). Hard alpha only (0 or 255).
- **Set.** Outlines are coloured, never pure black. Fur and bodies use the species' darkest
  shade; flames use a dark red.

## 2. Colour: one 16-colour palette per species
- **Ruling.** Each creature has up to **16 colours**, built as shade ramps of its own primary
  colours, plus its darkest and lightest values. No pure black or white (ruling 2026-11-27:
  ART's coloured-outline rule stands).
  Example, **Rockback**: shades of green (skin), grey and brown (shell), gold (eyes).
- **Proposed** palette shape (16 slots, fixed order so every species works the same way):

| slots | use | Rockback example |
|------:|-----|------------------|
| 0 | darkest / outline | near-black green-brown |
| 1-4 | primary ramp (main body colour), dark to light | greens |
| 5-8 | secondary ramp | shell greys or browns |
| 9-11 | accent ramp | eye golds |
| 12-14 | spare (a fourth ramp, effects, glow) | belly cream, wet sheen |
| 15 | lightest / highlight | warm white |

- **Proposed.** Each species keeps its palette in `assets/palettes/<species>.png`, one row of
  16 swatches per look (rows listed in 6, 7 and 8). Sprites are drawn with the base row only.
  The game recolours them with a palette-swap shader, so a rank colouring, an elder or a
  variant costs one palette row, not a redrawn sheet.
- **Set → changed.** The 52-colour master palette (`tools/art/palette.py`) stays for tiles,
  buildings, items, UI and the player. Creature colours come from their species palette; any
  new colour a species needs is appended to the master palette as ART already does, so the
  master stays the single list of every colour in the game.

## 3. Size classes (overworld)
**Set** (user ruling, ART table). The class decides the drawn size and the sheet cell. Babies
and elders use their species' class (see 6).

| class | drawn head + body | tiles | cell | sheet (8 x 4 base rows) | pivot | example |
|-------|-------------------|-------|------|-------------------------|-------|---------|
| Tiny | ~8-12 px | half | 32x32 | 256x128 | (16, 32) | Cinderkin |
| Small | ~16 px | one | 32x32 | 256x128 | (16, 32) | Moss Bun |
| Medium | ~24-32 px (farmer height) | 1.5-2 | 32x32 | 256x128 | (16, 32) | Blue Jay |
| Large | ~48 px+ | 2-3 | 64x64 | 512x256 | (32, 64) | Bramble Cub |

Feet on the cell's last row; pivot bottom-centre. The farmer is a 16x32 frame (27 px tall).

## 4. Overworld sheet
- **Set.** Rows 0-3 = facing down, left, right (exact mirror of left), up. Columns 0-3 idle
  (6 fps), 4-7 walk (8 fps). Frame index = row * 8 + col.
- **Ruling + Proposed layout.** Extra animations appended below, facing down only, 4 frames each:

| row | cols 0-3 | cols 4-7 |
|----:|----------|----------|
| 4 | sleep (loop, 3 fps) | eat (loop, 6 fps) |
| 5 | happy / bond up (once, 8 fps) | hurt (once, 8 fps) |
| 6 | species special (optional, e.g. Cinderkin glide) | species special |

  Sheets grow to 8 x 7 (256x224, Large 512x448). Rows 0-3 never move.

## 5. Battle sprites
- **Ruling.** A separate, much more detailed animated sprite for battle. Small creatures must
  still read as small next to Medium and Large ones.
- **Proposed: a compressed battle scale.** Every battle sprite uses one shared pixel scale (no
  mixed pixel sizes in a battle), but the size classes are pulled closer together than in the
  overworld. A Tiny creature gets over 3x its overworld size in battle; a Large one about 2.5x. In the
  overworld Tiny to Large is about 1:4; in battle it is about 1:3, so a Cinderkin still looks
  small beside a Bramble Cub but has room for eyes, fur and flame detail.

| class | battle drawn height | battle canvas | detail vs overworld |
|-------|--------------------:|--------------:|--------------------:|
| Tiny | ~36-40 px | 48x48 | ~3.3x |
| Small | ~52-56 px | 64x64 | ~3.3x |
| Medium | ~76-88 px | 96x96 | ~3x |
| Large | ~112-124 px | 128x128 | ~2.5x |

  The battle view is 640x360 like the farm, so even two Large creatures a side fit.
- **Proposed.** One facing per battle sprite (three-quarter view facing right); the opponent's
  side is the mirror. Animations, one row each, 6 fps unless noted:

| row | animation | frames |
|----:|-----------|-------:|
| 0 | idle (loop) | 4 |
| 1 | attack | 6 |
| 2 | special / element attack | 6 |
| 3 | hit | 2 |
| 4 | faint | 4 |

  Canvas = the class's battle canvas; sheet = 6 columns x 5 rows.

## 6. Ages
- **Ruling.** Babies have a **smaller sprite**. Elders **look worn and old**.
- **Proposed.**
  - Baby: its own overworld sheet in the same cell and layout, drawn at about 60-70% of the
    adult's size with a bigger head and eyes and simpler markings. It uses the adult palette.
  - Elder: its own overworld sheet in the same layout, redrawn worn (greyed muzzle, scars,
    ragged ears or tattered fins, a lower, slower posture), plus an "elder" palette row that
    pulls the colours toward grey.
  - Battle sprites: adult only for now; babies and elders reuse it with their palette row
    until we know whether babies battle (open question C).

## 7. Male and female
- **Ruling.** Males and females should be **easy to tell apart**.
- **Proposed.** Each species picks one clear difference that reads at overworld size: a bigger
  crest or horns, a tail tuft, a mane, a different colour patch. It is drawn as an overlay
  sheet in the same layout (`<species>_male.png` / `_female.png` on top of the shared body), so
  the body is drawn once. Colour-only differences use a palette row instead.

## 8. Ranks and variants
- **Ruling.** Rank can **influence the colouring**.
- **Proposed.** One palette row per rank: D is dull and muted, rising to A rich and clean. S
  is the species' signature variant (the Cinderkin's blue flame), which may add a few pixels
  of overlay as well as its own row. Example: a Rockback's shell greys at D-C and warm browns
  at B-A.
  Palette rows in `assets/palettes/<species>.png`: 0 base, 1 D, 2 C, 3 B, 4 A, 5 S, 6 elder.

## 9. Eggs
- **Ruling.** Species eggs would be nice but cost assets.
- **Proposed.** One egg shape per egg-laying family (5 shapes: speckled bird egg, leathery
  reptile egg, insect cluster, silk-wrapped arachnid sac, jelly aquatic egg; beasts and
  critters give birth by default, see `DECISIONS.md`), each drawn with the species palette, so every species gets its
  own egg for one palette row. Egg sprite 16x16, with 2 wobble frames for "about to hatch".

## 10. Portraits
- **Set.** 64x64, bust view, transparent background, species palette.

## 11. Asset list per species

| asset | size | frames | notes |
|-------|------|-------:|-------|
| Overworld sheet, adult | class cell, 8 x 7 | ~48 | rows 0-3 set, 4-6 extra |
| Overworld sheet, baby | same | ~48 | smaller drawing |
| Overworld sheet, elder | same | ~48 | worn redraw |
| Male / female overlays | same layout | 2 sheets | only the difference |
| Battle sheet | class battle canvas, 6 x 5 | 22 | adult |
| Portrait | 64x64 | 1 | |
| Palette | 16 x 7 rows | - | base, D, C, B, A, S, elder |
| Egg | 16x16 | 2 | family shape + palette (egg-laying species only) |

Rank colours, elder colours and species eggs cost a palette row each, not new drawings.

## Locked species designs
- **Cinderkin:** see `DECISIONS.md` 2026-11-27 (Cinderkin design): defense-only fire, bird-wing
  shaped skin membranes that fold against the body like a bird's wings.

## Open questions
- **A.** Resolved 2026-11-27: no pure black or white; each species' darkest and lightest shade.
- **F.** Battle art style: the user wants the cartoon look of Nexomon's monsters (clean shapes,
  bold outlines, cel shading) rather than pixel battle sprites. Under discussion.
- **B.** Battle facing: three-quarter facing right for both sides (mirrored), or a back view
  for the player's creatures?
- **C.** Do babies and elders battle? If yes, do they need their own battle sprites?
- **D.** Permanent death: is there a death animation or grave/memorial art?
- **E.** Is the compressed battle scale (5) the look you want, or should battle keep the
  overworld's full 1:4 size range?
