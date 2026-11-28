"""Seasons: every biome sheet exists per season with IDENTICAL layout. A season = palette remap
of the summer art (per asset group) + small extras stamped on top (spring flowers, fall leaf
litter, winter snow specks). Summer is the master; never hand-edit the other seasons.

Groups: ground (grass/shade tiles), dirt (dirt tiles/lip), deciduous (round tree, bushes, fern,
grass props), evergreen (pine), rock (moss on stones follows the season too)."""
import numpy as np

from palette import IDX

SEASONS = ("spring", "summer", "fall", "winter")
_ = IDX


def _m(d):
    return {IDX[k]: IDX[v] for k, v in d.items()}


REMAP = {
    "spring": {
        "ground": _m({"lush_shadow": "green_forest", "lush_dark": "green", "lush_mid": "green_grass",
                      "lush_light": "green_light", "lush_hi": "green_pale"}),
        "dirt": {},
        "deciduous": _m({"lush_shadow": "green_forest", "lush_dark": "green", "lush_mid": "green_grass",
                         "lush_light": "green_light", "lush_hi": "green_pale"}),
        "evergreen": _m({"lush_hi": "green_light", "lush_light": "green_grass"}),
    },
    "summer": {"ground": {}, "dirt": {}, "deciduous": {}, "evergreen": {}},
    "fall": {
        "ground": _m({"lush_shadow": "loam_dark", "lush_dark": "grass_fall_dark", "lush_mid": "grass_fall",
                      "lush_light": "grass_fall_light", "lush_hi": "gold"}),
        "dirt": {},
        "deciduous": _m({"canopy_deep": "red_dark", "lush_shadow": "red_dark", "lush_dark": "rust",
                         "lush_mid": "orange", "lush_light": "gold", "lush_hi": "yellow"}),
        "evergreen": _m({"lush_hi": "lush_light", "lush_light": "lush_mid", "lush_mid": "lush_dark",
                         "lush_dark": "lush_shadow", "lush_shadow": "canopy_deep"}),
    },
    "winter": {
        "ground": _m({"lush_shadow": "blue_light", "lush_dark": "snow_shade", "lush_mid": "snow",
                      "lush_light": "white_warm", "lush_hi": "white_warm"}),
        "dirt": _m({"earth_dark": "brown_dark", "earth": "brown", "earth_light": "brown_mid",
                    "tan": "stone_light"}),
        "deciduous": _m({"canopy_deep": "stone_dark", "lush_shadow": "bark_grey", "lush_dark": "snow_shade",
                         "lush_mid": "snow", "lush_light": "white_warm", "lush_hi": "white_warm"}),
        "evergreen": _m({"lush_hi": "white_warm", "lush_light": "snow", "lush_mid": "pine",
                         "lush_dark": "pine", "lush_shadow": "canopy_deep"}),
    },
}


def remap(idx, season, groups):
    """apply the season's remaps for the listed groups (in order) to an index array (-1 kept)."""
    out = idx.copy()
    for g in groups:
        for a, b in REMAP[season].get(g, {}).items():
            out[idx == a] = b
    return out


def _hash(*v):
    h = 2166136261
    for x in v:
        h = ((h ^ (int(x) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    # murmur3 finaliser: plain FNV leaves the high bits correlated with x -> visible streaks
    h ^= h >> 16; h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13; h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 0xFFFFFFFF


LITTER = [[(0, 0), (1, 0)], [(0, 0), (0, 1)], [(0, 0), (1, 1)]]


def extras(idx, season, kind, key=0):
    """small per-season details on a 16x16 tile (never on the outer ring -> seams unaffected).
    kind: "grass" | "dirt" | "shade". Only stamps on opaque pixels of the tile's own surface."""
    out = idx.copy()
    T = idx.shape[0]
    base_ok = lambda v: v >= 0
    for y in range(1, T - 2):
        for x in range(1, T - 2):
            h = _hash(key, x, y, ord(season[0]))
            if season == "spring" and kind == "grass" and h < 0.012 and base_ok(idx[y, x]):
                out[y, x] = IDX[("pink", "white_warm", "yellow")[int(h * 1000) % 3]]
            elif season == "fall" and kind in ("grass", "dirt", "shade") and h < (0.02 if kind != "dirt" else 0.012):
                col = IDX[("rust", "orange", "gold", "crimson")[int(h * 10000) % 4]]
                for dx, dy in LITTER[int(h * 777) % 3]:
                    if base_ok(idx[y + dy, x + dx]):
                        out[y + dy, x + dx] = col
            elif season == "winter" and kind == "dirt" and h < 0.05:
                out[y, x] = IDX["snow"]
    return out
