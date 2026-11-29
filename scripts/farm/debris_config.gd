class_name DebrisConfig
extends Resource
## Numbers for the farm's debris (docs/FARM_REBUILD.md "Debris"): starting
## densities, where it may go, and daily regrowth. All values are starting
## values to tune (placeholders, not GDD).

## Share of eligible dirt cells that start with each obstacle id.
@export var densities: Dictionary = {
	&"weed": 0.18, &"tall_grass": 0.06, &"bush": 0.04, &"shrub": 0.03,
	&"small_rock": 0.03, &"large_rock": 0.005, &"stump": 0.01, &"log": 0.005,
}
## Share of eligible dirt cells that start with a grown, choppable tree
## (Tim: trees spread out over the field; the plan's 1.5% looked bare).
@export_range(0.0, 0.2, 0.001) var tree_density: float = 0.03
## Tree species ids (TreeData) picked at random for field trees.
@export var tree_species: Array[StringName] = [&"oak", &"pine", &"birch", &"maple"]
## Field trees keep this many cells (Chebyshev) away from other field trees.
@export_range(0, 6) var tree_spacing: int = 2
## Clear ring (tiles) around buildings, the pasture, exits and the portal.
## Stardew-style: 1, so debris grows right up to the house.
@export_range(0, 6) var building_ring: int = 1
## Keep the plan's home clearing / starter patch free of debris. Off (Tim):
## like Stardew Valley, trees, bushes and grass grow near the house too.
@export var clear_home_clearing: bool = false
@export var clear_starter_patch: bool = false
## Density multiplier at the forest edge vs. deep in the field (lerped by
## distance to the forest, over `edge_falloff` tiles).
@export var edge_multiplier: float = 1.3
@export var field_multiplier: float = 0.8
@export var edge_falloff: float = 12.0
## With clear_home_clearing on: within this many tiles of it, density fades.
@export var home_fade: float = 8.0

@export_group("Regrowth")
## Each morning, about this many weeds / tufts appear on empty eligible dirt.
@export_range(0, 50) var regrow_per_day: int = 6
## Chance per regrown object that it is a small rock instead.
@export_range(0.0, 1.0, 0.01) var regrow_rock_chance: float = 0.05
## No regrowth in these seasons (GameClock.Season; 3 = winter).
@export var no_regrow_seasons: PackedInt32Array = PackedInt32Array([3])
## Regrowth stops once this share of eligible cells already has debris.
@export_range(0.0, 1.0, 0.01) var regrow_cap: float = 0.4
