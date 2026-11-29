extends SceneTree
## The open farm in the game: debris, choppable field trees, buildings at their
## layout spots, and a tree being felled (code-only tip-over, no drawn frames).
##   xvfb-run -a godot --path . --rendering-driver opengl3 \
##     --script res://tools/godot/render_farm_open_preview.gd -- /tmp/farm

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0] if args.size() > 0 else "user://farm"
	var main := (load("res://scenes/main/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await process_frame
	var clock := root.get_node("Clock") as GameClock
	clock.pause(&"preview")
	clock.from_dict({"day": 3, "time_minutes": 11 * 60.0})
	var farm := main.get_node("Farm") as Node2D
	var grid := farm.get_node("FarmGrid") as FarmGrid
	var player := farm.get_node("Player") as Player
	var cam := farm.get_node("Camera") as Camera2D
	# 1. Around the house.
	cam.zoom = Vector2(0.75, 0.75)
	await _shot(player.global_position, out + "_house.png")
	cam.zoom = Vector2.ONE
	# 2. The field near a tree, player beside it.
	var tree_cell := Vector2i(-1, -1)
	var best := 1e9
	for c in grid.get_object_cells():
		var t := grid.get_farm_tree(c)
		if t and t.stage == TreeData.Stage.GROWN:
			var d := Vector2(c).distance_to(Vector2(55, 30))
			if d < best:
				best = d
				tree_cell = c
	if tree_cell.x >= 0:
		var side := tree_cell + Vector2i.RIGHT
		grid.clear_objects(side)
		player.global_position = grid.cell_to_world_center(side) + Vector2(0, 7)
		player.facing = Vector2i.LEFT
		await _shot(player.global_position, out + "_tree.png")
		var pul := load("res://resources/tools/pulaski.tres") as ToolData
		for i in 5:
			grid.use_tool(tree_cell, pul)
		for i in 3:
			await process_frame
		grid.use_tool(tree_cell, pul)  # 6th swing: it falls
		for i in 16:
			await process_frame
		var img := root.get_texture().get_image()
		img.save_png(out + "_falling.png")
		for i in 60:
			await process_frame
		img = root.get_texture().get_image()
		img.save_png(out + "_stump.png")
	# 3. Whole map at half zoom, top and bottom.
	cam.set_process(false)
	cam.zoom = Vector2(0.5, 0.5)
	cam.limit_left = -10000
	cam.limit_top = -10000
	cam.limit_right = 10000
	cam.limit_bottom = 10000
	for part in [["top", Vector2(640, 300)], ["bottom", Vector2(640, 724)]]:
		cam.global_position = part[1]
		for i in 6:
			await process_frame
		root.get_texture().get_image().save_png("%s_map_%s.png" % [out, part[0]])
	print("saved ", out, "_*.png")
	main.free()
	quit()


func _shot(at: Vector2, path: String) -> void:
	for i in 8:
		await process_frame
	root.get_texture().get_image().save_png(path)
