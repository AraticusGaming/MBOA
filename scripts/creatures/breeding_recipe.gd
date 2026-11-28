class_name BreedingRecipe
extends Resource
## One breeding result rule (GDD "Recipes", "Breeding modifiers"). Recipes
## override the default family rules. Each condition left at "any" (&"" / -1)
## matches everything, so one resource type covers:
## - Modifier results: pedigree_family + modifier ("two birds plus fire give a
##   flaming bird"; GDD: Critter + Fire = Cinderkin).
## - Special pairings: pedigree_species + partner_species (+ optional modifier).
## When several recipes match, the most specific one wins (species beat
## families, a matching modifier adds to it); ties go to list order.

const ANY_FAMILY := -1
## partner_family value meaning "same family as the Pedigree parent".
const SAME_FAMILY := -2

@export var id: StringName = &""
## Species produced.
@export var result_species: StringName = &""
@export var pedigree_species: StringName = &""
@export_range(-1, 6) var pedigree_family: int = ANY_FAMILY
@export var partner_species: StringName = &""
@export_range(-2, 6) var partner_family: int = ANY_FAMILY
## Breeding modifier required (&"" = the recipe only applies with none).
@export var modifier: StringName = &""
## GDD: recipes are found, read at the Tavern or given by villagers. Not
## enforced yet (no recipe knowledge system); kept for later.
@export var starts_known: bool = true


## True if this recipe applies to the pair (Pedigree first) and modifier.
## `pedigree` / `partner` are SpeciesData (untyped: see BreedingProfile).
func matches(pedigree: Resource, partner: Resource, with_modifier: StringName) -> bool:
	if pedigree == null or partner == null or with_modifier != modifier:
		return false
	if pedigree_species != &"" and pedigree.id != pedigree_species:
		return false
	if pedigree_family != ANY_FAMILY and pedigree.family != pedigree_family:
		return false
	if partner_species != &"" and partner.id != partner_species:
		return false
	if partner_family == SAME_FAMILY and partner.family != pedigree.family:
		return false
	if partner_family >= 0 and partner.family != partner_family:
		return false
	return true


## Higher = more specific (used to pick between matches).
func get_specificity() -> int:
	var s := 0
	s += 4 if pedigree_species != &"" else (2 if pedigree_family != ANY_FAMILY else 0)
	s += 4 if partner_species != &"" else (2 if partner_family != ANY_FAMILY else 0)
	s += 1 if modifier != &"" else 0
	return s
