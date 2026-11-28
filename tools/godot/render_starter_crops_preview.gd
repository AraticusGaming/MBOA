extends SceneTree
## Renders the five starter crops at all four growth stages and saves a PNG.
## Import assets first, then run under a real display (not --headless), e.g. Xvfb:
##   godot --headless --path . --import
##   xvfb-run -a godot --path . --rendering-driver opengl3 \
##     --script res://tools/godot/render_starter_crops_preview.gd -- \
##     /workspace/screenshots/mboa_starter_crops_art.png

const STARTER := [
	&"wet_waxweed",
	&"carrot",
	&"strawberry",
	&"potato",
	&"cabbage",
]


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0] if args.size() > 0 else "user://mboa_starter_crops.png"
	# The starter atlas must already be imported (.godot/imported/*.ctex).
	# Run `godot --headless --path . --import` first if this fails.
	var sheet := load(CropData.STARTER_SHEET_PATH) as Texture2D
	if sheet == null or sheet.get_width() <= 0:
		push_error("crops_starter.png did not load (run godot --headless --path . --import first)")
		quit(1)
		return
	var main := (load("res://scenes/main/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await process_frame
	var clock := root.get_node("Clock") as GameClock
	clock.pause(&"preview")
	clock.from_dict({"day": 1, "time_minutes": 10.0 * 60.0})
	var grid := main.get_node("Farm/FarmGrid") as FarmGrid
	# Grown trees along the row above Wet Waxweed so each cell is adjacent.
	var tree_id: StringName = grid.trees[0].id
	for col in 4:
		grid.place_tree(Vector2i(2 + col, 0), tree_id, TreeData.Stage.GROWN)
	for row in STARTER.size():
		var crop := grid.get_crop(STARTER[row])
		if crop == null:
			push_error("missing starter crop %s" % STARTER[row])
			continue
		var y := row + 1
		# Four stages: seed, sprout, growing, ripe (growth_days at the start of each).
		var days := PackedInt32Array([0, 0, 0, crop.get_days_to_mature()])
		var acc := 0
		for i in mini(crop.stage_days.size(), 3):
			days[i] = acc
			acc += maxi(crop.stage_days[i], 0)
		days[3] = crop.get_days_to_mature()
		for col in 4:
			var cell := Vector2i(2 + col, y)
			grid.till(cell)
			if not grid.plant(cell, crop.id):
				# Bypass placement if the tree check still fails (shouldn't).
				var plot := grid.get_plot(cell)
				plot.state = FarmPlot.State.PLANTED
				plot.crop_id = crop.id
				plot.growth_days = 0
			grid.get_plot(cell).growth_days = days[col]
			if col == 3:
				grid.water(cell)
	grid.queue_redraw()
	var ps := root.get_node("PlayerState")
	ps.spend_stamina(20.0)
	var player := main.get_node("Farm/Player") as Player
	# Stand to the right of the showcase so the five rows stay visible.
	player.global_position = grid.cell_to_world_center(Vector2i(7, 3)) + Vector2(0, 8)
	player.facing = Vector2i.LEFT
	player.select_tool_by_id(&"watering_can")
	for i in 30:
		await process_frame
	var img := root.get_texture().get_image()
	img.save_png(out)
	print("saved ", out, " ", img.get_size())
	quit()
