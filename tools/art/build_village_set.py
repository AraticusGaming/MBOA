#!/usr/bin/env python3
"""Village prop set from Grok's village images (Tim, 2026-11-29).

Sources (fake-pixel, ~8 px per art pixel): assets/reference/grok_village/props.jpg
(3x4 grid of props on green) and houses.jpg (finished thatched houses, bottom row).
Each piece is cropped, run through tools/art/pixelize.py (palette lock, outline),
trimmed and packed into assets/sprites/village_props.png + village_props.json
(rects, bottom-centre anchors, collision boxes). One sheet for all seasons for now.

  python3 tools/art/build_village_set.py

Not used: the bush (green background ate it; regenerate on magenta), Grok's trees
(the game has its own), and the tile sheet (tiles don't tile).
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "assets/reference/grok_village"
OUT_PNG = ROOT / "assets/sprites/village_props.png"
OUT_JSON = ROOT / "assets/sprites/village_props.json"

CW = 1408 // 4
ROWS = [0, 470, 940, 1408]
# kind: (source, crop box, content height px, cell, collision box (w, h) at the base)
PIECES = {
    "barrel":   ("props.jpg", (0 * CW, ROWS[0], 1 * CW, ROWS[1]), 20, "32x32", (12, 6)),
    "crate":    ("props.jpg", (1 * CW, ROWS[0], 2 * CW, ROWS[1]), 18, "32x32", (14, 6)),
    "fence":    ("props.jpg", (2 * CW, ROWS[0], 3 * CW, ROWS[1]), 16, "32x32", (20, 4)),
    "well":     ("props.jpg", (1 * CW, ROWS[1], 2 * CW, ROWS[2]), 32, "48x48", (26, 10)),
    "lantern":  ("props.jpg", (2 * CW, ROWS[1], 3 * CW, ROWS[2]), 28, "32x32", (4, 3)),
    "logs":     ("props.jpg", (3 * CW, ROWS[1], 4 * CW, ROWS[2]), 20, "32x32", (18, 6)),
    "signpost": ("props.jpg", (3 * CW, ROWS[2], 4 * CW, ROWS[3]), 22, "32x32", (4, 3)),
    "house_a":  ("houses.jpg", (0 * CW, 1030, 1 * CW, 1400), 84, "128x128", (70, 28)),
    "house_b":  ("houses.jpg", (1 * CW, 1030, 2 * CW, 1400), 80, "128x128", (82, 26)),
    "house_c":  ("houses.jpg", (2 * CW, 1030, 3 * CW, 1400), 96, "128x128", (76, 30)),
}


def _largest_parts(im: Image.Image, min_share: float = 0.3) -> Image.Image:
    """Drops stray specks: keeps connected pieces of at least `min_share` of the
    biggest one (the lantern's glow came out as a loose pixel beside it)."""
    import numpy as np
    a = np.array(im)
    solid = a[:, :, 3] > 0
    lab = np.zeros(solid.shape, int)
    sizes = {}
    n = 0
    for y, x in zip(*np.nonzero(solid)):
        if lab[y, x]:
            continue
        n += 1
        stack = [(y, x)]
        lab[y, x] = n
        cnt = 0
        while stack:
            cy, cx = stack.pop()
            cnt += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = cy + dy, cx + dx
                    if 0 <= yy < a.shape[0] and 0 <= xx < a.shape[1] and solid[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n
                        stack.append((yy, xx))
        sizes[n] = cnt
    if not sizes:
        return im
    big = max(sizes.values())
    keep = {k for k, v in sizes.items() if v >= big * min_share}
    a[~np.isin(lab, list(keep)) & solid] = 0
    return Image.fromarray(a)


def main() -> None:
    tmp = Path(tempfile.mkdtemp())
    pieces = {}
    for kind, (src, box, h, cell, solid) in PIECES.items():
        x0, y0, x1, y1 = box
        crop = Image.open(REF / src).convert("RGB").crop((x0 + 6, y0 + 6, x1 - 6, y1 - 6))
        cp = tmp / f"src_{kind}.png"
        crop.save(cp)
        out = tmp / f"px_{kind}.png"
        subprocess.run([sys.executable, str(ROOT / "tools/art/pixelize.py"), str(cp), str(out),
                        "--height", str(h), "--cell", cell, "--outline", "wrap", "--max-colors", "16",
                        "--preview-scale", "1"], check=True, capture_output=True)
        im = _largest_parts(Image.open(out).convert("RGBA"))
        bb = im.getbbox()
        pieces[kind] = (im.crop(bb), solid)
    # Shelf-pack left to right, 2 px gaps.
    pad = 2
    width = sum(p[0].width for p in pieces.values()) + pad * (len(pieces) + 1)
    height = max(p[0].height for p in pieces.values()) + pad * 2
    sheet = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    meta = {"village_props.png": {}, "anchor": "bottom-centre", "solid": {}}
    x = pad
    for kind, (im, solid) in pieces.items():
        sheet.alpha_composite(im, (x, pad))
        meta["village_props.png"][kind] = [x, pad, im.width, im.height]
        meta["solid"][kind] = list(solid)
        x += im.width + pad
    sheet.save(OUT_PNG)
    OUT_JSON.write_text(json.dumps(meta, indent=1))
    print("wrote", OUT_PNG.relative_to(ROOT), sheet.size, "and", OUT_JSON.name)


if __name__ == "__main__":
    main()
