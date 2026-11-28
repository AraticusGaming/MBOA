extends MboaTestBase
## Slice 4 in the game: the Nursery building on the farm opens the NurseryUI;
## the window lists starred monsters, picks the Pedigree and second parent,
## previews the result, breeds, shows eggs, and pauses time while open.

const PlayerStateScript := preload("res://scripts/core/player_state.gd")
const NurseryUIScript := preload("res://scripts/ui/nursery_ui.gd")
const NurseryScript := preload("res://scripts/farm/nursery.gd")

var _rng := RandomNumberGenerator.new()


func _run_tests() -> void:
	_rng.seed = 8
	var clock := make_clock()
	var ps: Node = PlayerStateScript.new()
	root.add_child(ps)
	ps.care_config = ps.care_config.duplicate()
	ps.care_config.angie_gift_enabled = false
	ps.breeding_config = ps.breeding_config.duplicate()
	ps.bind_clock(clock)
	var cat := SpeciesCatalog.get_default()
	var mk := func(id: StringName, gender: int, bond: float) -> Monster:
		var m := MonsterFactory.create(cat.get_species(id), "C", _rng)
		m.gender = gender
		m.bond = bond
		m.home = &"barn"
		ps.monsters.append(m)
		return m
	var hen: Monster = mk.call(&"robin", Monster.Gender.FEMALE, 100.0)
	var cock: Monster = mk.call(&"crow", Monster.Gender.MALE, 100.0)
	var shy: Monster = mk.call(&"blue_jay", Monster.Gender.MALE, 50.0)

	var ui: Node = NurseryUIScript.new()
	ui.clock = clock
	ui.player_state = ps
	root.add_child(ui)
	var nursery: Node = NurseryScript.new()
	nursery.player_state = ps
	root.add_child(nursery)
	await process_frame
	check(ui.is_in_group(&"nursery_ui") and not ui.is_open(), "Nursery UI starts closed")
	check(nursery.use(null), "using the Nursery opens the window")
	check(ui.is_open() and clock.is_paused(), "open window pauses time")
	var cands: Array = ui.get_candidates()
	check(cands.has(hen) and cands.has(cock) and not cands.has(shy), "only starred monsters are listed")
	check(ui.get_block() != "", "Breed disabled until a pair is picked")
	ui.pick_pedigree(hen)
	ui.pick_partner(cock)
	check_eq(ui.get_block(), "", "a valid pair can breed")
	check(ui.get_preview_text().begins_with("Gives Robin (Same family): an egg, 3 days"), "preview names the result")
	ui.swap()
	check(ui.pedigree == cock and ui.partner == hen, "swap changes the Pedigree")
	check(ui.get_preview_text().contains("Crow"), "...and the preview follows")
	ui.pick_partner(cock)
	check(ui.pedigree == null and ui.partner == cock, "picking the Pedigree as 2nd parent clears the Pedigree")
	ui.pick_pedigree(hen)
	check(ui.breed_selected(), "Breed makes an egg")
	check(ps.incubations.size() == 1 and ui.pedigree == null, "egg in the Nursery, picks reset")
	ui.pick_pedigree(hen)
	ui.pick_partner(cock)
	ps.breeding_config.nursery_slots = 1
	ui.refresh()
	check_eq(ui.get_block(), "The Nursery is full", "full Nursery disables Breed")
	check(not ui.breed_selected(), "...and breeding fails")
	ui.close()
	check(not ui.is_open() and not clock.is_paused(), "closing resumes time")
	# Day rollovers hatch it (PlayerState ticks the Nursery at day end).
	var before: int = ps.monsters.size()
	for d in 3:
		clock.sleep(false)
		await process_frame
		await process_frame
	check_eq(ps.monsters.size(), before + 1, "the egg hatches after three nights")
	check(ps.incubations.is_empty(), "Nursery empty again")
	ui.free()
	nursery.free()
	ps.free()
	clock.free()
