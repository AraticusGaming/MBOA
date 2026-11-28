class_name BiomeLayout
extends Resource
## A hand-authored map for one biome room (BiomeMap paints it). One character
## per 16px cell:
##   g  grass             .  bare ground (packed earth)
##   s  grass with shade (dark forest floor under the canopy)
## Trees are placed by hand (their base pixel); small props are scattered on
## grass by a seeded RNG, away from `keep_clear` areas.

@export var rows: PackedStringArray = []
## Tree bases (room px, bottom-center of the trunk) and kinds
## ({"kind": "tree_round" | "tree_pine", "pos": Vector2}).
@export var trees: Array[Dictionary] = []
## Tree sheet family for `trees` ("" = the biome's own `{art}_trees_{season}.png`).
## "woodland" = the oak / maple / birch / pine set (assets/sprites/woodland_trees_{season}.png,
## woodland_sprites.json; kinds tree_oak, tree_maple, tree_birch, tree_pine).
@export var tree_art: String = ""
## Prop kinds to scatter (forest_sprites.json keys) and how many of each.
@export var scatter: Dictionary = {}
## Areas props never land in (spawn, exit, paths the player needs).
@export var keep_clear: Array[Rect2] = []
@export var scatter_seed: int = 7
## Minimum px between scattered props and anything else placed.
@export var prop_spacing: float = 22.0


func get_size() -> Vector2i:
	var w := 0
	for r in rows:
		w = maxi(w, r.length())
	return Vector2i(w, rows.size())


## Cell character ('g' outside the map: the room edge counts as grass, so
## grass runs off-screen instead of ending in a rim).
func get_char(cell: Vector2i) -> String:
	if cell.y < 0 or cell.y >= rows.size():
		return "g"
	var r: String = rows[cell.y]
	if cell.x < 0 or cell.x >= r.length():
		return "g"
	return r[cell.x]


func is_grass(cell: Vector2i) -> bool:
	var c := get_char(cell)
	return c == "g" or c == "s"


func is_shade(cell: Vector2i) -> bool:
	return get_char(cell) == "s"
