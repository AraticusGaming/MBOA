extends MboaTestBase
## Slice 4 (GDD "Bonding and breeding", "Monster families", "Breeding
## modifiers", "Stat inheritance", "Parentage"): one breeding system for every
## species, shifted per species by BreedingProfile. Covers the pairing rules,
## species resolution (recipes > same family > grid > empty cell), stat
## inheritance and bonus, parentage and base species, egg vs pregnancy,
## Nursery room, day ticks, hatching into the barn/pasture, and saves.

const PlayerStateScript := preload("res://scripts/core/player_state.gd")

var _cleanup: Array = []
var _rng := RandomNumberGenerator.new()


func _run_tests() -> void:
	_rng.seed = 404
	_test_data()
	_test_pair_rules()
	_test_species_resolution()
	_test_modifier_base_species()
	_test_stat_inheritance()
	_test_profiles()
	_test_nursery_flow()
	_test_pregnancy_flow()
	_test_room_for_babies()
	_test_save_round_trip()
	for n in _cleanup:
		if is_instance_valid(n):
			n.free()


# --- helpers -----------------------------------------------------------------------

func _cfg() -> BreedingConfig:
	return BreedingConfig.get_default().duplicate()


func _mon(species: StringName, gender: int, rank: String = "C", bond: float = 100.0) -> Monster:
	var m := MonsterFactory.create(SpeciesCatalog.get_default().get_species(species), rank, _rng)
	m.gender = gender
	m.bond = bond
	return m


func _pair(a: StringName = &"cinderkin", b: StringName = &"cinderkin") -> Array:
	return [_mon(a, Monster.Gender.FEMALE), _mon(b, Monster.Gender.MALE)]


func _state() -> Node:
	var ps: Node = PlayerStateScript.new()
	root.add_child(ps)
	_cleanup.append(ps)
	ps.care_config = ps.care_config.duplicate()
	ps.care_config.angie_gift_enabled = false
	ps.breeding_config = _cfg()
	ps.breeding_rng.seed = 99
	return ps


func _own(ps: Node, ms: Array, home: StringName = &"barn") -> void:
	for m in ms:
		m.home = home
		ps.monsters.append(m)


func _species(id: StringName) -> SpeciesData:
	return SpeciesCatalog.get_default().get_species(id)


# --- tests ---------------------------------------------------------------------------

func _test_data() -> void:
	var c := BreedingConfig.get_default()
	check_eq(c.get_stat_bonus("S"), 5, "GDD: S gives +5")
	check_eq(c.get_stat_bonus("A"), 4, "GDD: A gives +4")
	check_eq(c.get_stat_bonus("B"), 2, "GDD: B gives +2")
	check_eq(c.get_stat_bonus("C"), 1, "GDD: C gives +1")
	check_eq(c.get_stat_bonus("D"), 0, "GDD: D gives +0")
	check(c.require_opposite_gender and c.require_star and c.forbid_parent_child, "GDD pairing rules on")
	check(c.family_grid != null and c.family_grid.filled_count() == 0, "GDD: the family grid starts empty")
	check_eq(_species(&"cinderkin").base_species_id, &"chipmunk", "Cinderkin passes on a Chipmunk (GDD: chipmunk + Fire)")
	check_eq(_species(&"rockback").base_species_id, &"frog", "Rockback passes on a Frog (GDD: frog + Earth)")
	var grid := FamilyGrid.new()
	grid.set_cell(SpeciesData.Family.CRITTER, SpeciesData.Family.REPTILE, &"x")
	check_eq(grid.get_cell(SpeciesData.Family.CRITTER, SpeciesData.Family.REPTILE), &"x", "grid cell set/get")
	check_eq(grid.get_cell(SpeciesData.Family.REPTILE, SpeciesData.Family.CRITTER), &"", "grid is ordered (Pedigree row)")
	grid.set_cell(SpeciesData.Family.BIRD, SpeciesData.Family.BIRD, &"y")
	check_eq(grid.filled_count(), 1, "diagonal cells are never stored")


func _test_pair_rules() -> void:
	var c := _cfg()
	var p := _pair()
	check_eq(Breeding.get_pair_block(p[0], p[1], &"", c), "", "a starred male and female can breed")
	check(Breeding.get_pair_block(p[0], p[0], &"", c) != "", "a monster can't breed with itself")
	var same := [_mon(&"cinderkin", Monster.Gender.FEMALE), _mon(&"cinderkin", Monster.Gender.FEMALE)]
	check_eq(Breeding.get_pair_block(same[0], same[1], &"", c), "Needs a male and a female", "GDD: opposite genders")
	var low := _mon(&"cinderkin", Monster.Gender.MALE, "C", 99.0)
	check(Breeding.get_pair_block(p[0], low, &"", c).contains("star"), "GDD: both need a star")
	c.require_star = false
	check_eq(Breeding.get_pair_block(p[0], low, &"", c), "", "the star rule is data (off = allowed)")
	c.require_star = true
	# Parentage: parent x child blocked, siblings allowed.
	var kid := Breeding.create_offspring(p[0], p[1], _species(&"chipmunk"), _rng, c)
	kid.gender = Monster.Gender.MALE
	kid.bond = 100.0
	check(p[0].is_parent_of(kid) and p[1].is_parent_of(kid), "parentage records both parents")
	check_eq(Breeding.get_pair_block(p[0], kid, &"", c), "A parent and its offspring can't breed", "GDD: no parent x child")
	check_eq(Breeding.get_pair_block(kid, p[0], &"", c), "A parent and its offspring can't breed", "...either order")
	var sis := Breeding.create_offspring(p[0], p[1], _species(&"chipmunk"), _rng, c)
	sis.gender = Monster.Gender.FEMALE
	sis.bond = 100.0
	check(kid.is_sibling_of(sis), "siblings share parents")
	check_eq(Breeding.get_pair_block(sis, kid, &"", c), "", "GDD: siblings can breed")
	# A species can opt out.
	var c2 := _cfg()
	var sp: SpeciesData = _species(&"robin").duplicate()
	sp.breeding = BreedingProfile.new()
	sp.breeding.can_breed = false
	var r := _mon(&"robin", Monster.Gender.FEMALE)
	r._species = sp
	check(Breeding.get_pair_block(r, _mon(&"crow", Monster.Gender.MALE), &"", c2).contains("can't breed"),
		"BreedingProfile.can_breed = false blocks that species")


func _test_species_resolution() -> void:
	var c := _cfg()
	# Same family: the Pedigree parent's species.
	var robin := _mon(&"robin", Monster.Gender.FEMALE)
	var crow := _mon(&"crow", Monster.Gender.MALE)
	var r := Breeding.resolve_species(robin, crow, &"", c)
	check(r.species_id == &"robin" and r.source == Breeding.Source.SAME_FAMILY, "GDD: Robin Pedigree x bird = Robin")
	r = Breeding.resolve_species(crow, robin, &"", c)
	check_eq(r.species_id, &"crow", "Pedigree order decides (Crow first = Crow)")
	# Different families, empty grid: fallback to the Pedigree's species.
	var spider := _mon(&"jumping_spider", Monster.Gender.FEMALE)
	var mantis := _mon(&"praying_mantis", Monster.Gender.MALE)
	r = Breeding.resolve_species(spider, mantis, &"", c)
	check(r.species_id == &"jumping_spider" and r.source == Breeding.Source.EMPTY_CELL,
		"empty grid cell -> Pedigree species (placeholder)")
	c.empty_cell_uses_pedigree = false
	r = Breeding.resolve_species(spider, mantis, &"", c)
	check(r.species_id == &"" and r.reason.contains("Arachnid"), "fallback off: empty cell can't breed")
	check(Breeding.get_pair_block(spider, mantis, &"", c) != "", "...and the pair is blocked")
	# Filled grid cell.
	c.empty_cell_uses_pedigree = true
	c.family_grid = FamilyGrid.new()
	c.family_grid.set_cell(SpeciesData.Family.ARACHNID, SpeciesData.Family.INSECT, &"praying_mantis")
	r = Breeding.resolve_species(spider, mantis, &"", c)
	check(r.species_id == &"praying_mantis" and r.source == Breeding.Source.FAMILY_GRID, "GDD: different families use the grid cell")
	# Modifier recipe: any Critter Pedigree + fire = Cinderkin.
	var chip := _mon(&"chipmunk", Monster.Gender.FEMALE)
	var chip2 := _mon(&"chipmunk", Monster.Gender.MALE)
	r = Breeding.resolve_species(chip, chip2, &"fire", c)
	check(r.species_id == &"cinderkin" and r.source == Breeding.Source.RECIPE, "GDD: Critter + Fire = Cinderkin")
	r = Breeding.resolve_species(chip, chip2, &"ice", c)
	check(r.species_id == &"" and r.reason != "", "a modifier with no recipe does nothing (blocked)")
	# A specific recipe beats the general one.
	var special := BreedingRecipe.new()
	special.id = &"test_special"
	special.result_species = &"rockback"
	special.pedigree_species = &"chipmunk"
	special.partner_species = &"chipmunk"
	special.modifier = &"fire"
	c.recipes = c.recipes.duplicate()
	c.recipes.append(special)
	r = Breeding.resolve_species(chip, chip2, &"fire", c)
	check_eq(r.recipe_id, &"test_special", "most specific recipe wins")
	var same_fam := BreedingRecipe.new()
	same_fam.partner_family = BreedingRecipe.SAME_FAMILY
	same_fam.pedigree_family = SpeciesData.Family.BIRD
	same_fam.result_species = &"crow"
	check(same_fam.matches(_species(&"robin"), _species(&"blue_jay"), &""), "SAME_FAMILY recipe matches two birds")
	check(not same_fam.matches(_species(&"robin"), _species(&"chipmunk"), &""), "...not a bird and a critter")


func _test_modifier_base_species() -> void:
	var c := _cfg()
	# Wild Cinderkin x Cinderkin: GDD, a modifier doesn't pass on -> Chipmunk.
	var p := _pair()
	var r := Breeding.resolve_species(p[0], p[1], &"", c)
	check_eq(r.species_id, &"chipmunk", "GDD: modifier monsters pass on the base species (wild: species fallback)")
	# Bred Cinderkin: the base comes from its parentage.
	var chip := _mon(&"chipmunk", Monster.Gender.FEMALE)
	var chip2 := _mon(&"chipmunk", Monster.Gender.MALE)
	var kin := Breeding.create_offspring(chip, chip2, _species(&"cinderkin"), _rng, c)
	check_eq(String(kin.get_parent_record("pedigree").get("base", "")), "chipmunk", "parentage stores the Pedigree's base")
	kin.gender = Monster.Gender.FEMALE
	kin.bond = 100.0
	kin.parents[0]["base"] = "frog"  # prove it reads parentage, not the species fallback
	check_eq(Breeding.get_base_species_id(kin), &"frog", "base species read from parentage first")
	# GDD example: Cinderkin (Critter) x Reptile follows the grid using Critter.
	c.family_grid = FamilyGrid.new()
	c.family_grid.set_cell(SpeciesData.Family.CRITTER, SpeciesData.Family.AQUATIC, &"robin")
	r = Breeding.resolve_species(p[0], _mon(&"frog", Monster.Gender.MALE), &"", c)
	check_eq(r.species_id, &"robin", "modifier monster x other family uses its family's grid cell")


func _test_stat_inheritance() -> void:
	var c := _cfg()
	var ped := _mon(&"robin", Monster.Gender.FEMALE)
	var par := _mon(&"crow", Monster.Gender.MALE)
	ped.stats = {"hp": 19, "str": 3, "def": 12, "int": 7, "spd": 16}
	par.stats = {"hp": 2, "str": 18, "def": 15, "int": 11, "spd": 6}  # D S A B C
	var baby := Breeding.create_offspring(ped, par, _species(&"robin"), _rng, c)
	check_eq(baby.stats, ped.stats, "GDD: the Pedigree parent supplies the base stats")
	check_eq([baby.get_bonus("hp"), baby.get_bonus("str"), baby.get_bonus("def"), baby.get_bonus("int"),
		baby.get_bonus("spd")], [0, 5, 4, 2, 1], "GDD: bonus per second-parent stat letter (D S A B C)")
	check_eq(baby.get_battle_stat("str"), 8, "battle stat = base + bonus")
	check_eq(baby.get_stat_letter("str"), "D", "GDD: the bonus doesn't change the base stat's letter")
	# GDD example: base speed 19 (S) + partner S speed = battle speed 24.
	ped.stats.spd = 19
	par.stats.spd = 18
	baby = Breeding.create_offspring(ped, par, _species(&"robin"), _rng, c)
	check_eq(baby.get_battle_stat("spd"), 24, "GDD example: speed 19 + S partner = battle 24")
	# The bonus is not inherited.
	baby.gender = Monster.Gender.FEMALE
	var grand := Breeding.create_offspring(baby, _mon(&"crow", Monster.Gender.MALE, "D"), _species(&"robin"), _rng, c)
	check_eq(grand.get_stat("spd"), 19, "GDD: offspring pass on the base stat, never the bonus")
	check(baby.bond >= Monster._config().barn_bond, "GDD: bred monsters start out bonded (barn-ready)")
	check_eq(baby.origin_biome, -1, "bred monsters have no origin biome")
	check(not baby.is_wild_caught(), "bred monsters aren't wild-caught")


func _test_profiles() -> void:
	var c := _cfg()
	var d := BreedingProfile.new()
	check_eq(d.get_reproduction(c), BreedingProfile.Reproduction.EGG, "no family: config default (egg)")
	check_eq(d.get_reproduction(c, SpeciesData.Family.BIRD), BreedingProfile.Reproduction.EGG, "family default: birds lay eggs")
	check_eq(d.get_reproduction(c, SpeciesData.Family.CRITTER), BreedingProfile.Reproduction.PREGNANCY, "family default: critters give birth")
	check_eq(d.get_reproduction(c, SpeciesData.Family.BEAST), BreedingProfile.Reproduction.PREGNANCY, "family default: beasts give birth")
	check_eq(d.get_incubation_days(c), c.default_incubation_days, "default incubation days")
	check(c.min_days == 2 and c.max_days == 4, "ruling: breeding takes 2-4 days")
	for sp in SpeciesCatalog.get_default().species:
		var days := Breeding.get_profile(sp).get_incubation_days(c, sp.family)
		check(days >= 2 and days <= 4, "%s: %d days is within 2-4" % [sp.id, days])
	var egg_bird := BreedingProfile.new()
	egg_bird.reproduction = BreedingProfile.Reproduction.PREGNANCY
	check_eq(egg_bird.get_reproduction(c, SpeciesData.Family.BIRD), BreedingProfile.Reproduction.PREGNANCY, "a species setting beats its family")
	check_eq(d.get_offspring_count(c), 1, "default one baby")
	var preg := BreedingProfile.new()
	preg.reproduction = BreedingProfile.Reproduction.PREGNANCY
	check_eq(preg.get_incubation_days(c), c.default_gestation_days, "pregnancy uses the gestation default")
	preg.incubation_days = 2
	preg.offspring_count = 3
	check(preg.get_incubation_days(c) == 2 and preg.get_offspring_count(c) == 3, "profile overrides days and litter")
	preg.incubation_days = 7
	check_eq(preg.get_incubation_days(c), 4, "days above the ruled range clamp to 4")
	preg.incubation_days = 0
	check_eq(preg.get_incubation_days(c), 2, "...and below it to 2 (never instant)")
	preg.incubation_days = 4
	# Profile drives breed(): a species that gets pregnant, with twins.
	var sp: SpeciesData = _species(&"chipmunk").duplicate()
	sp.breeding = preg
	var cat := SpeciesCatalog.get_default()
	var i := cat.species.find(_species(&"chipmunk"))
	var original: SpeciesData = cat.species[i]
	cat.species[i] = sp
	var p := _pair()
	var inc := Breeding.breed(p[0], p[1], _rng, &"", 4, c)
	check(inc != null and inc.kind == Incubation.PREGNANCY, "species profile makes it a pregnancy")
	check_eq(Breeding.breed(_mon(&"robin", Monster.Gender.FEMALE), _mon(&"crow", Monster.Gender.MALE), _rng, &"", 0, c).kind,
		Incubation.EGG, "a bird pair lays an egg (family default)")
	check(inc.days_total == 4 and inc.babies.size() == 3, "...with its own days and litter size")
	check_eq(inc.carrier_uid, p[0].uid, "the female carries the pregnancy")
	check_eq(inc.started_day, 4, "start day recorded")
	cat.species[i] = original


func _test_nursery_flow() -> void:
	var ps := _state()
	var p := _pair(&"robin", &"crow")
	_own(ps, p)
	check_eq(ps.get_breeding_candidates().size(), 2, "starred monsters are candidates")
	var stranger := _mon(&"crow", Monster.Gender.MALE)
	check_eq(ps.get_breed_block(p[0], stranger), "Not your monster", "Nursery: only your own monsters")
	var prev: Dictionary = ps.preview_breeding(p[0], p[1])
	check(prev.species_id == &"robin" and prev.kind == Incubation.EGG and prev.days == 3, "preview: Robin egg, 3 days")
	var res: Dictionary = ps.breed(p[0], p[1])
	check(res.ok and ps.incubations.size() == 1, "breeding puts an egg in the Nursery")
	var inc: Incubation = res.incubation
	check(inc.is_egg() and inc.carrier_uid == "", "eggs have no carrier")
	check(not ps.is_pregnant(p[0]), "laying an egg leaves the mother free")
	var p2 := _pair(&"blue_jay", &"crow")
	_own(ps, p2)
	check(ps.breed(p2[0], p2[1]).ok, "second slot")
	var p3 := _pair(&"robin", &"blue_jay")
	_own(ps, p3)
	check_eq(ps.get_breed_block(p3[0], p3[1]), "The Nursery is full", "Nursery slots (placeholder 2)")
	var before: int = ps.monsters.size()
	for d in 2:
		ps.tick_nursery()
	check_eq(ps.monsters.size(), before, "nothing hatches before day 3")
	check_eq(inc.days_left, 1, "days count down")
	var born: Array = []
	ps.offspring_born.connect(func(b, _i): born.append_array(b))
	var report: Dictionary = ps.tick_nursery()
	check_eq(report.born.size(), 2, "both eggs hatch on day 3")
	check_eq(born.size(), 2, "offspring_born signal")
	check(ps.incubations.is_empty(), "the Nursery empties")
	var baby: Monster = report.born[0]
	check(ps.monsters.has(baby) and baby.home == &"barn", "a bonded baby moves into the barn")
	check_eq(baby.species_id, &"robin", "hatched the previewed species")


func _test_pregnancy_flow() -> void:
	var ps := _state()
	var p := _pair(&"chipmunk", &"chipmunk")
	_own(ps, p)
	var res: Dictionary = ps.breed(p[0], p[1])
	check(res.ok and ps.is_pregnant(p[0]) and not ps.is_pregnant(p[1]), "a Critter pair means a pregnancy (family default)")
	var other := _mon(&"chipmunk", Monster.Gender.MALE)
	_own(ps, [other])
	check(ps.get_breed_block(p[0], other).contains("pregnant"), "a pregnant monster can't breed again")
	check(not ps.get_breeding_candidates().has(p[0]), "...and isn't offered as a candidate")
	for d in 3:
		ps.tick_nursery()
	check(not ps.is_pregnant(p[0]) and ps.incubations.is_empty(), "she gives birth after the gestation days")


func _test_room_for_babies() -> void:
	var ps := _state()
	# Fill the barn and pasture.
	for i in ps.get_capacity(&"barn"):
		_own(ps, [_mon(&"crow", Monster.Gender.MALE, "D", 30.0)], &"barn")
	for i in ps.get_capacity(&"pasture"):
		_own(ps, [_mon(&"crow", Monster.Gender.MALE, "D", 10.0)], &"pasture")
	var p := _pair(&"robin", &"crow")
	_own(ps, p, &"pasture")  # over capacity on purpose: they're already owned
	ps.breed(p[0], p[1])
	for d in 3:
		ps.tick_nursery()
	check_eq(ps.incubations.size(), 1, "no room anywhere: the baby waits in the Nursery")
	ps.monsters.erase(ps.get_residents(&"barn")[0])
	var report: Dictionary = ps.tick_nursery()
	check(report.born.size() == 1 and ps.incubations.is_empty(), "...and is born once a stall frees up")


func _test_save_round_trip() -> void:
	var ps := _state()
	var p := _pair(&"robin", &"crow")
	_own(ps, p)
	ps.breed(p[0], p[1])
	ps.tick_nursery()
	var data: Dictionary = JSON.parse_string(JSON.stringify(ps.to_dict()))
	var ps2 := _state()
	ps2.from_dict(data)
	check_eq(ps2.incubations.size(), 1, "eggs survive save/load")
	var a: Incubation = ps.incubations[0]
	var b: Incubation = ps2.incubations[0]
	check(a.days_left == b.days_left and a.species_id == b.species_id and a.pedigree_uid == b.pedigree_uid,
		"incubation fields round-trip")
	check_eq(b.babies[0].stats, a.babies[0].stats, "unborn baby stats round-trip")
	check_eq(b.babies[0].bonus_stats, a.babies[0].bonus_stats, "unborn baby bonus round-trip")
	check_eq(b.babies[0].parents[0].get("role"), "pedigree", "parentage roles round-trip")
	for d in 2:
		ps2.tick_nursery()
	var baby: Monster = ps2.monsters.filter(func(m): return not m.is_wild_caught())[0]
	var again := Monster.from_dict(JSON.parse_string(JSON.stringify(baby.to_dict())))
	check_eq(again.get_battle_stat("spd"), baby.get_battle_stat("spd"), "battle stats survive a save")
	check(again.is_parent_of(baby) == false and p[0].is_parent_of(again), "parentage survives a save")
