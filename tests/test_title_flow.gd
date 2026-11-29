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
	ps.add_coins(123)
	var coins: int = ps.coins
	var grid := current_scene.get_node("Farm/FarmGrid") as FarmGrid
	var objects := grid.get_object_cells().size()
	sm.quit_to_title(true)
	await _frames(4)
	check(current_scene is TitleScreen, "Save & Quit returns to the title")
	ps.coins = 0
	sm.continue_game(SLOT)
	await _frames(6)
	check_eq(ps.coins, coins, "Continue restores the coins")
	var grid2 := current_scene.get_node("Farm/FarmGrid") as FarmGrid
	check_eq(grid2.get_object_cells().size(), objects, "and the same farm")
	sm.delete_slot(SLOT)
	current_scene.queue_free()
	await _frames(2)


func _frames(n: int) -> void:
	for i in n:
		await process_frame
