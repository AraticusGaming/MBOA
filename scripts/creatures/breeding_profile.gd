class_name BreedingProfile
extends Resource
## Per-species breeding overrides (SpeciesData.breeding). Breeding is one
## shared system for every monster (BreedingConfig holds the defaults); a
## profile only changes what is different for that species. Any field left at
## its "inherit" value (-1 / INHERIT) uses the BreedingConfig default.
##
## GDD: "depending on the creature it produces an Egg or the monster becomes
## pregnant", and "which creatures lay eggs versus become pregnant" plus all
## timings are OPEN. So every value set in a species file is a PLACEHOLDER
## until the user rules (docs/PLACEHOLDERS.md "Slice 4").
##
## `cfg` parameters are a BreedingConfig, typed as Resource on purpose: naming
## BreedingConfig here makes a script cycle (SpeciesData -> BreedingProfile ->
## BreedingConfig -> BreedingRecipe -> SpeciesData) that Godot reports as
## "resources still in use at exit".

enum Reproduction { INHERIT = -1, EGG = 0, PREGNANCY = 1 }

## Egg or pregnancy (INHERIT = the family's default in BreedingConfig).
@export var reproduction: Reproduction = Reproduction.INHERIT
## Days until the egg hatches or the baby is born (-1 = config default).
## Ruling: 2-4 days; values outside are clamped to BreedingConfig min/max_days.
@export_range(-1, 120) var incubation_days: int = -1
## Babies per breeding (-1 = config default; GDD talks about "the infant").
@export_range(-1, 8) var offspring_count: int = -1
## Chance a baby is female (-1 = MonsterConfig.female_chance; GDD: random).
@export_range(-1.0, 1.0, 0.01) var female_chance: float = -1.0
## Starting bond of a baby (-1 = config default; GDD: bred monsters start
## out bonded).
@export_range(-1.0, 100.0, 0.5) var offspring_start_bond: float = -1.0
## False = this species can't breed at all (e.g. a future one-off monster).
@export var can_breed: bool = true


## `family` = the species' SpeciesData.Family (-1 = unknown: config default).
func get_reproduction(cfg: Resource, family: int = -1) -> int:
	if reproduction != Reproduction.INHERIT:
		return int(reproduction)
	return int(cfg.get_family_reproduction(family))


func get_incubation_days(cfg: Resource, family: int = -1) -> int:
	var days: int = incubation_days
	if days < 0:
		days = cfg.default_gestation_days if get_reproduction(cfg, family) == Reproduction.PREGNANCY \
			else cfg.default_incubation_days
	return cfg.clamp_days(days)


func get_offspring_count(cfg: Resource) -> int:
	return maxi(offspring_count if offspring_count >= 0 else cfg.default_offspring_count, 1)


func get_female_chance(fallback: float) -> float:
	return female_chance if female_chance >= 0.0 else fallback


func get_start_bond(cfg: Resource) -> float:
	return offspring_start_bond if offspring_start_bond >= 0.0 else cfg.offspring_start_bond
