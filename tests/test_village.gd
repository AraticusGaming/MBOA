extends MboaTestBase
## Test village (Tim: forest biome + Grok's village set): the farm's east road
## leads in, the map and objects load, houses block, the west road leads home,
## and sleeping while away still wakes the player on the farm.

func _run_tests() -> void:
	var main := (load("res://scenes/main/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await process_frame
	var farm := main.get_node("Farm") as Node2D
	var player := farm.get_node("Player") as Player
	var portal := farm.get_node_or_null("EastRoad") as AreaPortal
	check(portal != null, "the farm's east exit is a road to the village")
	var grid := farm.get_node("FarmGrid") as FarmGrid
	var ex: Rect2i = grid.layout.exits[&"east"].rect
	check(FarmLayout.tiles_to_px(ex).grow(8).has_point(portal.position), "the road sits on the layout's east exit")
	var v := portal.go(player)
	await process_frame
	check(v != null and player.get_parent() == v, "walking east enters the village")
	check(not farm.visible, "the farm is hidden while away")
	check(v.camera.is_current(), "the village camera follows the player")
	check_eq(v.get_area_size(), Vector2(768, 512), "village is 48x32 tiles")
	var kinds := {}
	for o in v.objects:
		kinds[o.kind] = int(kinds.get(o.kind, 0)) + 1
	check(int(kinds.get("house_a", 0)) + int(kinds.get("house_b", 0)) + int(kinds.get("house_c", 0)) >= 4, "four houses")
	check(kinds.has("well") and kinds.has("barrel") and kinds.has("fence") and kinds.has("signpost"), "well, barrels, fences, signpost")
	var house: Sprite2D
	for o in v.objects:
		if String(o.kind).begins_with("house"):
			house = o.sprite
			break
	check(house != null and house.get_child_count() > 0 and house.get_child(0) is StaticBody2D, "houses block the player")
	check(v.biome != null and v.biome.placed.size() > 40, "forest-biome trees and props around the village")
	var clk := root.get_node("Clock") as GameClock
	check(not clk.is_frozen() and not clk.is_paused(), "time keeps running in the village")
	v.leave()
	await process_frame
	check(player.get_parent() == farm and farm.visible, "the west road leads home")
	check(player.global_position.x < portal.global_position.x - 20, "back on the farm, not on the road out again")
	# Sleeping (or passing out) in the village takes the player home first.
	var v2 := portal.go(player)
	await process_frame
	clk.sleep(true)
	await process_frame
	check(player.get_parent() == farm and not is_instance_valid(v2) or v2.is_queued_for_deletion(), "passing out in the village wakes you on the farm")
	main.queue_free()
	await process_frame
