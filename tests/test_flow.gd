extends MboaTestBase
## Playable-build tests: crop prices, the shipping bin and the end-of-day
## report, save slots, the title screen, the pause menu and the tool swing.

var _cleanup: Array[Node] = []


func _run_tests() -> void:
	_test_prices()
	_test_shipping()
	await _test_bin_node()
	_test_slots()
	await _test_title()
	await _test_menus()
	await _test_swing()
	_test_inventory_moves()
	await _test_backpack_ui()
	for n in _cleanup:
		if is_instance_valid(n):
			n.queue_free()
	await process_frame


func _item(id: StringName) -> Resource:
	return ItemCatalog.get_default().get_item(id)


func _test_prices() -> void:
	for row in [[&"carrot", 20, 35, 4], [&"potato", 50, 80, 6], [&"cabbage", 80, 150, 9], [&"strawberry", 100, 60, 8]]:
		var seed_item := _item(StringName(String(row[0]) + "_seeds"))
		var crop := load("res://resources/crops/%s.tres" % row[0]) as CropData
		check_eq(seed_item.buy_price, row[1], "%s seeds cost %dc" % [row[0], row[1]])
		check_eq(_item(row[0]).sell_price, row[2], "%s sells for %dc" % [row[0], row[2]])
		check_eq(crop.get_days_to_mature(), row[3], "%s grows in %d days" % [row[0], row[3]])
	check_eq((load("res://resources/crops/strawberry.tres") as CropData).regrow_days, 4, "strawberries regrow every 4 days")
	# Profit per day climbs with the pricier crops (the point of the new numbers).
	var per_day := func(id: StringName, days: int) -> float:
		return float(_item(id).sell_price - _item(StringName(String(id) + "_seeds")).buy_price) / days
	check(per_day.call(&"carrot", 4) < per_day.call(&"potato", 6) and per_day.call(&"potato", 6) < per_day.call(&"cabbage", 9),
		"carrot < potato < cabbage in profit per day")


func _state() -> Node:
	var ps: Node = (load("res://scripts/core/player_state.gd") as GDScript).new()
	root.add_child(ps)
	_cleanup.append(ps)
	ps.inventory.clear()
	return ps


func _test_shipping() -> void:
	var ps := _state()
	ps.coins = 100
	ps.add_item(&"carrot", 10)
	ps.add_item(&"potato", 3)
	ps.add_item(&"carrot_seeds", 5)
	check_eq(ps.ship_slot(0), 10, "the whole carrot stack goes in the bin")
	check_eq(ps.inventory.count(&"carrot"), 0, "and leaves the inventory")
	check_eq(ps.ship_slot(1, 2), 2, "two potatoes shipped")
	check_eq(ps.get_shipping_value(), 10 * 35 + 2 * 80, "bin value at sell prices")
	check_eq(ps.take_back_last(), 2, "the last stack can be taken back")
	check_eq(ps.inventory.count(&"potato"), 3, "potatoes back in the inventory")
	check_eq(ps.coins, 100, "nothing is paid until the day ends")
	var saved: Dictionary = JSON.parse_string(JSON.stringify(ps.to_dict()))
	var ps2 := _state()
	ps2.from_dict(saved)
	check_eq(ps2.get_shipping_value(), 350, "the bin's contents are saved")
	ps.record_stat(&"harvested", 4)
	var clock := make_clock()
	_cleanup.append(clock)
	ps.bind_clock(clock)
	var got := [{}]
	ps.day_report_ready.connect(func(r): got[0] = r)
	clock.sleep(false)
	var r: Dictionary = got[0]
	check(not r.is_empty(), "a day report is sent when the day ends")
	check_eq(int(r.get("earned", 0)), 350, "the bin pays out overnight")
	check_eq(ps.coins, 450, "coins paid")
	check(ps.shipping.is_empty(), "the bin is empty the next morning")
	check_eq(int(r.stats.get(&"harvested", 0)), 4, "the report has the day's farm work")
	check(ps.day_stats.is_empty(), "stats reset for the new day")
	check_eq(r.shipped[0].name, "Carrot", "report lines name the items")


func _test_bin_node() -> void:
	var ps := _state()
	ps.add_item(&"potato", 4)
	ps.add_item(&"carrot_seeds", 2)
	var holder := Node2D.new()
	root.add_child(holder)
	_cleanup.append(holder)
	var bin := ShippingBin.new()
	bin.player_state = ps
	holder.add_child(bin)
	await process_frame
	var fake := Node.new()
	fake.set_script(_FakePlayer)
	fake.current_item_slot = 0
	_cleanup.append(fake)
	check(bin.use(fake), "using the bin with potatoes selected ships them")
	check_eq(ps.inventory.count(&"potato"), 0, "potatoes went in")
	fake.current_item_slot = -1
	check(bin.use(fake), "using it with a tool takes the last stack back")
	check_eq(ps.inventory.count(&"potato"), 4, "potatoes came back")
	check(bin.is_in_group(&"shipping_bin"), "bin is findable")
	var farm := (load("res://scenes/farm/farm.tscn") as PackedScene).instantiate()
	check(farm.get_node_or_null("ShippingBin/Drop") is ShippingBin, "the farm's bin has a drop spot")
	farm.free()


const _FakePlayer := preload("res://tests/helpers/fake_player.gd")


func _test_slots() -> void:
	var sm: Node = (load("res://scripts/core/save_manager.gd") as GDScript).new()
	sm.autosave_on_new_day = false
	root.add_child(sm)
	_cleanup.append(sm)
	check_eq(sm.slot_path(2), "user://save_slot_2.json", "slot paths")
	var slot := 2
	sm.delete_slot(slot)
	check(not sm.get_slot_info(slot).exists, "empty slot reads as empty")
	var clock := make_clock()
	_cleanup.append(clock)
	var ps := _state()
	ps.coins = 777
	var data: Dictionary = sm.build_save_data(clock, ps, null)
	check(data.has("meta") and data.meta.coins == 777, "saves carry a meta block for the slot list")
	check(sm.write_file(data, sm.slot_path(slot)), "write a slot")
	var info: Dictionary = sm.get_slot_info(slot)
	check(info.exists and info.coins == 777 and String(info.date).contains("Spring"), "slot info: date and coins")
	check(sm.delete_slot(slot) and not sm.get_slot_info(slot).exists, "delete a slot")


func _test_title() -> void:
	var t := (load("res://scenes/main/title.tscn") as PackedScene).instantiate() as TitleScreen
	root.add_child(t)
	_cleanup.append(t)
	await process_frame
	var buttons := t.find_children("*", "Button", true, false)
	var names := buttons.map(func(b): return b.text)
	check(names.has("Continue") and names.has("New Game") and names.has("Load Game") and names.has("Quit"),
		"title: Continue, New Game, Load Game, Quit")
	var clock := root.get_node_or_null("Clock") as GameClock
	check(clock == null or clock.get_pause_reasons().has(&"title"), "title: time stands still")
	t._show_slots(true)
	await process_frame
	var starts := t.find_children("*", "Button", true, false).filter(func(b): return b.text == "Start")
	check_eq(starts.size(), 3, "title: three save slots to start in")
	if clock:
		clock.clear_pauses()


func _test_menus() -> void:
	var clock := root.get_node_or_null("Clock") as GameClock
	var pm := PauseMenu.new()
	root.add_child(pm)
	_cleanup.append(pm)
	await process_frame
	pm.open()
	check(pm.is_open() and clock.get_pause_reasons().has(&"pause_menu"), "pause menu stops time")
	pm.close()
	check(not pm.is_open() and not clock.get_pause_reasons().has(&"pause_menu"), "and resumes it")
	var dr := DayReport.new()
	root.add_child(dr)
	_cleanup.append(dr)
	await process_frame
	dr.show_report({"day": 3, "shipped": [{"id": "carrot", "name": "Carrot", "count": 5, "price": 35, "total": 175}],
		"earned": 175, "stats": {&"trees_felled": 2}, "coins_after": 675, "penalties": {}})
	check(dr.is_open() and clock.get_pause_reasons().has(&"day_report"), "day report shown, time waits")
	var texts := dr.find_children("*", "Label", true, false).map(func(l): return l.text)
	check(texts.has("Day 3 complete") and texts.has("175c") and texts.any(func(x): return x.contains("Trees felled: 2")),
		"day report lists shipping and farm work")
	dr.close()
	check(not dr.is_open() and not clock.get_pause_reasons().has(&"day_report"), "Continue closes it")


func _test_swing() -> void:
	var player := (load("res://scenes/world/player.tscn") as PackedScene).instantiate() as Player
	root.add_child(player)
	_cleanup.append(player)
	await process_frame
	player.facing = Vector2i.RIGHT
	player.play_swing(player.tools[0])
	check(player.swing_left > 0.0, "a tool use starts a swing (movement waits)")
	var sw := player.get_node_or_null("ToolSwing") as Sprite2D
	check(sw != null and sw.visible and sw.texture == player.tools[0].icon, "the tool's icon sweeps in front of the player")
	for i in 30:
		await physics_frame
	check_eq(player.swing_left, 0.0, "the swing ends")


func _test_inventory_moves() -> void:
	var ps := _state()
	var inv: Inventory = ps.inventory
	ps.add_item(&"wood", 5)       # slot 0
	ps.add_item(&"stone", 3)      # slot 1
	ps.add_item(&"carrot", 4)     # slot 2
	check(inv.move(2, 10), "move carrots into the backpack")
	check(inv.get_slot(2) == null and inv.get_slot(10).id == &"carrot", "carrots now in slot 10")
	check(inv.move(10, 0), "drop carrots on wood: they swap")
	check_eq(inv.get_slot(0).id, &"carrot", "carrots on the hotbar")
	check_eq(inv.get_slot(10).id, &"wood", "wood went to the backpack")
	ps.add_item(&"carrot", 6)     # stacks onto slot 0
	check(inv.move(0, 5, 5), "split 5 carrots off")
	check(inv.get_slot(0).count == 5 and inv.get_slot(5).count == 5, "two stacks of 5")
	check(inv.move(5, 0), "put them back: they stack")
	check(inv.get_slot(0).count == 10 and inv.get_slot(5) == null, "one stack of 10")
	ps.add_item(&"stone", 2)
	inv.move(1, 20)
	ps.add_item(&"potato", 1)
	inv.sort(5)
	check_eq(inv.get_slot(0).id, &"carrot", "sort keeps the hotbar slots")
	var ids := []
	for i in range(5, inv.size()):
		if inv.get_slot(i):
			ids.append(String(inv.get_slot(i).id))
	check(ids == ["stone", "wood"], "sort stacks and orders the backpack (%s)" % [ids])
	check_eq(inv.get_slot(1).id, &"potato", "the potato that landed on the hotbar stays there")
	check_eq(inv.count(&"stone"), 5, "sorting loses nothing")


func _test_backpack_ui() -> void:
	var clock := root.get_node_or_null("Clock") as GameClock
	var ps := _state()
	for id in [&"wood", &"stone", &"carrot_seeds", &"potato", &"cabbage"]:
		ps.add_item(id, 3)
	ps.add_item(&"carrot", 7)  # slot 5: past the 5 hotbar item slots
	var ui := InventoryUI.new()
	ui.player_state = ps
	root.add_child(ui)
	_cleanup.append(ui)
	await process_frame
	ui.open()
	check(ui.is_open() and clock.get_pause_reasons().has(&"inventory"), "backpack opens and stops time")
	check_eq(ui._grid.get_child_count(), ps.inventory.size(), "every inventory slot is shown (%d)" % ps.inventory.size())
	ui.click_slot(5)
	ui.click_slot(0)
	check_eq(ps.inventory.get_slot(0).id, &"carrot", "click carrots, click a hotbar slot: carrots in hand")
	check_eq(ps.inventory.get_slot(5).id, &"wood", "the wood swapped into the backpack")
	ui.click_slot(0, true)
	ui.click_slot(12)
	check(ps.inventory.get_slot(0).count == 3 and ps.inventory.get_slot(12).count == 4, "right-click picks up half")
	ui.close()
	check(not ui.is_open() and not clock.get_pause_reasons().has(&"inventory"), "backpack closes, time runs")
	check(InputMap.has_action(&"inventory"), "Tab / I open the backpack")
