class_name BreedingConfig
extends Resource
## The shared breeding rules (resources/monsters/breeding_config.tres). Every
## species breeds through the same system (Breeding); a species can shift the
## defaults with its own BreedingProfile (SpeciesData.breeding).
## GDD values are marked GDD; everything else is a PLACEHOLDER
## (docs/PLACEHOLDERS.md "Slice 4").

const DEFAULT_PATH := "res://resources/monsters/breeding_config.tres"

# --- Who can breed -------------------------------------------------------------
## GDD: the two monsters must be opposite genders.
@export var require_opposite_gender: bool = true
## GDD: both need a star (100% bond).
@export var require_star: bool = true
## GDD: a parent and its offspring can't be bred together (siblings can).
@export var forbid_parent_child: bool = true

# --- Stat inheritance (GDD "Stat inheritance") -----------------------------------
## GDD: bonus from the second parent's letter in each stat. Added on top of the
## baby's base stat (battle stat only), never inherited.
@export var stat_bonus_by_letter: Dictionary = {"S": 5, "A": 4, "B": 2, "C": 1, "D": 0}

# --- Defaults a BreedingProfile can override --------------------------------------
## PLACEHOLDER (slice: all breeding gives eggs; GDD: egg or pregnancy per
## species is OPEN). BreedingProfile.Reproduction value.
@export_enum("Egg:0", "Pregnancy:1") var default_reproduction: int = 0
## PLACEHOLDER (slice: fixed hatch time; GDD timings OPEN).
@export_range(0, 120) var default_incubation_days: int = 3
## PLACEHOLDER (GDD: pregnancy length OPEN).
@export_range(0, 120) var default_gestation_days: int = 3
## PLACEHOLDER: babies per breeding.
@export_range(1, 8) var default_offspring_count: int = 1
## PLACEHOLDER: GDD says bred monsters start out bonded; 25% = barn-ready.
@export_range(0.0, 100.0, 0.5) var offspring_start_bond: float = 25.0

# --- Nursery --------------------------------------------------------------------
## PLACEHOLDER: eggs / pregnancies the Nursery holds at once.
@export_range(1, 20) var nursery_slots: int = 2
## Breeding modifier id -> item id the player spends to add it (e.g.
## {&"fire": &"fire_essence"}). GDD: modifiers come from farming; the list is
## OPEN, so this is empty and modifiers can only be passed in code/tests.
@export var modifier_items: Dictionary = {}

# --- Species results -----------------------------------------------------------------
## GDD "Family crossing grid" (cells empty until the user fills them).
@export var family_grid: FamilyGrid
## GDD "Recipes" and "Breeding modifiers" (special pairings and
## family + modifier results).
@export var recipes: Array[BreedingRecipe] = []
## PLACEHOLDER: what an empty grid cell gives. True = the Pedigree parent's
## base species (as if both were the same family). False = no breeding.
@export var empty_cell_uses_pedigree: bool = true


static func get_default() -> BreedingConfig:
	var c := load(DEFAULT_PATH) as BreedingConfig
	return c if c else BreedingConfig.new()


## GDD: S +5, A +4, B +2, C +1, D +0.
func get_stat_bonus(letter: String) -> int:
	return int(stat_bonus_by_letter.get(letter, stat_bonus_by_letter.get(StringName(letter), 0)))


## Item id that supplies `modifier` (&"" = none set up yet).
func get_modifier_item(modifier: StringName) -> StringName:
	return StringName(modifier_items.get(modifier, modifier_items.get(String(modifier), &"")))
