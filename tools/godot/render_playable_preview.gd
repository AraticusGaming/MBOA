extends SceneTree
## Playable-build preview: writes the title background still
## (assets/backgrounds/title_farm.png, with `--bg`), then screenshots the
## title screen, shipping, a tool swing, the day report and the pause menu.
##   xvfb-run -a godot --path . --rendering-driver opengl3 \
##     --script res://tools/godot/render_playable_preview.gd -- /tmp/play [--bg]

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0] if args.size() > 0 else "user://play"
	var clock := root.get_node("Clock") as GameClock
	var main := (load("res://scenes/main/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await process_frame
	clock.pause(&"preview")
	clock.from_dict({"day": 3, "time_minutes": 10 * 60.0})
	var farm := main.get_node("Farm") as Node2D
	var player := farm.get_node("Player") as Player
	var cam := farm.get_node("Camera") as Camera2D
	if "--bg" in args:
		for n in ["HUD", "DayReport", "PauseMenu"]:
			main.get_node(n).visible = false
		player.global_position = Vector2(930, 300)
		for i in 10:
			await process_frame
		var img := root.get_texture().get_image()
		img.resize(640, 360, Image.INTERPOLATE_NEAREST)
		img.save_png("res://assets/backgrounds/title_farm.png")
		for n in ["HUD", "DayReport", "PauseMenu"]:
			main.get_node(n).visible = true
	# Shipping: carrots in hand at the bin.
	var ps := root.get_node("PlayerState")
	ps.inventory.clear()
	ps.add_item(&"carrot", 12)
	ps.add_item(&"potato", 5)
	var bin := farm.get_node("ShippingBin/Drop") as ShippingBin
	player.global_position = bin.global_position + Vector2(0, 6)
	player.facing = Vector2i.UP
	for i in 4:
		await physics_frame
	player.set_tool(player.tools.size())  # first item slot: carrots
	clock.resume(&"preview")
	clock.time_scale = 0.0
	player.interact()
	player.set_tool(player.tools.size() + 1)
	player.interact()
	for i in 12:
		await process_frame
	root.get_texture().get_image().save_png(out + "_ship.png")
	# A Pulaski swing on the field.
	player.set_tool(0)
	var grid := farm.get_node("FarmGrid") as FarmGrid
	var c := Vector2i(60, 22)
	for d in [Vector2i.ZERO, Vector2i.LEFT]:
		grid.clear_objects(c + d)
	player.global_position = grid.cell_to_world_center(c) + Vector2(0, 7)
	player.facing = Vector2i.LEFT
	for i in 3:
		await physics_frame
	player.interact()
	for i in 5:
		await process_frame
	root.get_texture().get_image().save_png(out + "_swing.png")
	# Sleep -> day report.
	clock.time_scale = 1.0
	clock.sleep(false)
	await create_timer(clock.config.sleep_transition_seconds + 2.0).timeout
	root.get_texture().get_image().save_png(out + "_report.png")
	(main.get_node("DayReport") as DayReport).close()
	(main.get_node("PauseMenu") as PauseMenu).open()
	for i in 4:
		await process_frame
	root.get_texture().get_image().save_png(out + "_pause.png")
	main.free()
	await process_frame
	var title := (load("res://scenes/main/title.tscn") as PackedScene).instantiate()
	root.add_child(title)
	for i in 6:
		await process_frame
	root.get_texture().get_image().save_png(out + "_title.png")
	print("saved ", out, "_*.png")
	quit()
