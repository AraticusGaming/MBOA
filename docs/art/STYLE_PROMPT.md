# MBOA Art Pipeline and Style Bible

One style for the whole game: cozy 16-bit, Stardew Valley / Sun Haven feel. Every sprite goes
through the **same three steps**, so poses, frames and new assets made months apart still match.

1. **Generate** a painted / fake-pixel source with the image generator, using the LOCKED base
   prompt below + one asset template. Always attach the asset's approved reference images
   (for Cinderkin: `assets/portraits/cinderkin_portrait.png` at 8x and the GPT concept crop).
2. **Pixelize** with `tools/art/pixelize.py` (chroma removal, crop, block downscale, palette
   lock to `tools/art/palette.py`, alpha 0/255, outline cleanup, cell placement).
3. **Hand-fix** only broken pixels via a per-asset JSON fix list in `tools/art/fixes/`
   (eyes, catchlights, nose, stray pixels). Never redraw or regenerate fur/bodies in code.

Raw generations are kept in `/workspace/reference/gen/` (box) so any sprite can be rebuilt.

## Locked base prompt (paste verbatim, never edit per asset)

```
16-bit pixel art game sprite in a cozy Stardew Valley / Sun Haven style. Clean hard square
pixels, no anti-aliasing, no blur, no gradients, warm limited palette. A 1-pixel dark warm
plum-brown outline (#2b1d24) around the whole silhouette, never pure black. Soft top-left
lighting with 2-3 shade steps per material. 3/4 top-down game camera view. Single subject
centered with generous empty margin, full body visible, on a perfectly plain flat solid
magenta #FF00FF background. No text, no border, no ground shadow, no scenery, no particles.
```

Rules: subject always magenta-backed (the generator returns roughly #C81C6C; pixelize samples
the real border colour, so the exact shade does not matter). Never ask for a green, orange or
grey background (it collides with foliage, embers and fur). 1:1 aspect for creatures/items/
portraits, 3:4 for characters and trees.

## Asset templates (append after the base prompt)

**Creature, overworld**
```
Subject: <Name>, <one-line species description>, <pose: sitting / standing on all four legs>,
facing the viewer in a front 3/4 view, <mood>. <Fur/skin colours>, <eye colour> huge round eyes
with a dark pupil and a white catchlight, <signature features>. Chibi proportions: big head,
small body. Same character as the reference images. <State: calm, no flames / etc.>
```
Pixelize: `--height` by size class (below), `--cell 32x32` (Large: `64x64`), `--ramp <name>`,
`--outline wrap`.

**Portrait (64x64)**
```
Subject: head-and-shoulders bust of <Name>, 3/4 view, looking slightly toward the viewer,
<expression>. <colours/features>. Fills most of the frame, top of ears may touch the edge.
```
Pixelize: `--height 60 --cell 64x64 --outline keep --method feature`.

**Item / crop icon (16x16)**
```
Subject: a single <item>, inventory icon, slightly angled 3/4 view, bold simple shape,
readable at tiny size, <colours>.
```
Pixelize: `--height 14 --cell 16x16 --outline wrap`.

**Crop growth strip (16x16 frames, 4 stages per generation)** - locked base prompt + (used for the
starter crops, see `tools/art/build_starter_crops.py`):
```
Subject: a 2x2 grid of four separate growth stages of ONE <crop>, each stage centered in its own
quadrant with lots of empty magenta space between them, none touching. Drawn as a tiny
low-resolution sprite with very large chunky pixel blocks (like a 16 by 16 pixel sprite scaled up
12 times), minimal detail, only 4 to 6 big simple shapes per plant. IMPORTANT: no soil mound under
the plants in the last three quadrants, the plant stands directly on a single thin flat strip of
brown soil only about one pixel block tall. Only the top-left quadrant shows a small low brown soil
mound with one pale seed pixel. Top-right: <sprout>. Bottom-left: <growing>. Bottom-right: <ripe>.
Same plant in every quadrant, getting bigger each stage.
```
Pixelize each quadrant (`crop_grid` 2x2) with ramp `crops` minus the hues of the other crops,
heights seed 5 / sprout 9 / growing 12-13 / ripe 15, `--outline wrap` (lush_shadow), outline next
to warm fill re-coloured plum. Item icons: same base + "inventory icon" template, `--height 14`.
Dark-red generations collide with the magenta key, so a *dried* variant is made by a palette remap
of the moist icon, not generated.

**Tile / prop (16x16 grid)**
Ground tiles must be seamless and are still built in code from palette stamps
(`gen_slice3_woodland.py` etc.); generate only *props* (rocks, stumps, bushes) with:
```
Subject: a single <prop>, 3/4 top-down view, sitting on nothing, <colours>.
```
Pixelize: `--height <multiple of 16 minus 1> --cell 16x16|32x32 --outline wrap`.

**Terrain / ground texture (seamless 16x16 tiles)** - no base prompt (no magenta, no outline):
```
Seamless tileable ground texture for a cozy 16-bit pixel art farming game in the style of
Stardew Valley / Sun Haven. Straight top-down view, flat even lighting from the top-left, no
perspective, no vignette, no shadows from objects, no borders, no text. Clean hard square
pixels, no anti-aliasing, no blur, warm limited palette. The whole square is filled edge to
edge with an even pattern. Left half: <material A, evenly distributed small details, no large
features>. Right half: <material B>. A straight vertical boundary between the two halves.
```
16:9, two materials per generation. Then
`python3 tools/art/texture_tiles.py SWATCH OUTDIR --grass x0,y0,x1,y1 --dirt x0,y0,x1,y1`:
downscale to the native grid (`--native 3.33` source px per game px), quantise to a ground ramp
(`forest_grass`, `forest_dirt`), make a periodic BASE tile (stochastic offset blend, no averaging),
make variants that share the BASE's outer ring (any mix tiles seamlessly), and build the 16-tile
path autotile (mask N=1,E=2,S=4,W=8, arms cross borders at px 2-13, 1px dark dirt rim on the
shaded side, sparse grass overhang). Place variants base-dominant (~70% base) in maps.
Ground ramps must exclude `moss` and `green_dark`-heavy tones: moss turns lime grass olive and
dark specks make the 16px repeat visible.

**Props (multi-prop sheet)**: base prompt + "A 2x2 grid of four separate <biome> props, each
centered in its own quadrant with lots of empty magenta space between them, none touching: ...".
Split the sheet into quadrants, then pixelize each (`--ramp forest_props --outline wrap`).

**Tree (48x80 cell)**: `--height 78 --cell 48x80`, template "Subject: a single <species> tree,
<stage>, <season>, full canopy and trunk base visible".

## Size specs (native pixels, never mixed scales)

| Asset | Cell | Content target |
|---|---|---|
| Tiles, items | 16x16 | items ~14px tall |
| Characters | 16x32 | ~30px |
| Creature Tiny (Cinderkin) | 32x32 | 16-18px tall incl. ears |
| Creature Small | 32x32 | ~16-20px body |
| Creature Medium | 32x32 | 24-30px |
| Creature Large | 64x64 | 48px+ |
| Portraits | 64x64 | ~60px |
| Trees | 48x80 | ~78px |

Anchor: bottom-center, 1px foot margin. Game: 640x360 base, integer scale, nearest filter.

## Palette and ramps

Only `tools/art/palette.py` colours (indices 0-56) + full transparency. Each asset has a
**ramp** in `pixelize.py` `RAMPS` (e.g. `cinderkin`: outline, 3 fur greys, cream shade, cream,
white, pink, 5 embers). An asset may only use its ramp; add a ramp when adding an asset, append
new palette colours at the end only.

## Pixelize reference

```
python3 tools/art/pixelize.py IN.jpg OUT.png --height 18 --cell 32x32 \
    --method feature --outline wrap --edge-share 0.45 --contrast 1.5 \
    --ramp cinderkin --max-colors 0 --fix tools/art/fixes/<asset>.json
python3 tools/art/preview_sprite_context.py /workspace/preview/<name>_compare.png OUT.png \
    --portrait assets/portraits/<asset>_portrait.png --labels "A"
```
Downscale methods tested on the Cinderkin (box / mode / edge / feature): `box` is muddy, `mode`
breaks the outline and loses eyes, `edge` thickens lines into blobs; `feature` + `--outline wrap`
(silhouette outline rebuilt 1px outside, interior from the commonest non-line colour, salient
colours boosted by `--contrast`) gave the cleanest result and is the default.

Fix-list coordinates are content coordinates (the cropped sprite, wrap outline included,
before placing in the cell). Write fixes as `{"x,y": "palette_name"}` or `null` to clear.

## Known limits

- The generator will not draw at true low resolution (asked for "24x24 sprite", it returned
  the same ~55px-detail image), so Tiny creatures are a ~3x reduction and the face (eyes, nose)
  always needs a small fix list. Bigger classes need fewer fixes.
- Animation frames: generate each pose with the previous accepted frame attached as reference,
  same prompt, same `--height` and ramp; expect per-frame fix lists.

## Target look (forest v3, described in words; third-party reference art is never used as input)

Lush, saturated, cozy (Sun Haven / Stardew feel): big rounded clumpy canopies built from puffy
leaf clusters with bright top-left highlights and deep teal-green undersides; trees and props sit
on soft dark ground-shadow ellipses; grass is raised organic blobs of calm deep green with readable
blade clusters (3-5px blades: light tip, mid body, dark root) separated by flat areas, a darker
rim and blade fringe overhanging warm orange-brown dirt; paths wind; no hard 90-degree corners in any terrain
transition. Foliage outline colour is `lush_shadow` (pixelize `--outline-color lush_shadow`),
bark/stone keep the plum `outline`. Terrain edges are built by `tools/art/blob_autotile.py`
(47-tile blob, analytic rounded shapes), not cut from masks.

Grass blades and tall grass are hand-drawn stamps (`tools/art/grass_blades.py`), never generated
noise. Canopies are re-toned by source luminance into the lush ramp with deep teal undersides
(`canopy_deep`/`lush_shadow`); no warm specks inside foliage.

## Seasons (every biome)

Each biome ships four sheets per family with identical layouts (`{sheet}_{season}.png`).
Summer is the only hand-tuned master; spring, fall and winter are produced by
`tools/art/seasons.py` (per-group palette remap + interior-only extras: spring flowers, fall leaf
litter, winter snow specks). When generating a new biome asset, generate and pixelize it once in
its summer look and assign it a season group (`ground`, `dirt`, `deciduous`, `evergreen`, or a new
group with its own remap). Season-specific extras (snow caps, fallen leaves) stay small, on
interior pixels only, so tile seams and sprite rects never change between seasons.
