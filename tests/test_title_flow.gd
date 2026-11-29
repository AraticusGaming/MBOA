extends MboaTestBase
## Title screen -> New Game -> autosave -> Save & Quit to Title -> Continue,
## through the real scene changes and the SaveManager autoload.

const SLOT := 2


func _run_tests() -> void:
	var sm := root.get_node("SaveManager")
	var clock := root.get_node("Clock") as GameClock
	var ps := root.get_node("PlayerState")
	sm.delete_slot(SLOT)
	change_scene_to_file("res://scenes/main/title.tscn")
	await _frames(3)
	check(current_scene is TitleScreen, "the game opens on the title screen")
	ps.coins = 9999  # leftovers from another game must not leak into a new one
	sm.start_new_game(SLOT)
	await _frames(6)
	check(current_scene and current_scene.name == "Main", "New Game opens the farm")
	check_eq(clock.day, 1, "a new game starts on day 1")
	check_eq(ps.coins, ps.economy_config.starting_coins, "with the starting coins")
	check(not clock.is_paused(), "and time runs")
	check(sm.get_slot_info(SLOT).exists, "the new farm is saved to its slot right away")
	var morning_coins: int = ps.coins
	ps.add_coins(123)  # earned mid-day: lost on quitting, as in Stardew
	var grid := current_scene.get_node("Farm/FarmGrid") as FarmGrid
	var objects := grid.get_object_cells().size()
	(current_scene.get_node("PauseMenu") as PauseMenu)._on_quit_title()
	await _frames(4)
	check(current_scene is TitleScreen, "Quit to Title returns to the title")
	ps.coins = 0
	sm.continue_game(SLOT)
	await _frames(6)
	check_eq(ps.coins, morning_coins, "Continue loads this morning's save (mid-day progress is not saved)")
	var grid2 := current_scene.get_node("Farm/FarmGrid") as FarmGrid
	check_eq(grid2.get_object_cells().size(), objects, "and the same farm")
	var day: int = clock.day
	clock.sleep(false)
	await create_timer(clock.config.sleep_transition_seconds + 0.3).timeout
	await _frames(2)
	var saved: Dictionary = sm.read_file(sm.slot_path(SLOT))
	check_eq(int(saved.get("clock", {}).get("day", 0)), day + 1, "sleeping saves the new morning")
	sm.delete_slot(SLOT)
	current_scene.queue_free()
	await _frames(2)


func _frames(n: int) -> void:
	for i in n:
		await process_frame
