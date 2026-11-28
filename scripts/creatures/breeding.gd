class_name Breeding
extends RefCounted
## The breeding system (GDD "Bonding and breeding", "Monster families",
## "Breeding modifiers", "Stat inheritance", "Parentage"). One set of rules for
## every monster; what differs per species lives in data:
## - BreedingConfig: the shared rules and defaults.
## - SpeciesData.breeding (BreedingProfile): per-species overrides (egg or
##   pregnancy, days, babies per breeding, gender odds, starting bond).
## - BreedingConfig.recipes / family_grid: which species a pair produces.
##
## Pure functions: nothing here touches PlayerState, so the Nursery, the Arena
## and villagers (GDD: they can offer breeding too) can all use it.
##
## Pedigree = the first parent picked. It decides the family and supplies the
## baby's base stats; the second parent adds a per-stat bonus.

## How the baby's species was decided.
enum Source { NONE, RECIPE, SAME_FAMILY, FAMILY_GRID, EMPTY_CELL }

const SOURCE_NAMES: PackedStringArray = ["None", "Recipe", "Same family", "Family grid", "Empty grid cell"]
const ROLE_PEDIGREE := "pedigree"
const ROLE_PARTNER := "partner"


# --- Profiles -------------------------------------------------------------------

## The species' profile, or an all-inherit profile (= config defaults).
static func get_profile(species: SpeciesData) -> BreedingProfile:
	if species and species.breeding:
		return species.breeding
	return BreedingProfile.new()


# --- Pairing rules ------------------------------------------------------------------

## Why `pedigree` and `partner` can't be bred ("" = they can). Rules only (no
## ownership, Nursery room or eggs in progress: PlayerState adds those).
static func get_pair_block(pedigree: Monster, partner: Monster, modifier: StringName = &"",
		cfg: BreedingConfig = null) -> String:
	var c := cfg if cfg else BreedingConfig.get_default()
	if pedigree == null or partner == null:
		return "Pick two monsters"
	if pedigree == partner or (pedigree.uid != "" and pedigree.uid == partner.uid):
		return "Pick two different monsters"
	var ps := pedigree.get_species()
	var qs := partner.get_species()
	if ps == null or qs == null:
		return "Unknown species"
	if not get_profile(ps).can_breed:
		return "%s can't breed" % ps.display_name
	if not get_profile(qs).can_breed:
		return "%s can't breed" % qs.display_name
	if c.require_opposite_gender and pedigree.gender == partner.gender:
		return "Needs a male and a female"
	if c.require_star:
		for m in [pedigree, partner]:
			if not m.has_star():
				return "%s needs a star (100%% bond)" % m.get_display_name()
	if c.forbid_parent_child and (pedigree.is_parent_of(partner) or partner.is_parent_of(pedigree)):
		return "A parent and its offspring can't breed"
	var r := resolve_species(pedigree, partner, modifier, c)
	if r.species_id == &"":
		return r.reason
	return ""


static func can_pair(pedigree: Monster, partner: Monster, modifier: StringName = &"",
		cfg: BreedingConfig = null) -> bool:
	return get_pair_block(pedigree, partner, modifier, cfg) == ""


# --- Which species --------------------------------------------------------------------

## GDD: a modifier monster passes on its base species, found from its stored
## parentage (the Pedigree parent's base). A wild-caught modifier monster has
## no parentage, so its species' base_species_id is used. A base species is
## its own base.
static func get_base_species_id(m: Monster) -> StringName:
	var sp := m.get_species()
	if sp == null or sp.modifier == &"":
		return m.species_id
	var rec := m.get_parent_record(ROLE_PEDIGREE)
	if not rec.is_empty():
		var base := StringName(String(rec.get("base", "")))
		if base != &"":
			return base
	if sp.base_species_id != &"":
		return sp.base_species_id
	return m.species_id


## The baby's species: {species_id, source (Source), recipe_id, reason}.
## Order: a matching recipe (most specific first) > same family (the Pedigree
## parent's base species) > the family grid cell > the empty-cell fallback.
## A modifier only does something through a recipe (GDD: "each combination
## works as a recipe").
static func resolve_species(pedigree: Monster, partner: Monster, modifier: StringName = &"",
		cfg: BreedingConfig = null) -> Dictionary:
	var c := cfg if cfg else BreedingConfig.get_default()
	var out := {"species_id": &"", "source": Source.NONE, "recipe_id": &"", "reason": ""}
	var ps := pedigree.get_species() if pedigree else null
	var qs := partner.get_species() if partner else null
	if ps == null or qs == null:
		out.reason = "Unknown species"
		return out
	var best: BreedingRecipe = null
	for r in c.recipes:
		if r and r.result_species != &"" and r.matches(ps, qs, modifier):
			if best == null or r.get_specificity() > best.get_specificity():
				best = r
	if best:
		out.species_id = best.result_species
		out.source = Source.RECIPE
		out.recipe_id = best.id
		return out
	if modifier != &"":
		out.reason = "Nothing happens with that modifier"
		return out
	if ps.family == qs.family:
		out.species_id = get_base_species_id(pedigree)
		out.source = Source.SAME_FAMILY
		return out
	var cell := c.family_grid.get_cell(ps.family, qs.family) if c.family_grid else &""
	if cell != &"":
		out.species_id = cell
		out.source = Source.FAMILY_GRID
		return out
	if c.empty_cell_uses_pedigree:
		out.species_id = get_base_species_id(pedigree)
		out.source = Source.EMPTY_CELL
		return out
	out.reason = "No monster for %s x %s yet" % [ps.get_family_name(), qs.get_family_name()]
	return out


# --- Babies ---------------------------------------------------------------------------

## One baby of `species`. GDD: random gender; the Pedigree parent supplies the
## base stats (kept inside the baby species' stat range); the second parent
## adds a bonus per stat from its letter in that stat (S +5 ... D +0), stored
## as bonus_stats (battle stats only, never inherited); parentage recorded;
## bred monsters start out bonded.
static func create_offspring(pedigree: Monster, partner: Monster, species: SpeciesData,
		rng: RandomNumberGenerator, cfg: BreedingConfig = null, mcfg: MonsterConfig = null) -> Monster:
	var c := cfg if cfg else BreedingConfig.get_default()
	var mc := mcfg if mcfg else Monster._config()
	var profile := get_profile(species)
	var baby := Monster.new()
	baby.uid = MonsterFactory.make_uid(rng)
	baby.species_id = species.id
	baby.gender = Monster.Gender.FEMALE if rng.randf() < profile.get_female_chance(mc.female_chance) \
		else Monster.Gender.MALE
	baby.favorite_food_id = species.favorite_food_id
	var bands: StatLetterBands = species.stat_bands if species.stat_bands \
		else load(Monster.DEFAULT_BANDS_PATH) as StatLetterBands
	for k in Monster.STAT_KEYS:
		baby.stats[k] = clampi(pedigree.get_stat(k), bands.stat_min, bands.get_stat_max())
		baby.bonus_stats[k] = c.get_stat_bonus(partner.get_stat_letter(k))
	baby.parents = [
		{"uid": pedigree.uid, "species": String(pedigree.species_id), "role": ROLE_PEDIGREE,
			"base": String(get_base_species_id(pedigree))},
		{"uid": partner.uid, "species": String(partner.species_id), "role": ROLE_PARTNER,
			"base": String(get_base_species_id(partner))},
	]
	baby.variant = species.get_variant_for_rank(baby.get_rank())
	baby.bond = clampf(profile.get_start_bond(c), 0.0, mc.bond_max)
	baby.origin_biome = -1
	return baby


## The parent that carries a pregnancy: the female (Pedigree first if both or
## neither are female, which only happens with the gender rule turned off).
static func get_carrier(pedigree: Monster, partner: Monster) -> Monster:
	if pedigree.gender == Monster.Gender.FEMALE:
		return pedigree
	if partner.gender == Monster.Gender.FEMALE:
		return partner
	return pedigree


## Breeds the pair: an Incubation (egg or pregnancy, per the baby species'
## profile) holding the rolled babies, or null if the pair is blocked.
## GDD: for now breeding always succeeds. Ruling 2026-11-27: it takes 2-4
## days, and species split between eggs and live birth.
static func breed(pedigree: Monster, partner: Monster, rng: RandomNumberGenerator,
		modifier: StringName = &"", day: int = 0, cfg: BreedingConfig = null) -> Incubation:
	var c := cfg if cfg else BreedingConfig.get_default()
	if get_pair_block(pedigree, partner, modifier, c) != "":
		return null
	var r := resolve_species(pedigree, partner, modifier, c)
	var species := SpeciesCatalog.get_default().get_species(r.species_id)
	if species == null:
		push_warning("Breeding: result species '%s' is not in the catalog" % r.species_id)
		return null
	var profile := get_profile(species)
	var inc := Incubation.new()
	inc.uid = "i%08x%08x" % [rng.randi(), rng.randi()]
	inc.kind = profile.get_reproduction(c, species.family)
	inc.species_id = species.id
	inc.days_total = profile.get_incubation_days(c, species.family)
	inc.days_left = inc.days_total
	inc.pedigree_uid = pedigree.uid
	inc.partner_uid = partner.uid
	inc.modifier = modifier
	inc.source = SOURCE_NAMES[r.source]
	inc.started_day = day
	if inc.kind == Incubation.PREGNANCY:
		inc.carrier_uid = get_carrier(pedigree, partner).uid
	for i in profile.get_offspring_count(c):
		inc.babies.append(create_offspring(pedigree, partner, species, rng, c))
	return inc
