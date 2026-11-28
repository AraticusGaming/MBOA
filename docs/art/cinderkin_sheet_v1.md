# Cinderkin sheet v1d (pipeline build, installed)

User-approved 2026-11-28 (v1 -> v1b mid-leg fix -> v1c real walk -> v1d tail-tip fix). Installed as
`assets/sprites/cinderkin.png` and `assets/sprites/cinderkin_actions.png` (same paths, size and
row/col layout as the v4 code-drawn sheets, so `cinderkin_frames.tres` and the tests are unchanged).

Build: `python3 tools/art/build_cinderkin_sheet.py [sheet.png actions.png] [--feet-y 31|30]`
(defaults: the two asset paths above, feet on y = 31). `--feet-y 30` reproduces the preview PNGs.

Sources: A2 (`assets/sprites/cinderkin_overworld.png`, approved single sprite; not modified) + 6
generations in `/workspace/reference/gen/ck_sheet_{side,back,glide,defense,climb,eat}.jpg` (box
only; locked STYLE_PROMPT base prompt, gen_a + A2 8x as references), pixelized with the A2
settings (feature, wrap, edge-share 0.45, contrast 1.5, cinderkin ramp; heights side 18, back 19,
glide 18, eat 18, climb 24, defense 21). Per-pose fix lists `tools/art/fixes/ck_sheet_*.json`
(cell coords on the feet-y-30 cell: eyes, noses, one paw, Waxweed highlight, and the leg fixes
below). Frames are only region moves of those bases (bob, ear flick, tail sway, leg stride),
eye-pixel swaps (blink) and flame colour cycling; `seal()` closes any fur edge a moved leg
uncovers with outline. No hand-typed sprite grids, no procedural fur.

## A2 pixels changed for the sheet (`ck_sheet_down.json`, cell coords, feet-y-30 cell)
- v1b mid-leg fix (cream chest bar x14-15 read as a 3rd leg): (14,27) (15,27) fur_grey_dark,
  (14,28) (15,28) outline, (14,29) (15,29) transparent.
- v1d tail-tip fix (light tail tip on the ground at x20-21 read as a 3rd paw): (21,27) (20,28)
  (21,28) (21,29) fur_grey, (20,29) fur_grey_dark; light tip moved up the tail curl: (22,25)
  cream, (22,26) (23,26) fur_grey_light.
- `ck_sheet_climb.json`: hanging tail tip toned grey (13,27) (14,27) (14,28) light grey / grey.
Rule checked on every down-derived frame: exactly two light paws reach y >= 28.

## Pivot (Cody)
32x32 cells, bottom-center pivot (16, 32), AnimatedSprite2D offset (0, -16): grounded frames
stand on y = 31, same as v4. The builder works on A2's placement (feet y = 30, the pipeline's
1 px foot margin) and drops every cell 1 px on export. `cinderkin_overworld.png` itself still has
feet on y = 30: if it is used as a Sprite2D, use offset (0, -15).

## cinderkin.png (256x128)
| Row | Facing | Cols 0-3 idle (6 fps loop) | Cols 4-7 walk (8 fps loop) |
|---|---|---|---|
| 0 | down | 0 = A2 + leg fixes, 1 inhale, 2 ear flick, 3 blink + tail sway | 4 left paw steps forward (1 px lower/outward) + head/wings sway, 5 passing bob, 6 right paw steps, 7 passing bob |
| 1 | left | base, inhale, ear flick, blink + tail | trot: 4 near-front + far-hind reach, 5 far-front + near-hind swing (lifted) + bob, 6 far-front + near-hind reach, 7 near-front + far-hind swing + bob; tail lags |
| 2 | right | pixel mirror of row 1 | pixel mirror of row 1 |
| 3 | up | base, inhale, ear flick, tail sway | 4 hind paw steps back (toward camera) + sway, 5 bob, 6 paw tucks + sway, 7 bob |

## cinderkin_actions.png (256x128), layout kept from v4
| Row | Cols | Anim | Frames | fps | Loop |
|---|---|---|---|---|---|
| 0 | 0-7 | defense: 0 alarmed (ears up), 1 spines out (cold), 2 oil spray, 3 spark, 4 ignite, 5 flare, 6-7 burn | 8 | 10 | once, then loop 6-7 |
| 1 | 0-3 | burn (flame flicker on the defense pose, 3/4 left; right = flip_h) | 4 | 10 | yes |
| 1 | 4-7 | calm_down: flames die, smoke, smoke, settle (calm blink, down) | 4 | 8 | no |
| 2 | 0-3 | climb (from behind, diagonal paw pairs) | 4 | 8 | yes |
| 2 | 4-7 | glide (membranes spread, beat + float) | 4 | 8 | yes |
| 3 | 0-3 | eat Wet Waxweed (happy closed eyes, chew bob, tail) | 4 | 6 | yes |
| 3 | 4-7 | startled (ears up, hop 2 px, 1 px, land) | 4 | 10 | no |

## Differences from the v4 sheets (for Cody)
- Same size, cells, indices, fps and pivot. No code change needed.
- Facing notes: burn / calm_down are a 3/4-left pose (v4 said left); calm_down's last frame is the
  calm down-facing sprite. Defense frame 0 is down-facing, frames 1-7 the 3/4-left defense pose.
- Old generators `gen_cinderkin.py` / `gen_creature_sizes.py` still write the v4 Cinderkin
  sheets; re-run `build_cinderkin_sheet.py` after them.
