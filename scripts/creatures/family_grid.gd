class_name FamilyGrid
extends Resource
## GDD "Family crossing grid": 7 x 7 cells. Row = the Pedigree parent's family,
## column = the second (modifier) parent's family. Each off-diagonal cell is a
## base monster that blends its two families. The cells are EMPTY until the
## user fills them in (GDD); an empty cell falls back to
## BreedingConfig.empty_cell_uses_pedigree.
##
## The diagonal (same family) is not stored: DECISIONS.md, two monsters of the
## same family give the Pedigree parent's species (Breeding handles it).

## "pedigree_family,partner_family" (SpeciesData.Family ints) -> species id.
## Example: {"6,1": &"critter_reptile_cell_species"}.
@export var cells: Dictionary = {}


static func key(pedigree_family: int, partner_family: int) -> String:
	return "%d,%d" % [pedigree_family, partner_family]


## Species id in the cell (&"" = empty or diagonal).
func get_cell(pedigree_family: int, partner_family: int) -> StringName:
	if pedigree_family == partner_family:
		return &""
	return StringName(cells.get(key(pedigree_family, partner_family), &""))


func set_cell(pedigree_family: int, partner_family: int, species_id: StringName) -> void:
	if pedigree_family == partner_family:
		return
	if species_id == &"":
		cells.erase(key(pedigree_family, partner_family))
	else:
		cells[key(pedigree_family, partner_family)] = species_id


## Off-diagonal cells filled so far (of 42).
func filled_count() -> int:
	var n := 0
	for k in cells:
		if StringName(cells[k]) != &"":
			n += 1
	return n
